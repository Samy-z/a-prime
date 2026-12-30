"""An Ollama-backed system under test, with the pinning discipline built in.

D12 settled as *pin, do not migrate*: the problem observed was the client
updating itself mid-survey, which is F4 provider drift injected by our own
tooling. This adapter makes that detectable rather than invisible, and refuses
to run when the stack has moved underneath a pinned study.

## Three things this refuses to let you do

**Run without an explicit system message.** Omitting it does not mean "no system
prompt" — it means the vendor template supplies one. Ministral 3's Ollama
template injects roughly 540 tokens that interpolate `{{ currentDate }}`, so the
system prompt changes every midnight and an A arm on one date differs from a B
arm on the next by a prompt edit nobody made. That is F2 at global blast radius
with a 24-hour period (BCH-009). `system` is therefore required, not defaulted.

**Run on vendor sampling defaults.** They differ per model — temperature 1.0 for
one member of the pool, 0.15 for another. Comparing defaults compares sampling
configurations, not models. Every parameter is explicit.

**Run against an unpinned stack.** `pin()` captures the server version and the
model digest; `verify_pin()` refuses when either has moved. A study whose serving
stack changed halfway through has two baselines, and the decoy arm will absorb
the difference as ordinary noise rather than reporting it.

## One thing it detects rather than prevents

Qwen3.5 defaults `thinking` on and can spend an entire token budget reasoning,
returning empty content. That signature is indistinguishable from F12 output
truncation, which the harness injects deliberately — so an empty response with a
non-zero token count is flagged in the trace as `empty_with_tokens` rather than
silently passed through as a short answer.

Transport is injectable so the adapter can be tested without a live server.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
import warnings
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Protocol

from ..adapter import Invocation, Response, Trace, check_arm


class Transport(Protocol):
    def post(self, url: str, payload: dict, timeout: float) -> dict: ...
    def get(self, url: str, timeout: float) -> dict: ...


class HttpTransport:
    def post(self, url: str, payload: dict, timeout: float = 300.0) -> dict:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())

    def get(self, url: str, timeout: float = 30.0) -> dict:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode())


@dataclass(frozen=True)
class OllamaConfig:
    """Every field that affects output, stated rather than defaulted.

    `system` and the sampling parameters have no defaults on purpose. A default
    here would be a silent choice, and silent choices are what BCH-009 is about.
    """

    model: str
    system: str
    num_ctx: int
    temperature: float
    top_p: float
    top_k: int
    seed: int | None = None
    num_predict: int = 256
    think: bool = False
    host: str = "http://127.0.0.1:11434"
    # "0" unloads the model the instant a call finishes. Ollama's default idle
    # keep-alive is five minutes, which parks 6 GB of someone's VRAM doing
    # nothing. Long runs want a warm model; short checks do not.
    keep_alive: str | int = "5m"

    def options(self) -> dict[str, Any]:
        opts = {
            "num_ctx": self.num_ctx,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "top_k": self.top_k,
            "num_predict": self.num_predict,
        }
        if self.seed is not None:
            opts["seed"] = self.seed
        return opts

    def fingerprint(self) -> str:
        """Everything about the request that could change the output."""
        return json.dumps(
            {
                "model": self.model,
                "system": self.system,
                **self.options(),
                "think": self.think,
            },
            sort_keys=True,
        )


class PinMismatch(RuntimeError):
    """The serving stack moved under a pinned study."""


@dataclass
class OllamaSystem:
    config: OllamaConfig
    arm: str
    transport: Transport = field(default_factory=HttpTransport)
    pinned: dict | None = None
    name: str = ""

    def __post_init__(self) -> None:
        check_arm(self.arm)
        if not self.config.system.strip():
            raise ValueError(
                "system message must be non-empty. An absent system message does "
                "not mean 'no system prompt' -- it means the vendor template "
                "supplies one, and at least one template in the pool "
                "interpolates the current date (BCH-009)."
            )
        if not self.name:
            self.name = self.config.model

    # ---------------------------------------------------------------- pinning

    def pin(self) -> dict:
        """Capture what has to stay fixed for a study to be one study."""
        version = self.transport.get(f"{self.config.host}/api/version")
        tags = self.transport.get(f"{self.config.host}/api/tags")
        digest = None
        for m in tags.get("models", []):
            if m.get("name") == self.config.model:
                digest = m.get("digest")
                break
        if digest is None:
            raise PinMismatch(
                f"model {self.config.model!r} is not present on the server; "
                f"available: {[m.get('name') for m in tags.get('models', [])]}"
            )
        return {
            "server_version": version.get("version"),
            "model": self.config.model,
            "model_digest": digest,
            "request_fingerprint": self.config.fingerprint(),
        }

    def verify_pin(self) -> None:
        """Refuse to run when the stack has moved.

        This is the whole point of D12. A study whose serving stack changed
        halfway through has two baselines, and the decoy arm will absorb the
        difference as ordinary noise instead of reporting it.
        """
        if self.pinned is None:
            self.pinned = self.pin()
            return
        now = self.pin()
        drift = {
            k: (self.pinned.get(k), now.get(k))
            for k in ("server_version", "model_digest", "request_fingerprint")
            if self.pinned.get(k) != now.get(k)
        }
        if drift:
            raise PinMismatch(
                "serving stack moved under a pinned study: "
                + "; ".join(f"{k}: {a!r} -> {b!r}" for k, (a, b) in drift.items())
                + ". This is F4 provider drift injected by our own tooling; "
                "re-pin deliberately or restore the pinned version."
            )

    # ---------------------------------------------------------------- calling

    def invoke(self, inv: Invocation) -> Response:
        payload = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": self.config.system},
                {"role": "user", "content": inv.text},
            ],
            "stream": False,
            "think": self.config.think,
            "keep_alive": self.config.keep_alive,
            "options": self.config.options(),
        }
        import time

        t0 = time.perf_counter()
        try:
            body = self.transport.post(f"{self.config.host}/api/chat", payload, 300.0)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return Response(
                output="",
                trace=Trace(
                    latency_ms=(time.perf_counter() - t0) * 1000.0,
                    model_id=self.config.model,
                    error=f"{type(exc).__name__}: {exc}",
                ),
            )
        latency = (time.perf_counter() - t0) * 1000.0

        msg = body.get("message") or {}
        content = msg.get("content") or ""
        eval_count = body.get("eval_count") or 0
        extra: dict[str, Any] = {
            "eval_count": eval_count,
            "prompt_eval_count": body.get("prompt_eval_count"),
        }
        # An empty output is suspicious however it arose, so it is always named.
        # Two distinct causes, both seen on a live server:
        #   tokens spent, nothing returned  -- the Qwen thinking trap
        #   nothing at all                  -- a model that does not honour
        #                                      `think` and returns an empty
        #                                      message rather than ignoring it
        # Either is indistinguishable from injected F12 truncation unless named.
        if not content.strip():
            extra["empty_output"] = True
            extra["empty_with_tokens"] = eval_count > 0
        if msg.get("thinking"):
            extra["thinking_chars"] = len(msg["thinking"])

        return Response(
            output=content,
            trace=Trace(
                latency_ms=latency,
                tools_called=tuple(
                    c.get("function", {}).get("name", "")
                    for c in (msg.get("tool_calls") or [])
                ),
                finish_reason=body.get("done_reason"),
                model_id=self.config.model,
                extra=extra,
            ),
        )


def serving_split(
    host: str = "http://127.0.0.1:11434",
    transport: Transport | None = None,
) -> list[dict[str, Any]]:
    """Where each loaded model actually sits: GPU, host memory, or both.

    Ollama places layers on the CPU silently when VRAM is short at load time
    — a committed study cell ran its whole k=20 window at 39/41 layers and
    nothing recorded it (ENG-013) — so the split is part of the serving
    regime and belongs in the capture notes, unhashed, exactly like the host
    identity (MTH-028 rule 2). ``size_vram == size`` means fully on the GPU.
    Read it AFTER a preflight, when the model is actually loaded; /api/ps
    shows loaded models only.

    Best-effort by design: observability must never kill a recording, so any
    failure returns an empty list and the caller records that nothing could
    be read.
    """
    t = transport or HttpTransport()
    try:
        body = t.get(f"{host}/api/ps")
    except Exception:
        return []
    out = []
    for m in body.get("models", []) or []:
        size = m.get("size") or 0
        vram = m.get("size_vram") or 0
        out.append({
            "model": m.get("name"),
            "size": size,
            "size_vram": vram,
            "fully_on_gpu": bool(size) and vram >= size,
        })
    return out


class ServingSplitMoved(RuntimeError):
    """The GPU/CPU placement changed under a recording (ENG-013)."""


def _load_model(host: str, model: str, t: Transport) -> None:
    # An empty-messages chat is Ollama's documented load-only request: the
    # model comes up (or stays up) and nothing is generated, so the split
    # can be read before any arm runs.
    t.post(f"{host}/api/chat",
           {"model": model, "messages": [], "keep_alive": "10m"}, 120.0)


def guard_serving_split(
    sidecar: str | Path,
    host: str,
    model: str,
    transport: Transport | None = None,
    accept_change: bool = False,
) -> list[dict[str, Any]]:
    """Load `model`, read where it sits, and refuse when that moved (ENG-013).

    The sidecar is an append-only JSONL log beside the checkpoint, one entry
    per session start. The baseline is the last ACCEPTED entry; a changed
    (size, size_vram) for `model` raises ServingSplitMoved unless
    `accept_change`, which records the new split as a dated baseline instead
    — the pin guard's semantics, with the override an explicit flag rather
    than a file deletion. A refusal writes nothing. An unreadable placement
    (dead server, dead /api/ps) warns and proceeds: an observability failure
    is not a regime change, and the recorder's own preflight still decides
    whether anything records at all.
    """
    p = Path(sidecar)
    t = transport or HttpTransport()
    try:
        _load_model(host, model, t)
    except Exception as exc:
        warnings.warn(f"serving split not loadable ({exc}); recording "
                      "proceeds unguarded (ENG-013)", RuntimeWarning,
                      stacklevel=2)
    current = serving_split(host, t)
    mine = next((e for e in current if e.get("model") == model), None)

    entries: list[dict] = []
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                entries.append(json.loads(line))
            except ValueError:
                continue  # a torn line in an observation log is not data loss
    baseline = next((e for e in reversed(entries)
                     if e.get("accepted") and e.get("split")), None)

    entry = {"utc": datetime.now(timezone.utc).isoformat(),
             "model": model, "split": mine, "accepted": False}
    if mine is None:
        warnings.warn(f"serving split unreadable for {model!r}; recording "
                      "proceeds unguarded (ENG-013)", RuntimeWarning,
                      stacklevel=2)
    elif baseline is None:
        entry["accepted"] = True
    elif ((baseline["split"].get("size"), baseline["split"].get("size_vram"))
          != (mine.get("size"), mine.get("size_vram"))):
        if not accept_change:
            raise ServingSplitMoved(
                f"{model}: size_vram {baseline['split'].get('size_vram')} -> "
                f"{mine.get('size_vram')} of size {mine.get('size')} "
                f"(baseline accepted {baseline.get('utc')}). The GPU/CPU "
                "placement moved under this recording; pass "
                "--accept-split-change to record the new split as a dated "
                "baseline and continue.")
        entry["accepted"] = True
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")
    return current


def build_arms(
    baseline: OllamaConfig,
    candidate: OllamaConfig,
    transport_factory: Callable[[], Transport] = HttpTransport,
) -> dict[str, OllamaSystem]:
    """A, A_prime and B, where A and A_prime share one configuration exactly.

    The decoy arm must be the *same* system, so it takes the identical config
    object rather than a copy that could drift. Only B differs, and what differs
    is whatever the caller changed — that is the thing under test.
    """
    return {
        "A": OllamaSystem(baseline, "A", transport_factory()),
        "A_prime": OllamaSystem(baseline, "A_prime", transport_factory()),
        "B": OllamaSystem(candidate, "B", transport_factory()),
    }
