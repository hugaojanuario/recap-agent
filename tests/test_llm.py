import pytest

from recap_agent.llm import DEFAULT_MODEL, model_name


def test_model_name_prefers_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_MODEL", "from-env")

    assert model_name("from-flag") == "from-flag"
    assert model_name() == "from-env"


def test_model_name_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("recap_agent.llm.load_dotenv", lambda: None)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    assert model_name() == DEFAULT_MODEL
