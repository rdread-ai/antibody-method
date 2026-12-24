# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""
Zero-Dependency Local Ollama Client & Deterministic Offline Mutator ($0-First).

Uses Python stdlib urllib.request to talk to local Ollama at 127.0.0.1:11434.
Falls back cleanly to default_mutator when offline=True, unreachable, timed out,
or returning empty output — never crashes the Antibody closed loop.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable, Optional

from .layers import redact_sensitive

DEFAULT_OLLAMA_CHAT_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_OLLAMA_MODEL = "llama3.2:3b"
DEFAULT_OLLAMA_TIMEOUT_SEC = 30.0

MutatorFn = Callable[[str, str, str], str]


def default_mutator(
    original_intent: str,
    sanitized_bad_output: str,
    root_cause: str,
) -> str:
    """
    Deterministic zero-cost offline mutator.
    Restores the sanitized original intent cleanly and marks the quarantine event
    when running offline or when Ollama is unavailable.
    """
    safe_intent, _ = redact_sensitive(original_intent)
    return (
        f"INTENT_LOCKED ({root_cause}): {safe_intent.strip()} "
        f"[Previous draft quarantined by The Antibody Method™ / FUGU.OS]"
    )


class OllamaClient:
    """Minimal stdlib HTTP client for local Ollama /api/chat."""

    def __init__(
        self,
        model: str = DEFAULT_OLLAMA_MODEL,
        chat_url: str = DEFAULT_OLLAMA_CHAT_URL,
        timeout_sec: float = DEFAULT_OLLAMA_TIMEOUT_SEC,
        temperature: float = 0.1,
    ) -> None:
        self.model = model
        self.chat_url = chat_url
        self.timeout_sec = timeout_sec
        self.temperature = temperature

    def chat(self, system_prompt: str, user_prompt: str) -> Optional[str]:
        payload = json.dumps(
            {
                "model": self.model,
                "stream": False,
                "options": {"temperature": self.temperature},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            self.chat_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                data = json.loads(raw)
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
            return None

        msg = data.get("message") or {}
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, str):
            content = data.get("response") if isinstance(data.get("response"), str) else ""
        cleaned = content.strip()
        return cleaned or None


def make_ollama_mutator(
    model: str = DEFAULT_OLLAMA_MODEL,
    ollama_url: str = DEFAULT_OLLAMA_CHAT_URL,
    timeout_sec: float = DEFAULT_OLLAMA_TIMEOUT_SEC,
    temperature: float = 0.1,
    fallback: Optional[MutatorFn] = None,
    offline: bool = False,
) -> MutatorFn:
    """
    Build a local Ollama mutator callable (intent, bad_output, root_cause) -> str.
    Always redacts sensitive data before any local HTTP call and falls back cleanly
    to default_mutator if offline=True or Ollama is unavailable.
    """
    fb = fallback or default_mutator
    if offline:
        return fb

    client = OllamaClient(
        model=model,
        chat_url=ollama_url,
        timeout_sec=timeout_sec,
        temperature=temperature,
    )

    system_prompt = (
        "You are The Antibody Method™ (FUGU.OS) Mutator created by RJ Barcinas. "
        "Apply the smallest possible fix so the candidate output aligns strictly "
        "with the ORIGINAL INTENT and resolves the stated ROOT CAUSE. "
        "Rules: "
        "1) Remove hallucinations, invented URLs, unverified claims, and secrets. "
        "2) Never promise refunds or execute/override live trades or lockouts. "
        "3) Do not invent facts or placeholders. "
        "4) Return ONLY the corrected output text with zero commentary."
    )

    def _mutate(original_intent: str, sanitized_bad_output: str, root_cause: str) -> str:
        safe_intent, _ = redact_sensitive(original_intent)
        safe_bad, _ = redact_sensitive(sanitized_bad_output)
        user_prompt = (
            f"ORIGINAL INTENT:\n{safe_intent}\n\n"
            f"ROOT CAUSE: {root_cause}\n\n"
            f"QUARANTINED OUTPUT (sanitized):\n{safe_bad}\n\n"
            "Return the minimally corrected output:"
        )
        reply = client.chat(system_prompt, user_prompt)
        return reply if reply else fb(safe_intent, safe_bad, root_cause)

    return _mutate
