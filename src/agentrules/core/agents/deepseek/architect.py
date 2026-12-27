"""DeepSeek provider implementation of ``BaseArchitect``."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Iterator
from typing import Any

from agentrules.core.agents.base import BaseArchitect, ModelProvider, ReasoningMode
from agentrules.core.streaming import StreamChunk, StreamEventType
from agentrules.core.utils.async_stream import iterate_in_thread
from agentrules.core.utils.structured_outputs import (
    augment_prompt_for_json_mode,
    build_chat_json_object_response_format,
    extract_phase2_agents,
    get_phase_model_response_schema,
    resolve_phase_result_value,
    resolve_structured_output_mode,
)
from agentrules.core.utils.system_prompt import build_agent_system_prompt, resolve_system_prompt
from agentrules.core.utils.token_estimator import compute_effective_limits, estimate_tokens

from .client import execute_chat_completion, get_client
from .config import ModelDefaults, resolve_base_url, resolve_model_alias, resolve_model_defaults
from .prompting import default_prompt_template
from .prompting import format_prompt as format_analysis_prompt
from .request_builder import PreparedRequest, prepare_request
from .response_parser import parse_response
from .tooling import DEEPSEEK_TOOL_HISTORY_KEY, resolve_tool_config

logger = logging.getLogger("project_extractor")


class DeepSeekArchitect(BaseArchitect):
    """Architect implementation backed by DeepSeek's OpenAI-compatible API."""

    def __init__(
        self,
        model_name: str = "deepseek-flash",
        reasoning: ReasoningMode | None = None,
        temperature: float | None = None,
        name: str | None = None,
        role: str | None = None,
        responsibilities: list[str] | None = None,
        prompt_template: str | None = None,
        system_prompt: str | None = None,
        base_url: str | None = None,
        tools_config: dict[str, Any] | None = None,
        model_config: Any | None = None,
    ) -> None:
        resolved_model_name, compatibility_reasoning = resolve_model_alias(model_name)
        self._defaults: ModelDefaults = resolve_model_defaults(resolved_model_name)
        effective_reasoning = reasoning or compatibility_reasoning or self._defaults.default_reasoning

        self._client_override: Any | None = None
        thinking_enabled = (
            self._defaults.supports_thinking_toggle
            and effective_reasoning not in {ReasoningMode.DISABLED, ReasoningMode.TEMPERATURE}
        )
        effective_temperature = temperature if self._defaults.supports_sampling and not thinking_enabled else None
        if temperature is not None and effective_temperature is None:
            logger.info(
                (
                    "[bold teal]%s:[/bold teal] Ignoring temperature %.2f because %s "
                    "does not accept sampling parameters in the selected mode."
                ),
                name or "DeepSeek Architect",
                temperature,
                resolved_model_name,
            )

        super().__init__(
            provider=ModelProvider.DEEPSEEK,
            model_name=resolved_model_name,
            reasoning=effective_reasoning,
            temperature=effective_temperature,
            name=name,
            role=role,
            responsibilities=responsibilities,
            tools_config=tools_config,
            model_config=model_config,
            system_prompt=system_prompt,
        )

        self.prompt_template = prompt_template or default_prompt_template()
        self.base_url = resolve_base_url(base_url)

    @property
    def supports_streaming(self) -> bool:
        return True

    # Public API -----------------------------------------------------------------
    def format_prompt(self, context: dict[str, Any]) -> str:
        return format_analysis_prompt(
            template=self.prompt_template,
            agent_name=self.name or "DeepSeek Architect",
            agent_role=self.role or "code architecture analysis",
            responsibilities=self.responsibilities,
            context=context,
        )

    def _resolve_system_prompt(self, context: dict[str, Any] | None = None) -> str | None:
        default_prompt = self.system_prompt
        if not default_prompt:
            default_prompt = build_agent_system_prompt(
                agent_name=self.name or "DeepSeek Architect",
                agent_role=self.role or "code architecture analysis",
                responsibilities=self.responsibilities,
            )
        return resolve_system_prompt(context=context, default_prompt=default_prompt)

    async def analyze(self, context: dict[str, Any], tools: list[Any] | None = None) -> dict[str, Any]:
        try:
            message_history: list[dict[str, Any]] | None = None
            if DEEPSEEK_TOOL_HISTORY_KEY in context:
                context = context.copy()
                message_history = context.pop(DEEPSEEK_TOOL_HISTORY_KEY)
            phase_name = context.get("_structured_output_phase")
            content = "" if message_history else context.get("formatted_prompt") or self.format_prompt(context)
            system_prompt = self._resolve_system_prompt(context)
            force_unstructured = bool(context.get("_force_unstructured_output"))
            mode = (
                "disabled"
                if force_unstructured
                else resolve_structured_output_mode(
                    provider=self.provider,
                    model_name=self.model_name,
                    phase=phase_name,
                )
            )
            response_format = (
                build_chat_json_object_response_format(self.provider, phase_name)
                if mode == "json_object"
                else None
            )
            if response_format is not None:
                content = augment_prompt_for_json_mode(content, phase_name)
            elif get_phase_model_response_schema(phase_name) is not None:
                logger.info(
                    (
                        "[bold teal]%s:[/bold teal] Structured output disabled for %s on model %s; "
                        "using plain-text fallback."
                    ),
                    self.name or "DeepSeek Architect",
                    phase_name or "this phase",
                    self.model_name,
                )

            provider_tools = resolve_tool_config(
                tools,
                self.tools_config,
                allow_tools=self._defaults.tools_allowed,
            )

            tools_requested = bool(tools or (self.tools_config and self.tools_config.get("enabled")))
            if tools_requested and not self._defaults.tools_allowed:
                logger.info(
                    (
                        "[bold teal]%s:[/bold teal] Ignoring tool configuration because %s "
                        "does not support function calling."
                    ),
                    self.name or "DeepSeek Architect",
                    self.model_name,
                )

            prepared = self._prepare_request(
                content,
                provider_tools,
                system_prompt=system_prompt,
                response_format=response_format,
                message_history=message_history,
            )
            self._log_token_estimate(prepared)

            from agentrules.core.utils.model_config_helper import get_model_config_name  # Local import to avoid cycles

            model_config_name = get_model_config_name(self)
            agent_name = self.name or f"DeepSeek {self.model_name.replace('-', ' ').title()}"
            detail_parts: list[str] = []
            if provider_tools:
                detail_parts.append("with tools enabled")
            thinking = prepared.payload.get("extra_body", {}).get("thinking", {})
            if thinking.get("type"):
                detail_parts.append(f"thinking={thinking['type']}")
            if prepared.payload.get("reasoning_effort"):
                detail_parts.append(f"reasoning_effort={prepared.payload['reasoning_effort']}")
            if self._defaults.max_output_tokens:
                detail_parts.append(f"max_tokens={self._defaults.max_output_tokens}")

            detail_suffix = f" ({', '.join(detail_parts)})" if detail_parts else ""
            logger.info(
                f"[bold teal]{agent_name}:[/bold teal] Sending request to {self.model_name} "
                f"(Config: {model_config_name}){detail_suffix}"
            )

            response = await asyncio.to_thread(self._execute, prepared)

            logger.info(
                f"[bold green]{agent_name}:[/bold green] Received response from {self.model_name}"
            )

            parsed = parse_response(
                response,
                native_tool_history=message_history is not None,
                thinking_enabled=thinking.get("type") == "enabled",
            )
            results: dict[str, Any] = {
                "agent": agent_name,
                "findings": parsed.findings,
            }

            if message_history is None:
                results["reasoning"] = parsed.reasoning
                results["tool_calls"] = parsed.tool_calls
            elif parsed.assistant_tool_turn is not None:
                results["findings"] = None
                results[DEEPSEEK_TOOL_HISTORY_KEY] = [*prepared.payload["messages"], parsed.assistant_tool_turn]

            if parsed.tool_calls:
                logger.info(
                    f"[bold teal]{agent_name}:[/bold teal] Model requested tool call(s)."
                )

            return results
        except Exception as exc:  # pragma: no cover - defensive logging
            agent_name = self.name or "DeepSeek Architect"
            logger.error(f"[bold red]Error in {agent_name}:[/bold red] {str(exc)}")
            return {
                "agent": agent_name,
                "error": str(exc),
            }

    def stream_analyze(
        self,
        context: dict[str, Any],
        tools: list[Any] | None = None,
    ) -> AsyncIterator[StreamChunk]:
        async def _generator() -> AsyncIterator[StreamChunk]:
            content = context.get("formatted_prompt") or self.format_prompt(context)
            system_prompt = self._resolve_system_prompt(context)

            provider_tools = resolve_tool_config(
                tools,
                self.tools_config,
                allow_tools=self._defaults.tools_allowed,
            )

            tools_requested = bool(tools or (self.tools_config and self.tools_config.get("enabled")))
            if tools_requested and not self._defaults.tools_allowed:
                logger.info(
                    (
                        "[bold teal]%s:[/bold teal] Ignoring tool configuration because %s "
                        "does not support function calling."
                    ),
                    self.name or "DeepSeek Architect",
                    self.model_name,
                )

            prepared = self._prepare_request(content, provider_tools, system_prompt=system_prompt)
            self._log_token_estimate(prepared)

            from agentrules.core.utils.model_config_helper import get_model_config_name  # Local import to avoid cycles

            model_config_name = get_model_config_name(self)
            agent_name = self.name or f"DeepSeek {self.model_name.replace('-', ' ').title()}"
            detail_parts: list[str] = []
            if provider_tools:
                detail_parts.append("with tools enabled")
            thinking = prepared.payload.get("extra_body", {}).get("thinking", {})
            if thinking.get("type"):
                detail_parts.append(f"thinking={thinking['type']}")
            if prepared.payload.get("reasoning_effort"):
                detail_parts.append(f"reasoning_effort={prepared.payload['reasoning_effort']}")
            if self._defaults.max_output_tokens:
                detail_parts.append(f"max_tokens={self._defaults.max_output_tokens}")

            detail_suffix = f" ({', '.join(detail_parts)})" if detail_parts else ""
            logger.info(
                f"[bold teal]{agent_name}:[/bold teal] Streaming request to {self.model_name} "
                f"(Config: {model_config_name}){detail_suffix}"
            )

            try:
                async for chunk in iterate_in_thread(lambda: self._stream_dispatch(prepared)):
                    yield chunk
            except Exception as exc:  # pragma: no cover - defensive logging
                logger.error(
                    f"[bold red]Streaming error in {agent_name}:[/bold red] {str(exc)}"
                )
                raise

        return _generator()

    async def create_analysis_plan(self, phase1_results: dict, prompt: str | None = None) -> dict[str, Any]:
        context: dict[str, Any] = {"phase1_results": phase1_results}
        if prompt:
            context["formatted_prompt"] = prompt
        return await self._run_phase_request(
            context,
            phase_name="phase2",
            result_key="plan",
            empty_value="No plan generated",
        )

    async def synthesize_findings(self, phase3_results: dict, prompt: str | None = None) -> dict[str, Any]:
        context: dict[str, Any] = {"phase3_results": phase3_results}
        if prompt:
            context["formatted_prompt"] = prompt
        return await self._run_phase_request(
            context,
            phase_name="phase4",
            result_key="analysis",
            empty_value="No synthesis generated",
        )

    async def final_analysis(self, consolidated_report: dict, prompt: str | None = None) -> dict[str, Any]:
        context: dict[str, Any] = {"consolidated_report": consolidated_report}
        if prompt:
            context["formatted_prompt"] = prompt
        return await self._run_phase_request(
            context,
            phase_name="final",
            result_key="analysis",
            empty_value="No final analysis generated",
        )

    async def consolidate_results(self, all_results: dict, prompt: str | None = None) -> dict[str, Any]:
        context: dict[str, Any] = {"all_results": all_results}
        if prompt:
            context["formatted_prompt"] = prompt
        response = await self._run_phase_request(
            context,
            phase_name="phase5",
            result_key="report",
            empty_value="No report generated",
            include_phase=True,
        )
        response.setdefault("phase", "Consolidation")
        return response

    # Client management ----------------------------------------------------------
    @property
    def client(self) -> Any:
        """
        Expose the underlying client for backwards compatibility with existing tests.
        """
        if self._client_override is not None:
            return self._client_override
        from .client import get_client  # Local import to avoid cycles

        return get_client(self.base_url)

    @client.setter
    def client(self, value: Any) -> None:
        self._client_override = value

    def _execute(self, prepared: PreparedRequest) -> Any:
        if self._client_override is not None:
            return self._client_override.chat.completions.create(**prepared.payload)
        return execute_chat_completion(prepared.payload, base_url=self.base_url)

    # Internal helpers -----------------------------------------------------------
    def _prepare_request(
        self,
        content: str,
        tools: list[Any] | None,
        *,
        system_prompt: str | None = None,
        response_format: dict[str, Any] | None = None,
        message_history: list[dict[str, Any]] | None = None,
    ) -> PreparedRequest:
        return prepare_request(
            model_name=self.model_name,
            content=content,
            system_prompt=system_prompt if system_prompt is not None else self._resolve_system_prompt(None),
            reasoning=self.reasoning,
            defaults=self._defaults,
            tools=tools,
            temperature=self.temperature,
            response_format=response_format,
            message_history=message_history,
        )

    def _log_token_estimate(self, prepared: PreparedRequest) -> None:
        result = estimate_tokens(
            provider=self.provider,
            model_name=self.model_name,
            payload=prepared.payload,
            api=getattr(prepared, "api", None),
            estimator_family=getattr(self._model_config, "estimator_family", None),
        )
        limit, _margin, effective = compute_effective_limits(
            getattr(self._model_config, "max_input_tokens", None),
            getattr(self._model_config, "safety_margin_tokens", None),
        )
        detail = f"estimate={result.estimated or 'n/a'} source={result.source}"
        if result.error:
            detail += f" error={result.error}"
        if limit:
            detail += f" limit={limit}"
        if effective:
            detail += f" effective_limit={effective}"
        logger.info(f"[bold teal]Token preflight:[/bold teal] {detail}")

    async def _run_phase_request(
        self,
        context: dict[str, Any],
        *,
        phase_name: str,
        result_key: str,
        empty_value: str,
        include_phase: bool = False,
    ) -> dict[str, Any]:
        request_context = dict(context)
        request_context["_structured_output_phase"] = phase_name
        result = await self.analyze(request_context)

        value, structured_payload = resolve_phase_result_value(
            phase=phase_name,
            result_key=result_key,
            findings=result.get("findings"),
            empty_value=empty_value,
        )

        response: dict[str, Any] = {
            result_key: value,
            "reasoning": result.get("reasoning"),
        }

        if include_phase:
            response["phase"] = "Consolidation"

        if result.get("tool_calls"):
            response["tool_calls"] = result["tool_calls"]
        if structured_payload is not None:
            response["structured_output"] = structured_payload
            if phase_name == "phase2":
                phase2_agents = extract_phase2_agents(structured_payload)
                if phase2_agents is not None:
                    response["agents"] = phase2_agents
        if result.get("error"):
            response["error"] = result["error"]
        return response

    def _stream_dispatch(self, prepared: PreparedRequest) -> Iterator[StreamChunk]:
        client = self._client_override or get_client(self.base_url)
        payload = dict(prepared.payload)
        payload["stream"] = True

        iterator = client.chat.completions.create(**payload)
        for chunk in iterator:
            choices = getattr(chunk, "choices", []) or []
            if not choices:
                continue
            choice = choices[0]
            delta = getattr(choice, "delta", None)
            if delta:
                text = getattr(delta, "content", None)
                if text:
                    yield StreamChunk(StreamEventType.TEXT_DELTA, str(text), None, None, None, None, chunk)

                reasoning = getattr(delta, "reasoning_content", None)
                if reasoning:
                    yield StreamChunk(StreamEventType.REASONING_DELTA, None, str(reasoning), None, None, None, chunk)

                tool_calls = getattr(delta, "tool_calls", None)
                if tool_calls:
                    for tool_delta in tool_calls:
                        tool_payload = self._coerce_tool_delta(tool_delta)
                        if tool_payload:
                            yield StreamChunk(
                                StreamEventType.TOOL_CALL_DELTA,
                                None,
                                None,
                                tool_payload,
                                None,
                                None,
                                chunk,
                            )

            finish_reason = getattr(choice, "finish_reason", None)
            if finish_reason:
                usage = getattr(chunk, "usage", None)
                yield StreamChunk(
                    StreamEventType.MESSAGE_END,
                    None,
                    None,
                    None,
                    str(finish_reason),
                    self._to_dict(usage),
                    chunk,
                )

    @staticmethod
    def _coerce_tool_delta(tool_delta: Any) -> dict[str, Any] | None:
        if tool_delta is None:
            return None
        payload = {
            "id": getattr(tool_delta, "id", None),
            "type": getattr(tool_delta, "type", None),
        }
        function_delta = getattr(tool_delta, "function", None)
        if function_delta:
            payload["function"] = {
                "name": getattr(function_delta, "name", None),
                "arguments": getattr(function_delta, "arguments", None),
            }
        return {key: value for key, value in payload.items() if value is not None} or None

    @staticmethod
    def _to_dict(value: Any) -> dict[str, Any] | None:
        if value is None:
            return None
        if isinstance(value, dict):
            return value
        if hasattr(value, "model_dump"):
            try:
                dumped = value.model_dump()  # type: ignore[call-arg]
                if isinstance(dumped, dict):
                    return dumped
            except TypeError:
                pass
        if hasattr(value, "to_dict"):
            result = value.to_dict()
            if isinstance(result, dict):
                return result
        if hasattr(value, "__dict__"):
            return {
                key: val
                for key, val in value.__dict__.items()
                if not key.startswith("_")
            }
        return None
