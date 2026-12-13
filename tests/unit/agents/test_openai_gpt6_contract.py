from __future__ import annotations

import json
from typing import Any, cast

import httpx2
import pytest
from openai import OpenAI
from openai.types.shared import ChatModel

from agentrules.config.agents import MODEL_PRESETS
from agentrules.core.agents.base import ReasoningMode
from agentrules.core.agents.openai import OpenAIArchitect
from agentrules.core.agents.openai.client import execute_request, set_client
from agentrules.core.agents.openai.request_builder import prepare_request


class FakeResponses:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def create(self, **payload: Any) -> dict[str, Any]:
        self.calls.append(payload)
        return {"output": [{"type": "message", "content": [{"type": "output_text", "text": "ok"}]}]}


class FakeClient:
    def __init__(self) -> None:
        self.responses = FakeResponses()


REQUIRED_REASONING = ("low", "medium", "high", "xhigh", "max")
OPTIONAL_REASONING = ("none", *REQUIRED_REASONING)
GPT6_MODELS: tuple[tuple[str, ChatModel, tuple[str, ...]], ...] = (
    ("gpt63-astra", "gpt-6.3-astra", REQUIRED_REASONING),
    ("gpt62-astra", "gpt-6.2-astra", REQUIRED_REASONING),
    ("gpt62-sol", "gpt-6.2-sol", REQUIRED_REASONING),
    ("gpt61-terra", "gpt-6.1-terra", OPTIONAL_REASONING),
    ("gpt6-astra", "gpt-6-astra", REQUIRED_REASONING),
    ("gpt61-sol", "gpt-6.1-sol", REQUIRED_REASONING),
    ("gpt6-sol", "gpt-6-sol", OPTIONAL_REASONING),
    ("gpt6-luna", "gpt-6-luna", OPTIONAL_REASONING),
)


@pytest.mark.parametrize(("key_prefix", "wire_model", "efforts"), GPT6_MODELS)
def test_gpt6_picker_presets_dispatch_exact_wire_effort(
    key_prefix: str, wire_model: str, efforts: tuple[str, ...]
) -> None:
    requests: list[httpx2.Request] = []
    expected_keys = [f"{key_prefix}-{'default' if effort == 'medium' else effort}" for effort in efforts]
    assert {key for key in MODEL_PRESETS if key.startswith(f"{key_prefix}-")} == set(expected_keys)

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"id": "resp_mocked", "output": []})

    with OpenAI(
        api_key="test-key",
        base_url="https://example.test/v1",
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    ) as client:
        set_client(client)
        try:
            for key in expected_keys:
                config = MODEL_PRESETS[key]["config"]
                assert config.max_input_tokens == 922_000
                prepared = prepare_request(
                    model_name=config.model_name,
                    content="Inspect this change",
                    system_prompt="Summarize findings.",
                    reasoning=config.reasoning,
                    temperature=config.temperature,
                    tools=[{"type": "function", "name": "lookup", "parameters": {"type": "object"}}],
                    text_verbosity=config.text_verbosity,
                    use_responses_api=True,
                    structured_text={
                        "format": {"type": "json_schema", "name": "result", "schema": {"type": "object"}},
                    },
                )
                execute_request(prepared)
        finally:
            set_client(None)

    assert len(requests) == len(efforts)
    for request, effort in zip(requests, efforts, strict=True):
        assert (request.method, request.url.path) == ("POST", "/v1/responses")
        sent = json.loads(request.content)
        assert sent["model"] == wire_model
        assert sent["reasoning"] == {"effort": effort}
        assert sent["instructions"] == "Summarize findings."
        assert sent["tools"][0]["name"] == "lookup"
        assert sent["tool_choice"] == "auto"
        assert sent["text"]["format"]["type"] == "json_schema"
        assert "temperature" not in sent


@pytest.mark.asyncio
@pytest.mark.parametrize("wire_model", [model for _, model, efforts in GPT6_MODELS if "none" not in efforts])
async def test_gpt6_reasoning_none_fails_before_dispatch(wire_model: str) -> None:
    fake = FakeClient()
    set_client(cast(OpenAI, fake))
    try:
        architect = OpenAIArchitect(model_name=wire_model, reasoning=ReasoningMode.DISABLED)
        result = await architect.analyze({"formatted_prompt": "Inspect this change"})
        assert "does not support reasoning effort 'none'" in result["error"]
        assert fake.responses.calls == []
    finally:
        set_client(None)


@pytest.mark.parametrize("wire_model", [model for _, model, _ in GPT6_MODELS])
def test_gpt6_rejects_minimal_effort(wire_model: str) -> None:
    with pytest.raises(ValueError, match="does not support reasoning effort 'minimal'"):
        prepare_request(
            model_name=wire_model,
            content="Inspect this change",
            reasoning=ReasoningMode.MINIMAL,
            temperature=None,
            tools=None,
            text_verbosity=None,
            use_responses_api=True,
        )
