from __future__ import annotations

import os
import re
from typing import Any, List, Optional, Tuple, Type, TypeVar

from dotenv import load_dotenv
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from pydantic import BaseModel

load_dotenv()

T = TypeVar("T", bound=BaseModel)

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


def extract_text_content(content: Any) -> str:
    """Normalize string or multimodal/thinking block list responses to plain text without reasoning."""
    if isinstance(content, str):
        # Strip any accidental <think>...</think> blocks
        return re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
        return re.sub(r"<think>.*?</think>", "", "".join(parts), flags=re.DOTALL).strip()
    return str(content)


def build_chat_model(
    provider: str,
    *,
    model_name: Optional[str] = None,
    temperature: float = 0.2,
    timeout: Optional[float] = None,
    max_retries: Optional[int] = None,
    max_tokens: Optional[int] = None,
) -> Tuple[BaseChatModel, str]:
    """Build a configured LangChain chat model for 'groq' or 'gemini'."""
    prov = provider.strip().lower()
    req_timeout = timeout if timeout is not None else float(os.getenv("LLM_TIMEOUT_SECONDS", "20.0"))
    retries = max_retries if max_retries is not None else int(os.getenv("LLM_MAX_RETRIES", "1"))
    tokens = max_tokens if max_tokens is not None else int(os.getenv("LLM_MAX_TOKENS", "2048"))

    if prov == "groq":
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in environment variables.")
        chosen_model = model_name or os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL)
        llm = ChatGroq(
            model=chosen_model,
            api_key=api_key,
            temperature=temperature,
            timeout=req_timeout,
            max_retries=retries,
            max_tokens=tokens,
        )
        return llm, chosen_model

    if prov == "gemini":
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables.")
        chosen_model = model_name or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        llm = ChatGoogleGenerativeAI(
            model=chosen_model,
            google_api_key=api_key,
            temperature=temperature,
            timeout=req_timeout,
            max_retries=retries,
            max_output_tokens=tokens,
            convert_system_message_to_human=True,
        )
        return llm, chosen_model

    raise ValueError(f"Unsupported LLM provider: '{provider}'. Supported: groq, gemini, deterministic.")


def get_llm(model_name: Optional[str] = None, temperature: float = 0.7) -> BaseChatModel:
    """Preserved legacy factory returning Gemini by default for /api/chat and legacy graph."""
    llm, _ = build_chat_model("gemini", model_name=model_name, temperature=temperature)
    return llm


class ProviderController:
    """Centralized LLM invocation controller with primary -> fallback -> deterministic degradation."""

    def __init__(self, primary_override: Optional[str] = None, fallback_override: Optional[str] = None) -> None:
        self.primary = (primary_override or os.getenv("LLM_PROVIDER", "groq")).strip().lower()
        self.fallback = (fallback_override or os.getenv("LLM_FALLBACK_PROVIDER", "gemini")).strip().lower()

    def _candidate_providers(self) -> List[str]:
        if self.primary == "deterministic":
            return []
        ordered = [self.primary]
        if self.fallback and self.fallback != self.primary and self.fallback != "deterministic":
            ordered.append(self.fallback)
        return ordered

    async def invoke_structured(
        self,
        schema: Type[T],
        messages: List[BaseMessage],
        *,
        temperature: float = 0.1,
    ) -> Tuple[Optional[T], str, str, bool, Optional[str]]:
        """
        Invoke primary provider (with 1 structured retry), then fallback provider.
        Returns: (parsed_model_or_None, provider_used, model_used, fallback_used, error_reason)
        """
        providers = self._candidate_providers()
        if not providers:
            return None, "deterministic", "deterministic", False, "Deterministic mode configured"

        errors: List[str] = []
        for idx, prov in enumerate(providers):
            try:
                llm, model_used = build_chat_model(prov, temperature=temperature)
                structured_llm = llm.with_structured_output(schema)
                for attempt in range(2):  # at most 1 controlled retry
                    try:
                        res = await structured_llm.ainvoke(messages)
                        if isinstance(res, schema):
                            return res, prov, model_used, idx > 0, "; ".join(errors) if errors else None
                        if isinstance(res, dict):
                            return schema.model_validate(res), prov, model_used, idx > 0, "; ".join(errors) if errors else None
                    except Exception as inner_e:
                        if attempt == 1:
                            raise inner_e
            except Exception as e:
                errors.append(f"{prov}: {type(e).__name__}")

        return None, "deterministic", "deterministic", True, "; ".join(errors)

    async def invoke_text(
        self,
        messages: List[BaseMessage],
        *,
        temperature: float = 0.4,
    ) -> Tuple[Optional[str], str, str, bool, Optional[str]]:
        providers = self._candidate_providers()
        if not providers:
            return None, "deterministic", "deterministic", False, "Deterministic mode configured"

        errors: List[str] = []
        for idx, prov in enumerate(providers):
            try:
                llm, model_used = build_chat_model(prov, temperature=temperature)
                resp = await llm.ainvoke(messages)
                text = extract_text_content(resp.content)
                if text:
                    return text, prov, model_used, idx > 0, "; ".join(errors) if errors else None
            except Exception as e:
                errors.append(f"{prov}: {type(e).__name__}")

        return None, "deterministic", "deterministic", True, "; ".join(errors)
