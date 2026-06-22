from __future__ import annotations

import math


class TokenCounter:
    """Uses tiktoken when installed, with a deterministic local fallback."""

    def __init__(self, model: str = "gpt-4o-mini") -> None:
        self._encoding = None
        try:
            import tiktoken
            self._encoding = tiktoken.encoding_for_model(model)
        except Exception:
            # tiktoken may be installed while its encoding data is unavailable
            # (for example, during first use without network access). Token
            # estimation must remain usable in local/offline mode.
            self._encoding = None

    def count(self, text: str) -> int:
        if not text:
            return 0
        if self._encoding is not None:
            return len(self._encoding.encode(text))
        # More stable than words/0.75 for tables, code, and non-English text.
        return max(1, math.ceil(len(text) / 4))

    def truncate(self, text: str, budget: int) -> str:
        if budget <= 0:
            return ""
        if self.count(text) <= budget:
            return text
        if self._encoding is not None:
            return self._encoding.decode(self._encoding.encode(text)[:budget]).rstrip()
        return text[: budget * 4].rsplit(" ", 1)[0].rstrip()
