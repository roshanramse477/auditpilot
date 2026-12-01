"""Guardrails for AuditPilot: audit trail and masking.

- Every model call and tool call is appended to audit_trail.jsonl (append-only).
- Bank account numbers are masked (last 4 digits kept) before text reaches the model.
- API keys are redacted everywhere and never written to the trail.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterator

import pandas as pd
from google.adk.agents import LlmAgent

ROOT = Path(__file__).resolve().parent.parent
_LOCK = threading.Lock()
_KEY_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"AQ\.[0-9A-Za-z_\-]{20,}"),
]
_MIN_ACCOUNT_LEN = 8


# ---------------------------------------------------------------- masking
@lru_cache(maxsize=1)
def _known_accounts() -> tuple[str, ...]:
    """Bank account numbers from vendors.csv and employees.csv (never ground_truth)."""
    accounts: set[str] = set()
    for name in ("vendors.csv", "employees.csv"):
        try:
            df = pd.read_csv(ROOT / "data" / name, dtype=str)
        except Exception:
            continue
        if "bank_account" in df.columns:
            for value in df["bank_account"].dropna():
                value = value.strip()
                if len(value) >= _MIN_ACCOUNT_LEN:
                    accounts.add(value)
    return tuple(sorted(accounts, key=len, reverse=True))


@lru_cache(maxsize=8)
def _account_regex(accounts: tuple[str, ...]) -> re.Pattern[str] | None:
    if not accounts:
        return None
    alternatives = "|".join(re.escape(a) for a in accounts)
    return re.compile(rf"(?<![0-9A-Za-z])(?:{alternatives})(?![0-9A-Za-z])")


def mask_account(value: str) -> str:
    """Keep only the last 4 characters of an account number."""
    return "****" + value[-4:]


def mask_text(text: str, accounts: tuple[str, ...] | None = None) -> str:
    """Redact API keys and mask known bank account numbers in a string."""
    if not isinstance(text, str) or not text:
        return text
    out = text
    for pattern in _KEY_PATTERNS:
        out = pattern.sub("[REDACTED_KEY]", out)
    env_key = os.environ.get("GOOGLE_API_KEY")
    if env_key and len(env_key) > 8:
        out = out.replace(env_key, "[REDACTED_KEY]")
    regex = _account_regex(accounts if accounts is not None else _known_accounts())
    if regex is not None:
        out = regex.sub(lambda m: mask_account(m.group(0)), out)
    return out


def mask_obj(obj: Any, accounts: tuple[str, ...] | None = None) -> Any:
    """Apply mask_text to every string inside dicts, lists and tuples."""
    if isinstance(obj, str):
        return mask_text(obj, accounts)
    if isinstance(obj, dict):
        return {k: mask_obj(v, accounts) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [mask_obj(v, accounts) for v in obj]
    return obj


# ------------------------------------------------------------ audit trail
def trail_path() -> Path:
    return Path(os.environ.get("AUDIT_TRAIL_PATH", str(ROOT / "audit_trail.jsonl")))


def _hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _truncate(obj: Any, limit: int = 300) -> Any:
    if isinstance(obj, str):
        return obj if len(obj) <= limit else obj[:limit] + "...[truncated]"
    if isinstance(obj, dict):
        return {k: _truncate(v, limit) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_truncate(v, limit) for v in obj]
    return obj


def write_trail(
    event: str,
    agent: str,
    tool: str | None = None,
    args: Any = None,
    result: Any = None,
) -> dict[str, Any]:
    """Append one JSON line to the audit trail. Args are masked; the result is only hashed."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "agent": agent,
        "tool": tool,
        "args": mask_obj(_truncate(args)) if args is not None else None,
        "result_hash": _hash(result) if result is not None else None,
    }
    line = mask_text(json.dumps(record, default=str))
    with _LOCK, open(trail_path(), "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    return record


# -------------------------------------------------------------- callbacks
def _agent_name(ctx: Any) -> str:
    return str(getattr(ctx, "agent_name", None) or "unknown")


def _response_texts(llm_response: Any) -> list[str]:
    content = getattr(llm_response, "content", None)
    parts = getattr(content, "parts", None) or []
    return [p.text for p in parts if getattr(p, "text", None)]


def _mask_request(llm_request: Any) -> list[str]:
    """Mask account numbers in everything the model is about to read."""
    texts: list[str] = []
    config = getattr(llm_request, "config", None)
    instruction = getattr(config, "system_instruction", None) if config is not None else None
    if isinstance(instruction, str):
        config.system_instruction = mask_text(instruction)
    for content in getattr(llm_request, "contents", None) or []:
        for part in getattr(content, "parts", None) or []:
            if getattr(part, "text", None):
                part.text = mask_text(part.text)
                texts.append(part.text)
            response = getattr(getattr(part, "function_response", None), "response", None)
            if response:
                part.function_response.response = mask_obj(response)
                texts.append(json.dumps(part.function_response.response, default=str))
    return texts


def before_model_callback(callback_context: Any, llm_request: Any) -> None:
    """Mask bank accounts before the model sees them, then log the call."""
    try:
        texts = _mask_request(llm_request)
        write_trail("model_request", _agent_name(callback_context), result=texts)
    except Exception:  # a guardrail must never crash the pipeline
        pass
    return None


def after_model_callback(callback_context: Any, llm_response: Any) -> None:
    try:
        write_trail("model_response", _agent_name(callback_context), result=_response_texts(llm_response))
    except Exception:
        pass
    return None


def before_tool_callback(tool: Any, args: dict, tool_context: Any) -> None:
    try:
        write_trail("tool_call", _agent_name(tool_context), tool=getattr(tool, "name", str(tool)), args=args)
    except Exception:
        pass
    return None


def after_tool_callback(tool: Any, args: dict, tool_context: Any, tool_response: Any) -> None:
    try:
        write_trail(
            "tool_result",
            _agent_name(tool_context),
            tool=getattr(tool, "name", str(tool)),
            args=args,
            result=tool_response,
        )
    except Exception:
        pass
    return None


# ----------------------------------------------------------------- wiring
_CALLBACKS = {
    "before_model_callback": before_model_callback,
    "after_model_callback": after_model_callback,
    "before_tool_callback": before_tool_callback,
    "after_tool_callback": after_tool_callback,
}


def iter_agents(agent: Any, _seen: set[int] | None = None) -> Iterator[Any]:
    """Yield an agent, its sub-agents and agents wrapped as tools (AgentTool)."""
    seen = _seen if _seen is not None else set()
    if id(agent) in seen:
        return
    seen.add(id(agent))
    yield agent
    for tool in getattr(agent, "tools", None) or []:
        inner = getattr(tool, "agent", None)
        if inner is not None:
            yield from iter_agents(inner, seen)
    for sub in getattr(agent, "sub_agents", None) or []:
        yield from iter_agents(sub, seen)


def _chain(agent: Any, field: str, fn: Any) -> None:
    existing = getattr(agent, field, None)
    if existing is None:
        setattr(agent, field, fn)
        return
    current = list(existing) if isinstance(existing, (list, tuple)) else [existing]
    if fn not in current:
        setattr(agent, field, current + [fn])


def attach_callbacks(root: Any) -> Any:
    """Attach the audit-trail and masking callbacks to every LlmAgent under root."""
    for agent in iter_agents(root):
        if isinstance(agent, LlmAgent):
            for field, fn in _CALLBACKS.items():
                _chain(agent, field, fn)
    return root
