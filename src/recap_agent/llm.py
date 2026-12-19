import os

from dotenv import load_dotenv
from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI

DEFAULT_MODEL = "gemini-3.5-flash-lite"


def model_name(override: str | None = None) -> str:
    load_dotenv()
    return override or os.getenv("GEMINI_MODEL") or DEFAULT_MODEL


def make_model(override: str | None = None) -> BaseChatModel:
    return ChatGoogleGenerativeAI(model=model_name(override), temperature=0)
