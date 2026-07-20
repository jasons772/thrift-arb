"""
thrift_arb/claude_client.py

Thin Anthropic API wrapper for batch scoring listings. Fresh
implementation, not a copy from the trading bot (its Claude usage is
scattered across morning_brief.py and several scorers, none of which
are clean modules to import).

Model selection defaults to Sonnet for scoring workloads (good
price/quality balance). Override via env var CLAUDE_MODEL if needed.
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any

from anthropic import Anthropic


log = logging.getLogger(__name__)

DEFAULT_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6")
DEFAULT_MAX_TOKENS = 4096


class ClaudeClient:
    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        self.model = model
        self._client = Anthropic()  # reads ANTHROPIC_API_KEY from env

    def complete(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = DEFAULT_MAX_TOKENS,
    ) -> str:
        resp = self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )
        return resp.content[0].text

    def complete_json(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = DEFAULT_MAX_TOKENS,
    ) -> Any:
        """Call complete() and parse response as JSON. Raises ValueError
        if the model returned something that doesn't parse."""
        raw = self.complete(system_prompt, user_message, max_tokens=max_tokens)
        # Strip common code-fence wrapping some models emit
        text = raw.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text
            if text.endswith("```"):
                text = text.rsplit("```", 1)[0]
        try:
            return json.loads(text.strip())
        except json.JSONDecodeError as e:
            log.error("Claude response not valid JSON: %r", raw[:500])
            raise ValueError(f"non-JSON response: {e}") from e
