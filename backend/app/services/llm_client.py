"""Unified LLM client supporting Google Gemini, OpenAI-compatible APIs, and safe fallback."""

import json
import logging
import re
from typing import Any, Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMClient:
    """Handles structured JSON completions with Gemini, OpenAI, or graceful offline fallback."""

    def __init__(self, provider: Optional[str] = None):
        self.requested_provider = (provider or settings.LLM_PROVIDER or "auto").lower()

    def resolve_provider(self) -> str:
        if self.requested_provider == "heuristic":
            return "heuristic"
        if self.requested_provider == "gemini" and settings.GEMINI_API_KEY:
            return "gemini"
        if self.requested_provider == "openai" and settings.OPENAI_API_KEY:
            return "openai"
        if self.requested_provider == "auto":
            if settings.GEMINI_API_KEY:
                return "gemini"
            if settings.OPENAI_API_KEY:
                return "openai"
        return "heuristic"

    def generate_json(self, system_prompt: str, user_prompt: str) -> Optional[dict[str, Any]]:
        """Call the configured LLM and parse JSON output; return None if unavailable or on error."""
        provider = self.resolve_provider()
        if provider == "heuristic":
            return None

        try:
            if provider == "gemini":
                return self._call_gemini(system_prompt, user_prompt)
            if provider == "openai":
                return self._call_openai(system_prompt, user_prompt)
        except Exception as exc:
            logger.warning("LLM provider '%s' failed; falling back to deterministic engine: %s", provider, exc)
        return None

    def _call_gemini(self, system_prompt: str, user_prompt: str) -> Optional[dict[str, Any]]:
        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            system_instruction=system_prompt,
            generation_config={"response_mime_type": "application/json", "temperature": 0.3},
        )
        response = model.generate_content(user_prompt)
        text = getattr(response, "text", None)
        if not text:
            return None
        return self._extract_json(text)

    def _call_openai(self, system_prompt: str, user_prompt: str) -> Optional[dict[str, Any]]:
        from openai import OpenAI

        client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,
            timeout=30.0,
        )
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )
        content = response.choices[0].message.content if response.choices else None
        if not content:
            return None
        return self._extract_json(content)

    @staticmethod
    def _extract_json(raw_text: str) -> Optional[dict[str, Any]]:
        cleaned = raw_text.strip()
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
        if fence_match:
            cleaned = fence_match.group(1).strip()
        try:
            parsed = json.loads(cleaned)
            return parsed if isinstance(parsed, dict) else {"items": parsed}
        except json.JSONDecodeError:
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start != -1 and end > start:
                try:
                    return json.loads(cleaned[start : end + 1])
                except json.JSONDecodeError:
                    return None
            return None
