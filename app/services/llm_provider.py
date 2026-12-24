"""LLM provider abstraction for mock, OpenAI-compatible, and local models."""

from typing import Protocol

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from app.config import get_settings


class LLMProvider(Protocol):
    def generate(self, prompt: str) -> str:
        """Generate a response for a prompt."""


class MockLLMProvider:
    """Deterministic provider used for tests and offline execution."""

    def generate(self, prompt: str) -> str:
        return "Deterministic mock recommendation grounded by retrieved policy context."


class ChatLLMProvider:
    """OpenAI-compatible chat provider, including local OpenAI-compatible servers."""

    def __init__(self, provider: str) -> None:
        settings = get_settings()
        if provider == "local":
            base_url = settings.local_llm_base_url
            model = settings.local_llm_model
            api_key = "local"
        else:
            base_url = settings.openai_base_url
            model = settings.openai_model
            api_key = settings.openai_api_key
        self._chat = ChatOpenAI(
            model=model,
            api_key=SecretStr(api_key),
            base_url=base_url,
            temperature=0,
        )

    def generate(self, prompt: str) -> str:
        response = self._chat.invoke([HumanMessage(content=prompt)])
        return str(response.content)


def get_llm_provider() -> LLMProvider:
    """Create the configured provider without coupling workflow nodes to SDKs."""

    provider = get_settings().llm_provider.lower()
    if provider in {"openai", "local"}:
        return ChatLLMProvider(provider)
    return MockLLMProvider()
