import json

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.errors import AppError
from app.models import Base, LLMCallLog
from app.providers.llm import (
    LLMProvider,
    LLMProviderError,
    LLMResponse,
    LLMUsage,
    MockLLMProvider,
    OpenAICompatibleProvider,
)
from app.services.llm_service import LLMService, build_llm_provider


@pytest.fixture
def db_session() -> Session:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    with session_factory() as session:
        yield session


def test_llm_service_uses_mock_provider_and_writes_success_log(db_session: Session) -> None:
    service = LLMService(
        provider=MockLLMProvider(model_name="mock-test-model"),
        session=db_session,
    )

    text = service.generate_text("请总结这家公司。", prompt_version="research_v1")

    assert "Mock LLM response" in text

    logs = db_session.scalars(select(LLMCallLog)).all()
    assert len(logs) == 1
    assert logs[0].request_id.startswith("mock_")
    assert logs[0].model_name == "mock-test-model"
    assert logs[0].prompt_version == "research_v1"
    assert logs[0].prompt_tokens > 0
    assert logs[0].completion_tokens > 0
    assert logs[0].total_tokens == logs[0].prompt_tokens + logs[0].completion_tokens
    assert logs[0].latency_ms is not None
    assert logs[0].status == "SUCCESS"
    assert logs[0].error_message is None


def test_llm_service_wraps_provider_error_and_writes_error_log(db_session: Session) -> None:
    class FailingProvider(LLMProvider):
        @property
        def model_name(self) -> str:
            return "failing-model"

        def generate_text(self, prompt: str) -> LLMResponse:
            raise LLMProviderError("provider failed with sk-test-secret")

    service = LLMService(provider=FailingProvider(), session=db_session)

    with pytest.raises(AppError) as exc_info:
        service.generate_text("hello", prompt_version="research_v1")

    assert exc_info.value.code == "LLM_PROVIDER_ERROR"
    assert exc_info.value.status_code == 502

    logs = db_session.scalars(select(LLMCallLog)).all()
    assert len(logs) == 1
    assert logs[0].model_name == "failing-model"
    assert logs[0].prompt_version == "research_v1"
    assert logs[0].prompt_tokens == 0
    assert logs[0].completion_tokens == 0
    assert logs[0].total_tokens == 0
    assert logs[0].status == "ERROR"
    assert logs[0].error_message is not None
    assert "sk-test-secret" not in logs[0].error_message


def test_build_llm_provider_uses_mock_without_api_key() -> None:
    settings = Settings(
        PROJECT_NAME="stock-research-copilot-test",
        ENVIRONMENT="test",
        LOG_LEVEL="INFO",
        CORS_ORIGINS="http://localhost:3000",
        DATABASE_URL="postgresql+psycopg://test:test@localhost:5432/test",
        REDIS_URL="redis://localhost:6379/15",
        LLM_BASE_URL="https://api.openai.com/v1",
        LLM_API_KEY="",
        LLM_MODEL="gpt-test",
        LLM_TIMEOUT_SECONDS=5,
    )

    provider = build_llm_provider(settings)

    assert isinstance(provider, MockLLMProvider)


def test_openai_compatible_provider_sends_chat_completion_request() -> None:
    captured_request: httpx.Request | None = None

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_request
        captured_request = request
        return httpx.Response(
            status_code=200,
            json={
                "id": "chatcmpl_test",
                "request_id": "req_test",
                "model": "provider-returned-model",
                "choices": [{"message": {"role": "assistant", "content": "分析结果"}}],
                "usage": {
                    "prompt_tokens": 3,
                    "completion_tokens": 4,
                    "total_tokens": 7,
                },
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = OpenAICompatibleProvider(
        base_url="https://llm.example.test/v1",
        api_key=SecretStr("secret-key"),
        model="test-model",
        timeout_seconds=5,
        client=client,
    )

    response = provider.generate_text("hello")

    assert response.text == "分析结果"
    assert response.request_id == "req_test"
    assert response.model_name == "provider-returned-model"
    assert response.usage == LLMUsage(prompt_tokens=3, completion_tokens=4, total_tokens=7)
    assert captured_request is not None
    assert str(captured_request.url) == "https://llm.example.test/v1/chat/completions"
    assert captured_request.headers["authorization"] == "Bearer secret-key"
    assert captured_request.headers["content-type"] == "application/json"
    assert captured_request.read()
    assert captured_request.content
    payload = json.loads(captured_request.content)
    assert payload == {
        "model": "test-model",
        "messages": [{"role": "user", "content": "hello"}],
    }


def test_openai_compatible_provider_returns_sanitized_error() -> None:
    client = httpx.Client(
        transport=httpx.MockTransport(lambda _request: httpx.Response(status_code=500))
    )
    provider = OpenAICompatibleProvider(
        base_url="https://llm.example.test/v1",
        api_key=SecretStr("secret-key"),
        model="test-model",
        timeout_seconds=5,
        client=client,
    )

    with pytest.raises(LLMProviderError) as exc_info:
        provider.generate_text("hello")

    assert "500" in str(exc_info.value)
    assert "secret-key" not in str(exc_info.value)
