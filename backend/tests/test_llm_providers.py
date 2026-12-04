from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from backend.llm_factory import ProviderController, build_chat_model, extract_text_content


class _DummySchema(BaseModel):
    city: str


def test_extract_text_content_normalizes_blocks_and_strips_reasoning():
    assert extract_text_content("<think>secret reasoning</think>Hello!") == "Hello!"
    blocks = [{"type": "thinking", "thinking": "hidden"}, {"type": "text", "text": "Kochi plan"}]
    assert extract_text_content(blocks) == "Kochi plan"


def test_build_chat_model_validation_and_missing_keys(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        build_chat_model("groq")
    with pytest.raises(ValueError, match="GOOGLE_API_KEY"):
        build_chat_model("gemini")
    with pytest.raises(ValueError, match="Unsupported LLM provider"):
        build_chat_model("unknown_provider")

    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    llm_g, model_g = build_chat_model("groq")
    assert model_g == "openai/gpt-oss-120b"
    assert llm_g is not None

    monkeypatch.setenv("GOOGLE_API_KEY", "test-gemini-key")
    llm_m, model_m = build_chat_model("gemini")
    assert model_m == "gemini-3.5-flash-lite"
    assert llm_m is not None


@pytest.mark.asyncio
async def test_provider_fallback_and_structured_retry(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-groq")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-gemini")

    failing_structured = MagicMock()
    failing_structured.ainvoke = AsyncMock(side_effect=RuntimeError("Groq timeout"))
    groq_mock = MagicMock()
    groq_mock.with_structured_output.return_value = failing_structured

    ok_structured = MagicMock()
    ok_structured.ainvoke = AsyncMock(return_value=_DummySchema(city="Munnar"))
    gemini_mock = MagicMock()
    gemini_mock.with_structured_output.return_value = ok_structured

    def _fake_build(prov, **kw):
        if prov == "groq":
            return groq_mock, "openai/gpt-oss-120b"
        return gemini_mock, "gemini-3.5-flash-lite"

    with patch("backend.llm_factory.build_chat_model", side_effect=_fake_build):
        ctrl = ProviderController("groq", "gemini")
        parsed, prov, model, fb, err = await ctrl.invoke_structured(_DummySchema, [HumanMessage(content="test")])
        assert parsed == _DummySchema(city="Munnar")
        assert prov == "gemini"
        assert fb is True
        # Groq retried at most once (2 attempts) before fallback
        assert failing_structured.ainvoke.call_count == 2


@pytest.mark.asyncio
async def test_both_providers_unavailable_degrades_to_deterministic(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    ctrl = ProviderController("groq", "gemini")
    parsed, prov, model, fb, err = await ctrl.invoke_structured(_DummySchema, [HumanMessage(content="test")])
    assert parsed is None
    assert prov == "deterministic"
    assert fb is True
