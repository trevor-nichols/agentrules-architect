"""
core/types/models.py

This module defines the model configuration types and predefined model configurations
used throughout the CursorRules Architect system.
"""

from typing import Literal, NamedTuple

from agentrules.core.agents.base import ModelProvider, ReasoningMode
from agentrules.core.types.tool_config import ToolConfig

# ====================================================
# Model Configuration Types
# This section defines types for model configuration.
# ====================================================

AnthropicEffort = Literal["low", "medium", "high", "xhigh", "max"]
CLAUDE_CODE_RUNTIME_DEFAULT_MODEL = "__claude_code_runtime_default__"
CLAUDE_CODE_RUNTIME_MANAGED_ALIASES = frozenset({"best", "sonnet", "opus", "fable", "haiku"})


def is_claude_code_runtime_managed_model(model_name: str) -> bool:
    """Return whether Claude Code, rather than AgentRules, owns model resolution."""

    normalized = model_name.strip().lower()
    return (
        normalized == CLAUDE_CODE_RUNTIME_DEFAULT_MODEL
        or normalized in CLAUDE_CODE_RUNTIME_MANAGED_ALIASES
    )


class ModelConfig(NamedTuple):
    """Configuration for a specific AI model."""
    provider: ModelProvider
    model_name: str
    reasoning: ReasoningMode = ReasoningMode.DISABLED
    temperature: float | None = None  # For temperature-based models like gpt-4.1
    tools_config: ToolConfig | None = None  # Tool configuration for this model
    text_verbosity: str | None = None  # GPT-5 family text verbosity control
    max_input_tokens: int | None = None  # Provider-advertised or conservative context window (input side)
    safety_margin_tokens: int | None = None  # Margin to reserve within the context window
    estimator_family: str | None = None  # Which estimator to use (anthropic_api, gemini_api, tiktoken, heuristic)
    anthropic_effort: AnthropicEffort | None = None  # output_config.effort for Claude families that support it
    runtime_reasoning_effort: str | None = None  # Runtime-owned effort token for Codex catalog presets

# ====================================================
# Predefined Model Configurations
# These are shorthand configurations that can be referenced in the MODEL_CONFIG.
# ====================================================

CLAUDE_BASIC = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-sonnet-4-5",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None}
)

CLAUDE_WITH_REASONING = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-sonnet-4-5",
    reasoning=ReasoningMode.ENABLED,
    tools_config={"enabled": False, "tools": None}
)

CLAUDE_SONNET_46 = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-sonnet-4-6",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None},
)

CLAUDE_SONNET_46_WITH_REASONING = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-sonnet-4-6",
    reasoning=ReasoningMode.DYNAMIC,
    tools_config={"enabled": False, "tools": None},
)

CLAUDE_SONNET_5 = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-sonnet-5",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None},
)

CLAUDE_SONNET_5_WITH_REASONING = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-sonnet-5",
    reasoning=ReasoningMode.DYNAMIC,
    tools_config={"enabled": False, "tools": None},
)

CLAUDE_FABLE_5 = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-fable-5",
    reasoning=ReasoningMode.DYNAMIC,
    tools_config={"enabled": False, "tools": None},
)

CLAUDE_FABLE_51 = CLAUDE_FABLE_5._replace(model_name="claude-fable-5-1")
CLAUDE_FABLE_52 = CLAUDE_FABLE_5._replace(model_name="claude-fable-5-2")
CLAUDE_OPUS_55 = CLAUDE_FABLE_5._replace(model_name="claude-opus-5-5")
CLAUDE_SONNET_55 = CLAUDE_FABLE_5._replace(model_name="claude-sonnet-5-5")
CLAUDE_HAIKU_55 = CLAUDE_FABLE_5._replace(model_name="claude-haiku-5-5")

CLAUDE_HAIKU = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-haiku-4-5",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None}
)

CLAUDE_HAIKU_WITH_REASONING = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-haiku-4-5",
    reasoning=ReasoningMode.ENABLED,
    tools_config={"enabled": False, "tools": None}
)

CLAUDE_OPUS_5 = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-opus-5",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None}
)

CLAUDE_OPUS_5_WITH_REASONING = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-opus-5",
    reasoning=ReasoningMode.DYNAMIC,
    tools_config={"enabled": False, "tools": None}
)

# Generic Opus compatibility constants intentionally follow the current direct
# API family. Pinned Opus 4.x constants below remain available for rollbacks.
CLAUDE_OPUS = CLAUDE_OPUS_5
CLAUDE_OPUS_WITH_REASONING = CLAUDE_OPUS_5_WITH_REASONING

CLAUDE_OPUS_45 = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-opus-4-5-20251101",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None}
)

CLAUDE_OPUS_45_WITH_REASONING = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-opus-4-5-20251101",
    reasoning=ReasoningMode.ENABLED,
    tools_config={"enabled": False, "tools": None}
)

CLAUDE_OPUS_46 = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-opus-4-6",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None},
)

CLAUDE_OPUS_46_WITH_REASONING = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-opus-4-6",
    reasoning=ReasoningMode.DYNAMIC,
    tools_config={"enabled": False, "tools": None},
)

CLAUDE_OPUS_47 = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-opus-4-7",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None},
)

CLAUDE_OPUS_47_WITH_REASONING = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-opus-4-7",
    reasoning=ReasoningMode.DYNAMIC,
    tools_config={"enabled": False, "tools": None},
)

CLAUDE_OPUS_48 = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-opus-4-8",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None},
)

CLAUDE_OPUS_48_WITH_REASONING = ModelConfig(
    provider=ModelProvider.ANTHROPIC,
    model_name="claude-opus-4-8",
    reasoning=ReasoningMode.DYNAMIC,
    tools_config={"enabled": False, "tools": None},
)

# The `CLAUDE_WITH_TOOLS` example is replaced by the factory function below
# to create a more flexible, provider-agnostic "Researcher" configuration.

def create_researcher_config(base_config: ModelConfig) -> ModelConfig:
    """
    Creates a 'Researcher' agent configuration for a specific provider and model.

    This factory function standardizes the creation of a research-oriented agent,
    which comes pre-configured to use tools (like web search) while respecting
    the reasoning mode chosen in the base configuration.

    Args:
        base_config: The base model configuration selected by the user.

    Returns:
        A ModelConfig instance configured for research.
    """
    return base_config._replace(
        tools_config={"enabled": True, "tools": None},
    )


def create_codex_config(base_config: ModelConfig) -> ModelConfig:
    """
    Re-target an existing model configuration to the Codex app-server runtime.

    Codex reuses the same model identifiers and reasoning controls as the
    corresponding OpenAI variants, so the only behavior change at this layer is
    the provider identity.
    """
    return base_config._replace(provider=ModelProvider.CODEX)


def create_claude_code_config(base_config: ModelConfig) -> ModelConfig:
    """
    Re-target an existing Claude model configuration to the Claude Code runtime.

    Claude Code uses Claude model identifiers and thinking controls, but obtains
    auth and tool execution through the local Claude Code Agent SDK runtime.
    """
    # Claude Code runs through the local SDK runtime, so token preflight should
    # stay local as well rather than calling the direct Anthropic API.
    return base_config._replace(
        provider=ModelProvider.CLAUDE_CODE,
        estimator_family="tiktoken",
    )

# O1 configurations with different reasoning levels
O3_HIGH = ModelConfig(
    provider=ModelProvider.OPENAI,
    model_name="o3",
    reasoning=ReasoningMode.HIGH,
    tools_config={"enabled": False, "tools": None}
)

O3_MEDIUM = ModelConfig(
    provider=ModelProvider.OPENAI,
    model_name="o3",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None}
)

O3_LOW = ModelConfig(
    provider=ModelProvider.OPENAI,
    model_name="o3",
    reasoning=ReasoningMode.LOW,
    tools_config={"enabled": False, "tools": None}
)

# O4-mini configurations with different reasoning levels
O4_MINI_HIGH = ModelConfig(
    provider=ModelProvider.OPENAI,
    model_name="o4-mini",
    reasoning=ReasoningMode.HIGH,
    tools_config={"enabled": False, "tools": None}
)

O4_MINI_MEDIUM = ModelConfig(
    provider=ModelProvider.OPENAI,
    model_name="o4-mini",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None}
)

O4_MINI_LOW = ModelConfig(
    provider=ModelProvider.OPENAI,
    model_name="o4-mini",
    reasoning=ReasoningMode.LOW,
    tools_config={"enabled": False, "tools": None}
)

# gpt-4.1 configurations with different temperature values
GPT4_1_DEFAULT = ModelConfig(
    provider=ModelProvider.OPENAI,
    model_name="gpt-4.1",
    reasoning=ReasoningMode.TEMPERATURE,
    temperature=0.7,  # Default temperature
    tools_config={"enabled": False, "tools": None}
)

GPT4_1_CREATIVE = ModelConfig(
    provider=ModelProvider.OPENAI,
    model_name="gpt-4.1",
    reasoning=ReasoningMode.TEMPERATURE,
    temperature=0.9,  # Higher temperature for more creative outputs
    tools_config={"enabled": False, "tools": None}
)

GPT4_1_PRECISE = ModelConfig(
    provider=ModelProvider.OPENAI,
    model_name="gpt-4.1",
    reasoning=ReasoningMode.TEMPERATURE,
    temperature=0.2,  # Lower temperature for more precise/deterministic outputs
    tools_config={"enabled": False, "tools": None}
)

# DeepSeek Flash exposes thinking and non-thinking modes on one wire identifier.
DEEPSEEK_FLASH = ModelConfig(
    provider=ModelProvider.DEEPSEEK,
    model_name="deepseek-flash",
    reasoning=ReasoningMode.HIGH,
    tools_config={"enabled": False, "tools": None},
)

DEEPSEEK_FLASH_LOW = DEEPSEEK_FLASH._replace(reasoning=ReasoningMode.LOW)
DEEPSEEK_FLASH_MAX = DEEPSEEK_FLASH._replace(reasoning=ReasoningMode.MAX)

DEEPSEEK_FLASH_NON_REASONING = DEEPSEEK_FLASH._replace(reasoning=ReasoningMode.DISABLED)

# Public V4 constants remain importable while selecting the current Flash wire ID.
DEEPSEEK_V4_FLASH = DEEPSEEK_FLASH
DEEPSEEK_V4_FLASH_LOW = DEEPSEEK_FLASH_LOW
DEEPSEEK_V4_FLASH_MAX = DEEPSEEK_FLASH_MAX
DEEPSEEK_V4_FLASH_NON_REASONING = DEEPSEEK_FLASH_NON_REASONING

DEEPSEEK_V4_PRO = ModelConfig(
    provider=ModelProvider.DEEPSEEK,
    model_name="deepseek-v4-pro",
    reasoning=ReasoningMode.HIGH,
    tools_config={"enabled": False, "tools": None},
)

DEEPSEEK_V4_PRO_LOW = DEEPSEEK_V4_PRO._replace(reasoning=ReasoningMode.LOW)

DEEPSEEK_V4_PRO_MAX = ModelConfig(
    provider=ModelProvider.DEEPSEEK,
    model_name="deepseek-v4-pro",
    reasoning=ReasoningMode.MAX,
    tools_config={"enabled": False, "tools": None},
)

DEEPSEEK_V4_PRO_NON_REASONING = ModelConfig(
    provider=ModelProvider.DEEPSEEK,
    model_name="deepseek-v4-pro",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None},
)

# Compatibility constants preserve public imports while ensuring callers do not
# send the retired deepseek-chat/deepseek-reasoner wire identifiers.
DEEPSEEK_REASONER = DEEPSEEK_FLASH
DEEPSEEK_CHAT = DEEPSEEK_FLASH_NON_REASONING

# xAI Grok models
GROK_4_7 = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4.7",
    reasoning=ReasoningMode.HIGH,
    tools_config={"enabled": False, "tools": None},
)

GROK_4_7_LOW = GROK_4_7._replace(reasoning=ReasoningMode.LOW)
GROK_4_7_MEDIUM = GROK_4_7._replace(reasoning=ReasoningMode.MEDIUM)
GROK_4_7_XHIGH = GROK_4_7._replace(reasoning=ReasoningMode.XHIGH)

GROK_4_6 = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4.6",
    reasoning=ReasoningMode.HIGH,
    tools_config={"enabled": False, "tools": None},
)

GROK_4_6_LOW = GROK_4_6._replace(reasoning=ReasoningMode.LOW)
GROK_4_6_MEDIUM = GROK_4_6._replace(reasoning=ReasoningMode.MEDIUM)
GROK_4_6_XHIGH = GROK_4_6._replace(reasoning=ReasoningMode.XHIGH)

GROK_4_5 = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4.5",
    reasoning=ReasoningMode.HIGH,
    tools_config={"enabled": False, "tools": None},
)

GROK_4_5_MEDIUM = GROK_4_5._replace(reasoning=ReasoningMode.MEDIUM)
GROK_4_5_LOW = GROK_4_5._replace(reasoning=ReasoningMode.LOW)

GROK_4_20_REASONING = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4.20-0309-reasoning",
    reasoning=ReasoningMode.ENABLED,
    tools_config={"enabled": False, "tools": None},
)

GROK_4_20_NON_REASONING = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4.20-0309-non-reasoning",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None},
)

GROK_4_3 = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4.3",
    reasoning=ReasoningMode.LOW,
    tools_config={"enabled": False, "tools": None}
)

GROK_4_3_REASONING_MEDIUM = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4.3",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None}
)

GROK_4_3_NON_REASONING = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4.3",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None}
)

GROK_4_0709 = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4-0709",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None}
)

GROK_4_FAST_REASONING = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4-fast-reasoning",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None}
)

GROK_4_FAST_NON_REASONING = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4-fast-non-reasoning",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None}
)

GROK_4_1_FAST_REASONING = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4-1-fast-reasoning",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None}
)

GROK_4_1_FAST_NON_REASONING = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-4-1-fast-non-reasoning",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None}
)

GROK_CODE_FAST = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-code-fast-1",
    reasoning=ReasoningMode.ENABLED,
    tools_config={"enabled": False, "tools": None}
)

GROK_BUILD_0_1 = ModelConfig(
    provider=ModelProvider.XAI,
    model_name="grok-build-0.1",
    reasoning=ReasoningMode.ENABLED,
    tools_config={"enabled": False, "tools": None}
)

# Google Gemini Models
GEMINI_FLASH = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-2.5-flash",
    reasoning=ReasoningMode.DISABLED,
    tools_config={"enabled": False, "tools": None}
)

GEMINI_FLASH_DYNAMIC = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-2.5-flash",
    reasoning=ReasoningMode.DYNAMIC,
    tools_config={"enabled": False, "tools": None}
)

GEMINI_PRO = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-2.5-pro",
    reasoning=ReasoningMode.DYNAMIC,
    tools_config={"enabled": False, "tools": None}
)

GEMINI_3_8_FLASH = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-3.8-flash",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None},
)

GEMINI_4_ARGON = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-4-argon",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None},
)

GEMINI_4_CARBON = GEMINI_4_ARGON._replace(
    model_name="gemini-4-carbon",
    reasoning=ReasoningMode.MEDIUM,
)
GEMINI_4_HYDROGEN = GEMINI_4_ARGON._replace(
    model_name="gemini-4-hydrogen",
    reasoning=ReasoningMode.HIGH,
)
GEMINI_4_NEON = GEMINI_4_ARGON._replace(
    model_name="gemini-4-neon",
    reasoning=ReasoningMode.HIGH,
)

GEMINI_3_5_FLASH = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-3.5-flash",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None}
)

GEMINI_3_5_FLASH_LITE = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-3.5-flash-lite",
    reasoning=ReasoningMode.MINIMAL,
    tools_config={"enabled": False, "tools": None},
)

GEMINI_3_6_FLASH = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-3.6-flash",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None},
)

GEMINI_3_7_FLASH = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-3.7-flash",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None},
)

GEMINI_3_FLASH_PREVIEW = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-3-flash-preview",
    reasoning=ReasoningMode.MEDIUM,
    tools_config={"enabled": False, "tools": None}
)

GEMINI_3_PRO_PREVIEW = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-3-pro-preview",
    reasoning=ReasoningMode.DYNAMIC,
    tools_config={"enabled": False, "tools": None}
)

GEMINI_3_1_FLASH_LITE_PREVIEW = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-3.1-flash-lite-preview",
    reasoning=ReasoningMode.MINIMAL,
    tools_config={"enabled": False, "tools": None}
)

GEMINI_3_1_FLASH_LITE = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-3.1-flash-lite",
    reasoning=ReasoningMode.MINIMAL,
    tools_config={"enabled": False, "tools": None}
)

GEMINI_3_1_PRO_PREVIEW = ModelConfig(
    provider=ModelProvider.GEMINI,
    model_name="gemini-3.1-pro-preview",
    reasoning=ReasoningMode.DYNAMIC,
    tools_config={"enabled": False, "tools": None}
)

# OpenAI reasoning-model configurations (Responses API only)


def _gpt5_responses_model(
    model_name: str,
    *,
    reasoning: ReasoningMode,
    text_verbosity: str,
) -> ModelConfig:
    return ModelConfig(
        provider=ModelProvider.OPENAI,
        model_name=model_name,
        reasoning=reasoning,
        temperature=None,
        tools_config={"enabled": False, "tools": None},
        text_verbosity=text_verbosity,
    )


GPT6_3_ASTRA_DEFAULT = _gpt5_responses_model(
    "gpt-6.3-astra",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)
GPT6_2_ASTRA_DEFAULT = _gpt5_responses_model(
    "gpt-6.2-astra",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)
GPT6_2_SOL_DEFAULT = _gpt5_responses_model(
    "gpt-6.2-sol",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)
GPT6_1_TERRA_DEFAULT = _gpt5_responses_model(
    "gpt-6.1-terra",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)
GPT6_ASTRA_DEFAULT = _gpt5_responses_model(
    "gpt-6-astra",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)
GPT6_1_SOL_DEFAULT = _gpt5_responses_model(
    "gpt-6.1-sol",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)
GPT6_SOL_DEFAULT = _gpt5_responses_model(
    "gpt-6-sol",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)
GPT6_LUNA_DEFAULT = _gpt5_responses_model(
    "gpt-6-luna",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)


GPT5_DEFAULT = _gpt5_responses_model(
    "gpt-5",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_MINIMAL = _gpt5_responses_model(
    "gpt-5",
    reasoning=ReasoningMode.MINIMAL,
    text_verbosity="low",
)

GPT5_HIGH = _gpt5_responses_model(
    "gpt-5",
    reasoning=ReasoningMode.HIGH,
    text_verbosity="high",
)

GPT5_MINI_LOW = _gpt5_responses_model(
    "gpt-5-mini",
    reasoning=ReasoningMode.LOW,
    text_verbosity="low",
)

GPT5_MINI_MEDIUM = _gpt5_responses_model(
    "gpt-5-mini",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_MINI = _gpt5_responses_model(
    "gpt-5-mini",
    reasoning=ReasoningMode.HIGH,
    text_verbosity="medium",
)

# GPT-5.5 configurations
GPT5_5_NONE = _gpt5_responses_model(
    "gpt-5.5",
    reasoning=ReasoningMode.DISABLED,
    text_verbosity="low",
)

GPT5_5_LOW = _gpt5_responses_model(
    "gpt-5.5",
    reasoning=ReasoningMode.LOW,
    text_verbosity="low",
)

GPT5_5_DEFAULT = _gpt5_responses_model(
    "gpt-5.5",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_5_HIGH = _gpt5_responses_model(
    "gpt-5.5",
    reasoning=ReasoningMode.HIGH,
    text_verbosity="high",
)

GPT5_5_XHIGH = _gpt5_responses_model(
    "gpt-5.5",
    reasoning=ReasoningMode.XHIGH,
    text_verbosity="high",
)

# GPT-5.6 configurations. Direct-provider presets use explicit tier IDs rather
# than the moving gpt-5.6 alias so behavior and billing remain auditable.
GPT5_6_SOL_NONE = _gpt5_responses_model(
    "gpt-5.6-sol",
    reasoning=ReasoningMode.DISABLED,
    text_verbosity="low",
)

GPT5_6_SOL_LOW = _gpt5_responses_model(
    "gpt-5.6-sol",
    reasoning=ReasoningMode.LOW,
    text_verbosity="low",
)

GPT5_6_SOL_DEFAULT = _gpt5_responses_model(
    "gpt-5.6-sol",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_6_SOL_HIGH = _gpt5_responses_model(
    "gpt-5.6-sol",
    reasoning=ReasoningMode.HIGH,
    text_verbosity="high",
)

GPT5_6_SOL_XHIGH = _gpt5_responses_model(
    "gpt-5.6-sol",
    reasoning=ReasoningMode.XHIGH,
    text_verbosity="high",
)

GPT5_6_SOL_MAX = _gpt5_responses_model(
    "gpt-5.6-sol",
    reasoning=ReasoningMode.MAX,
    text_verbosity="high",
)

GPT5_6_TERRA_LOW = _gpt5_responses_model(
    "gpt-5.6-terra",
    reasoning=ReasoningMode.LOW,
    text_verbosity="low",
)

GPT5_6_TERRA_DEFAULT = _gpt5_responses_model(
    "gpt-5.6-terra",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_6_TERRA_HIGH = _gpt5_responses_model(
    "gpt-5.6-terra",
    reasoning=ReasoningMode.HIGH,
    text_verbosity="high",
)

GPT5_6_LUNA_LOW = _gpt5_responses_model(
    "gpt-5.6-luna",
    reasoning=ReasoningMode.LOW,
    text_verbosity="low",
)

GPT5_6_LUNA_DEFAULT = _gpt5_responses_model(
    "gpt-5.6-luna",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

# GPT-5.1 configurations
GPT5_1_DEFAULT = _gpt5_responses_model(
    "gpt-5.1",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_1_MINIMAL = _gpt5_responses_model(
    "gpt-5.1",
    reasoning=ReasoningMode.DISABLED,
    text_verbosity="low",
)

GPT5_1_HIGH = _gpt5_responses_model(
    "gpt-5.1",
    reasoning=ReasoningMode.HIGH,
    text_verbosity="high",
)

GPT5_1_CODEX = _gpt5_responses_model(
    "gpt-5.1-codex",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

# GPT-5.2 configurations (Responses API)
GPT5_2_DEFAULT = _gpt5_responses_model(
    "gpt-5.2",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_2_MINIMAL = _gpt5_responses_model(
    "gpt-5.2",
    reasoning=ReasoningMode.DISABLED,
    text_verbosity="low",
)

GPT5_2_HIGH = _gpt5_responses_model(
    "gpt-5.2",
    reasoning=ReasoningMode.HIGH,
    text_verbosity="high",
)

GPT5_2_CODEX = _gpt5_responses_model(
    "gpt-5.2-codex",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_3_CODEX = _gpt5_responses_model(
    "gpt-5.3-codex",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_4_2026_03_05 = _gpt5_responses_model(
    "gpt-5.4-2026-03-05",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_4_MINI_NONE = _gpt5_responses_model(
    "gpt-5.4-mini",
    reasoning=ReasoningMode.DISABLED,
    text_verbosity="low",
)

GPT5_4_MINI_LOW = _gpt5_responses_model(
    "gpt-5.4-mini",
    reasoning=ReasoningMode.LOW,
    text_verbosity="low",
)

GPT5_4_MINI_MEDIUM = _gpt5_responses_model(
    "gpt-5.4-mini",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_4_MINI_HIGH = _gpt5_responses_model(
    "gpt-5.4-mini",
    reasoning=ReasoningMode.HIGH,
    text_verbosity="high",
)

GPT5_4_MINI_XHIGH = _gpt5_responses_model(
    "gpt-5.4-mini",
    reasoning=ReasoningMode.XHIGH,
    text_verbosity="high",
)

GPT5_4_NANO_NONE = _gpt5_responses_model(
    "gpt-5.4-nano",
    reasoning=ReasoningMode.DISABLED,
    text_verbosity="low",
)

GPT5_4_NANO_LOW = _gpt5_responses_model(
    "gpt-5.4-nano",
    reasoning=ReasoningMode.LOW,
    text_verbosity="low",
)

GPT5_4_NANO_MEDIUM = _gpt5_responses_model(
    "gpt-5.4-nano",
    reasoning=ReasoningMode.MEDIUM,
    text_verbosity="medium",
)

GPT5_4_NANO_HIGH = _gpt5_responses_model(
    "gpt-5.4-nano",
    reasoning=ReasoningMode.HIGH,
    text_verbosity="high",
)

GPT5_4_NANO_XHIGH = _gpt5_responses_model(
    "gpt-5.4-nano",
    reasoning=ReasoningMode.XHIGH,
    text_verbosity="high",
)

# -----------------------------------------------------------------------------
# Backward-compatibility aliases for older test suites and integrations
# These names map to the current model presets to avoid breaking older imports.
# -----------------------------------------------------------------------------
# Older naming used "O1" to refer to OpenAI's reasoning model; map to O3 presets.
O1_HIGH = O3_HIGH  # Deprecated alias
# Some suites used "O3_MINI_HIGH" which corresponds to today's O4-mini high effort
O3_MINI_HIGH = O4_MINI_HIGH  # Deprecated alias
