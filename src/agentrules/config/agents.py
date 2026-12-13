"""
config/agents.py
This module provides configurations for AI models used in different phases of analysis.
It allows users to easily configure which models to use for each phase by updating
the `MODEL_CONFIG` dictionary.

Users can specify a different model for each phase and whether to use reasoning.
"""

from datetime import date
from typing import TypedDict

from agentrules.core.agents.anthropic.capabilities import resolve_capability_profile as resolve_anthropic_profile
from agentrules.core.agents.base import ModelProvider, ReasoningMode
from agentrules.core.agents.gemini.capabilities import resolve_capability_profile
from agentrules.core.agents.openai.capabilities import get_openai_model_capabilities
from agentrules.core.agents.xai.config import resolve_model_defaults as resolve_xai_model_defaults
from agentrules.core.types.models import (
    CLAUDE_BASIC,
    CLAUDE_CODE_RUNTIME_DEFAULT_MODEL,
    CLAUDE_FABLE_5,
    CLAUDE_FABLE_51,
    CLAUDE_FABLE_52,
    CLAUDE_HAIKU,
    CLAUDE_HAIKU_55,
    CLAUDE_HAIKU_WITH_REASONING,
    CLAUDE_OPUS,
    CLAUDE_OPUS_5,
    CLAUDE_OPUS_5_WITH_REASONING,
    CLAUDE_OPUS_45,
    CLAUDE_OPUS_45_WITH_REASONING,
    CLAUDE_OPUS_46,
    CLAUDE_OPUS_46_WITH_REASONING,
    CLAUDE_OPUS_47,
    CLAUDE_OPUS_47_WITH_REASONING,
    CLAUDE_OPUS_48,
    CLAUDE_OPUS_48_WITH_REASONING,
    CLAUDE_OPUS_55,
    CLAUDE_OPUS_WITH_REASONING,
    CLAUDE_SONNET_5,
    CLAUDE_SONNET_5_WITH_REASONING,
    CLAUDE_SONNET_46,
    CLAUDE_SONNET_46_WITH_REASONING,
    CLAUDE_SONNET_55,
    CLAUDE_WITH_REASONING,
    DEEPSEEK_CHAT,
    DEEPSEEK_FLASH,
    DEEPSEEK_FLASH_LOW,
    DEEPSEEK_FLASH_MAX,
    DEEPSEEK_FLASH_NON_REASONING,
    DEEPSEEK_REASONER,
    DEEPSEEK_V4_FLASH,
    DEEPSEEK_V4_FLASH_LOW,
    DEEPSEEK_V4_FLASH_MAX,
    DEEPSEEK_V4_FLASH_NON_REASONING,
    DEEPSEEK_V4_PRO,
    DEEPSEEK_V4_PRO_LOW,
    DEEPSEEK_V4_PRO_MAX,
    DEEPSEEK_V4_PRO_NON_REASONING,
    GEMINI_3_1_FLASH_LITE,
    GEMINI_3_1_FLASH_LITE_PREVIEW,
    GEMINI_3_1_PRO_PREVIEW,
    GEMINI_3_5_FLASH,
    GEMINI_3_5_FLASH_LITE,
    GEMINI_3_6_FLASH,
    GEMINI_3_7_FLASH,
    GEMINI_3_8_FLASH,
    GEMINI_3_FLASH_PREVIEW,
    GEMINI_3_PRO_PREVIEW,
    GEMINI_4_ARGON,
    GEMINI_4_CARBON,
    GEMINI_4_HYDROGEN,
    GEMINI_4_NEON,
    GEMINI_FLASH,
    GEMINI_FLASH_DYNAMIC,
    GEMINI_PRO,
    GPT4_1_CREATIVE,
    GPT4_1_DEFAULT,
    GPT4_1_PRECISE,
    GPT5_1_CODEX,
    GPT5_1_DEFAULT,
    GPT5_1_HIGH,
    GPT5_1_MINIMAL,
    GPT5_2_CODEX,
    GPT5_2_DEFAULT,
    GPT5_2_HIGH,
    GPT5_2_MINIMAL,
    GPT5_3_CODEX,
    GPT5_4_2026_03_05,
    GPT5_4_MINI_HIGH,
    GPT5_4_MINI_LOW,
    GPT5_4_MINI_MEDIUM,
    GPT5_4_MINI_NONE,
    GPT5_4_MINI_XHIGH,
    GPT5_4_NANO_HIGH,
    GPT5_4_NANO_LOW,
    GPT5_4_NANO_MEDIUM,
    GPT5_4_NANO_NONE,
    GPT5_4_NANO_XHIGH,
    GPT5_5_DEFAULT,
    GPT5_5_HIGH,
    GPT5_5_LOW,
    GPT5_5_NONE,
    GPT5_5_XHIGH,
    GPT5_6_LUNA_DEFAULT,
    GPT5_6_LUNA_LOW,
    GPT5_6_SOL_DEFAULT,
    GPT5_6_SOL_HIGH,
    GPT5_6_SOL_LOW,
    GPT5_6_SOL_MAX,
    GPT5_6_SOL_NONE,
    GPT5_6_SOL_XHIGH,
    GPT5_6_TERRA_DEFAULT,
    GPT5_6_TERRA_HIGH,
    GPT5_6_TERRA_LOW,
    GPT5_DEFAULT,
    GPT5_HIGH,
    GPT5_MINI,
    GPT5_MINI_LOW,
    GPT5_MINI_MEDIUM,
    GPT5_MINIMAL,
    GPT6_1_SOL_DEFAULT,
    GPT6_1_TERRA_DEFAULT,
    GPT6_2_ASTRA_DEFAULT,
    GPT6_2_SOL_DEFAULT,
    GPT6_3_ASTRA_DEFAULT,
    GPT6_ASTRA_DEFAULT,
    GPT6_LUNA_DEFAULT,
    GPT6_SOL_DEFAULT,
    GROK_4_0709,
    GROK_4_1_FAST_NON_REASONING,
    GROK_4_1_FAST_REASONING,
    GROK_4_3,
    GROK_4_3_NON_REASONING,
    GROK_4_3_REASONING_MEDIUM,
    GROK_4_5,
    GROK_4_5_LOW,
    GROK_4_5_MEDIUM,
    GROK_4_6,
    GROK_4_6_LOW,
    GROK_4_6_MEDIUM,
    GROK_4_6_XHIGH,
    GROK_4_7,
    GROK_4_7_LOW,
    GROK_4_7_MEDIUM,
    GROK_4_7_XHIGH,
    GROK_4_20_NON_REASONING,
    GROK_4_20_REASONING,
    GROK_4_FAST_NON_REASONING,
    GROK_4_FAST_REASONING,
    GROK_BUILD_0_1,
    GROK_CODE_FAST,
    O3_HIGH,
    O3_LOW,
    O3_MEDIUM,
    O4_MINI_HIGH,
    O4_MINI_LOW,
    O4_MINI_MEDIUM,
    ModelConfig,
    create_claude_code_config,
    create_codex_config,
)

# ====================================================
# Phase Model Configuration
# Define which model to use for each phase.
# ====================================================

class PresetDefinition(TypedDict):
    """Shape of a model preset entry."""
    config: ModelConfig
    label: str
    description: str
    provider: ModelProvider


_XAI_1M_CONTEXT_MODELS: frozenset[str] = frozenset(
    {
        "grok-4.20-0309-reasoning",
        "grok-4.20-0309-non-reasoning",
        "grok-4.3",
        "grok-4.3-latest",
        "grok-latest",
        "grok-3",
        "grok-3-latest",
        "grok-3-beta",
        "grok-3-fast",
        "grok-3-fast-latest",
        "grok-3-fast-beta",
        "grok-3-mini",
        "grok-3-mini-latest",
        "grok-3-mini-beta",
        "grok-3-mini-fast",
        "grok-3-mini-fast-latest",
        "grok-3-mini-fast-beta",
        "grok-3-mini-high",
        "grok-3-mini-high-beta",
        "grok-3-mini-fast-high",
        "grok-3-mini-fast-high-beta",
        "grok-4-0709",
        "grok-4",
        "grok-4-latest",
        "grok-4-fast-reasoning",
        "grok-4-fast",
        "grok-4-fast-reasoning-latest",
        "grok-4-fast-non-reasoning",
        "grok-4-fast-non-reasoning-latest",
        "grok-4-1-fast-reasoning",
        "grok-4-1-fast",
        "grok-4-1-fast-reasoning-latest",
        "grok-4-1-fast-non-reasoning",
        "grok-4-1-fast-non-reasoning-latest",
    }
)


def _apply_model_limits(config: ModelConfig) -> ModelConfig:
    """
    Attach provider input limits and estimator hints to a ModelConfig.

    These limits drive token packing and request preflight, so total-context values
    must reserve any provider-required output capacity before they are recorded here.
    """
    name = config.model_name.lower()
    provider = config.provider

    limit: int | None = getattr(config, "max_input_tokens", None)
    estimator_family: str | None = getattr(config, "estimator_family", None)

    if provider == ModelProvider.ANTHROPIC:
        profile = resolve_anthropic_profile(name)
        if profile.max_input_tokens is not None:
            limit = profile.max_input_tokens if limit is None else min(limit, profile.max_input_tokens)
        if limit is None:
            if (
                name.startswith("claude-fable-5")
                or name.startswith("claude-sonnet-5")
                or name.startswith("claude-opus-5")
                or name.startswith("claude-opus-4-6")
                or name.startswith("claude-opus-4-7")
                or name.startswith("claude-opus-4-8")
                or name.startswith("claude-sonnet-4-6")
            ):
                limit = 1_000_000
            else:
                limit = 200_000
        estimator_family = estimator_family or "anthropic_api"
    elif provider == ModelProvider.GEMINI:
        estimator_family = estimator_family or "gemini_api"
        profile = resolve_capability_profile(name)
        if profile.max_input_tokens is not None:
            limit = profile.max_input_tokens if limit is None else min(limit, profile.max_input_tokens)
        elif limit is None:
            if "3-pro" in name:
                limit = 1_000_000
            else:
                limit = 1_048_576
    elif provider == ModelProvider.OPENAI:
        estimator_family = estimator_family or "tiktoken"
        capabilities = get_openai_model_capabilities(name)
        if capabilities is not None:
            limit = capabilities.max_input_tokens if limit is None else min(
                limit, capabilities.max_input_tokens
            )
    elif provider == ModelProvider.CODEX:
        estimator_family = estimator_family or "tiktoken"
    elif provider == ModelProvider.DEEPSEEK:
        if limit is None:
            limit = 1_000_000 if name == "deepseek-flash" or name.startswith("deepseek-v4-") else 64_000
        estimator_family = estimator_family or "tiktoken"
    elif provider == ModelProvider.XAI:
        context_window = resolve_xai_model_defaults(name).context_window_tokens
        if context_window is not None:
            limit = context_window if limit is None else min(limit, context_window)
        if limit is None:
            limit = 1_000_000 if name in _XAI_1M_CONTEXT_MODELS else 256_000
        estimator_family = estimator_family or "tiktoken"

    return config._replace(
        max_input_tokens=limit,
        estimator_family=estimator_family,
        safety_margin_tokens=getattr(config, "safety_margin_tokens", None),
    )


def _preset(
    *,
    config: ModelConfig,
    label: str,
    description: str,
    provider: ModelProvider,
) -> PresetDefinition:
    """Typed helper to construct preset definitions."""
    return PresetDefinition(
        config=_apply_model_limits(config),
        label=label,
        description=description,
        provider=provider,
    )


GEMINI_4_ARGON_REDIRECT_DATE = date(2026, 12, 15)


def _gemini_4_presets(
    base_config: ModelConfig, *, paid_only: bool = False, lifecycle_label: str = ""
) -> dict[str, PresetDefinition]:
    profile = resolve_capability_profile(base_config.model_name)
    access_label = " [Paid Tier]" if paid_only else ""
    access_note = " Requires a paid Gemini API tier." if paid_only else ""
    presets: dict[str, PresetDefinition] = {}
    for effort in profile.supported_thinking_levels:
        reasoning = ReasoningMode(effort)
        # Keep the unsuffixed preset tied to its published effort if the API default changes.
        suffix = "" if reasoning == base_config.reasoning else f"-reasoning-{effort}"
        thinking_label = "Extra High" if reasoning == ReasoningMode.XHIGH else effort.title()
        description = (
            f"{profile.display_name} with {thinking_label.lower()} thinking and a shared token window.{access_note}"
        )
        presets[f"{base_config.model_name}{suffix}"] = _preset(
            config=base_config._replace(reasoning=reasoning),
            label=f"{profile.display_name}{access_label}{lifecycle_label} ({thinking_label} Thinking)",
            description=description,
            provider=ModelProvider.GEMINI,
        )
    return presets


def _gpt6_presets(
    *,
    key_prefix: str,
    family_label: str,
    base_config: ModelConfig,
) -> dict[str, PresetDefinition]:
    capabilities = get_openai_model_capabilities(base_config.model_name)
    if capabilities is None:
        raise ValueError(f"Missing OpenAI capabilities for {base_config.model_name}")

    presets: dict[str, PresetDefinition] = {}
    for effort in ("none", "low", "medium", "high", "xhigh", "max"):
        if effort not in capabilities.accepted_efforts:
            continue
        reasoning = ReasoningMode.DISABLED if effort == "none" else ReasoningMode(effort)
        suffix = "default" if effort == "medium" else effort
        verbosity = "low" if effort in {"none", "low"} else "high" if effort in {"xhigh", "max"} else "medium"
        presets[f"{key_prefix}-{suffix}"] = _preset(
            config=base_config._replace(reasoning=reasoning, text_verbosity=verbosity),
            label=f"{family_label} ({effort} reasoning)",
            description=f"{family_label} via Responses API with {effort} reasoning and 1.05M total context.",
            provider=ModelProvider.OPENAI,
        )
    return presets


def _claude_latest_presets(
    *,
    key: str,
    label: str,
    config: ModelConfig,
    default_effort: str,
    retention_notice: str = "",
    no_upfront_thinking: bool = False,
    disabled_efforts: tuple[str, ...] = (),
) -> dict[str, PresetDefinition]:
    presets: dict[str, PresetDefinition] = {}
    for effort in ("low", "medium", "high", "xhigh", "max"):
        suffix = "" if effort == default_effort else f"-reasoning-{effort}"
        presets[f"{key}{suffix}"] = _preset(
            config=config._replace(anthropic_effort=effort),
            label=f"{label}{retention_notice} (Adaptive, {effort} effort)",
            description=f"{label} with adaptive thinking, {effort} effort, and 1M context.{retention_notice}",
            provider=ModelProvider.ANTHROPIC,
        )
    if no_upfront_thinking:
        presets[f"{key}-between-tools"] = _preset(
            config=config._replace(reasoning=ReasoningMode.DISABLED, anthropic_effort="high"),
            label=f"{label} (No Upfront Thinking)",
            description="Uses between_tools at high effort; progress notes may still appear between tools.",
            provider=ModelProvider.ANTHROPIC,
        )
    for effort in disabled_efforts:
        presets[f"{key}-thinking-disabled-{effort}"] = _preset(
            config=config._replace(reasoning=ReasoningMode.DISABLED, anthropic_effort=effort),
            label=f"{label} (Thinking Disabled, {effort} effort)",
            description=f"{label} with thinking disabled at {effort} effort.",
            provider=ModelProvider.ANTHROPIC,
        )
    return presets


def _derive_codex_runtime_preset(
    base_preset: PresetDefinition,
    *,
    label: str | None = None,
    description: str | None = None,
) -> PresetDefinition:
    base_label = base_preset["label"]
    base_description = base_preset["description"]
    return _preset(
        config=create_codex_config(base_preset["config"]),
        label=label or f"Codex {base_label}",
        description=description or f"{base_description} Routed through the Codex app-server runtime.",
        provider=ModelProvider.CODEX,
    )


def _derive_claude_code_runtime_preset(
    base_preset: PresetDefinition,
    *,
    label: str | None = None,
    description: str | None = None,
) -> PresetDefinition:
    base_label = base_preset["label"]
    base_description = base_preset["description"]
    return _preset(
        config=create_claude_code_config(base_preset["config"]),
        label=label or f"Claude Code {base_label}",
        description=description or f"{base_description} Routed through the Claude Code Agent SDK runtime.",
        provider=ModelProvider.CLAUDE_CODE,
    )


def _claude_code_runtime_managed_preset(
    *,
    model_name: str,
    label: str,
    description: str,
    reasoning: ReasoningMode = ReasoningMode.DISABLED,
) -> PresetDefinition:
    config = create_claude_code_config(CLAUDE_SONNET_5)._replace(
        model_name=model_name,
        reasoning=reasoning,
        anthropic_effort=None,
    )
    return _preset(
        config=config,
        label=label,
        description=description,
        provider=ModelProvider.CLAUDE_CODE,
    )


BASE_MODEL_PRESETS: dict[str, PresetDefinition] = {
    **_gpt6_presets(
        key_prefix="gpt63-astra",
        family_label="GPT-6.3 Astra",
        base_config=GPT6_3_ASTRA_DEFAULT,
    ),
    **_gpt6_presets(
        key_prefix="gpt62-astra",
        family_label="GPT-6.2 Astra",
        base_config=GPT6_2_ASTRA_DEFAULT,
    ),
    **_gpt6_presets(
        key_prefix="gpt62-sol",
        family_label="GPT-6.2 Sol",
        base_config=GPT6_2_SOL_DEFAULT,
    ),
    **_gpt6_presets(
        key_prefix="gpt61-terra",
        family_label="GPT-6.1 Terra",
        base_config=GPT6_1_TERRA_DEFAULT,
    ),
    **_gpt6_presets(
        key_prefix="gpt6-astra",
        family_label="GPT-6 Astra",
        base_config=GPT6_ASTRA_DEFAULT,
    ),
    **_gpt6_presets(
        key_prefix="gpt61-sol",
        family_label="GPT-6.1 Sol",
        base_config=GPT6_1_SOL_DEFAULT,
    ),
    **_gpt6_presets(
        key_prefix="gpt6-sol",
        family_label="GPT-6 Sol",
        base_config=GPT6_SOL_DEFAULT,
    ),
    **_gpt6_presets(
        key_prefix="gpt6-luna",
        family_label="GPT-6 Luna",
        base_config=GPT6_LUNA_DEFAULT,
    ),
    "gemini-3.8-flash": _preset(
        config=GEMINI_3_8_FLASH,
        label="Gemini 3.8 Flash (Medium Thinking)",
        description="Gemini 3.8 Flash with medium thinking and a 1,048,576-token input limit.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.8-flash-reasoning-low": _preset(
        config=GEMINI_3_8_FLASH._replace(reasoning=ReasoningMode.LOW),
        label="Gemini 3.8 Flash (Low Thinking)",
        description="Gemini 3.8 Flash with low thinking.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.8-flash-reasoning-high": _preset(
        config=GEMINI_3_8_FLASH._replace(reasoning=ReasoningMode.HIGH),
        label="Gemini 3.8 Flash (High Thinking)",
        description="Gemini 3.8 Flash with high thinking.",
        provider=ModelProvider.GEMINI,
    ),
    **_gemini_4_presets(
        GEMINI_4_ARGON, paid_only=True, lifecycle_label=f" [→ Carbon {GEMINI_4_ARGON_REDIRECT_DATE}]"
    ),
    **_gemini_4_presets(GEMINI_4_CARBON, paid_only=True),
    **_gemini_4_presets(GEMINI_4_HYDROGEN),
    **_gemini_4_presets(GEMINI_4_NEON, paid_only=True),
    "gemini-3.7-flash": _preset(
        config=GEMINI_3_7_FLASH,
        label="Gemini 3.7 Flash (API Alias → 3.8 Flash, Medium Thinking)",
        description="Google routes this saved API model ID to Gemini 3.8 Flash; medium thinking.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.7-flash-reasoning-low": _preset(
        config=GEMINI_3_7_FLASH._replace(reasoning=ReasoningMode.LOW),
        label="Gemini 3.7 Flash (API Alias → 3.8 Flash, Low Thinking)",
        description="Google routes this saved API model ID to Gemini 3.8 Flash; low thinking.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.7-flash-reasoning-high": _preset(
        config=GEMINI_3_7_FLASH._replace(reasoning=ReasoningMode.HIGH),
        label="Gemini 3.7 Flash (API Alias → 3.8 Flash, High Thinking)",
        description="Google routes this saved API model ID to Gemini 3.8 Flash; high thinking.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.6-flash": _preset(
        config=GEMINI_3_6_FLASH,
        label="Gemini 3.6 Flash (Medium Thinking)",
        description="Gemini 3.6 Flash at its default medium thinking level.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.6-flash-reasoning-minimal": _preset(
        config=GEMINI_3_6_FLASH._replace(reasoning=ReasoningMode.MINIMAL),
        label="Gemini 3.6 Flash (Minimal Thinking)",
        description="Gemini 3.6 Flash at minimal thinking for the fastest supported responses.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.6-flash-reasoning-low": _preset(
        config=GEMINI_3_6_FLASH._replace(reasoning=ReasoningMode.LOW),
        label="Gemini 3.6 Flash (Low Thinking)",
        description="Gemini 3.6 Flash at low thinking for efficient workloads.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.6-flash-reasoning-high": _preset(
        config=GEMINI_3_6_FLASH._replace(reasoning=ReasoningMode.HIGH),
        label="Gemini 3.6 Flash (High Thinking)",
        description="Gemini 3.6 Flash at high thinking for deeper analysis.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.5-flash-lite": _preset(
        config=GEMINI_3_5_FLASH_LITE,
        label="Gemini 3.5 Flash-Lite (Minimal Thinking, Recommended for Throughput)",
        description="High-throughput Gemini 3.5 Flash-Lite at its default minimal thinking level.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.5-flash-lite-reasoning-low": _preset(
        config=GEMINI_3_5_FLASH_LITE._replace(reasoning=ReasoningMode.LOW),
        label="Gemini 3.5 Flash-Lite (Low Thinking)",
        description="Gemini 3.5 Flash-Lite at low thinking for efficient reasoning.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.5-flash-lite-reasoning-medium": _preset(
        config=GEMINI_3_5_FLASH_LITE._replace(reasoning=ReasoningMode.MEDIUM),
        label="Gemini 3.5 Flash-Lite (Medium Thinking)",
        description="Gemini 3.5 Flash-Lite at medium thinking for balanced workloads.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.5-flash-lite-reasoning-high": _preset(
        config=GEMINI_3_5_FLASH_LITE._replace(reasoning=ReasoningMode.HIGH),
        label="Gemini 3.5 Flash-Lite (High Thinking)",
        description="Gemini 3.5 Flash-Lite at high thinking for complex high-volume work.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.5-flash": _preset(
        config=GEMINI_3_5_FLASH,
        label="Gemini 3.5 Flash (API Alias → 3.6 Flash)",
        description="Google routes this saved API model ID to Gemini 3.6 Flash.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3-flash-preview": _preset(
        config=GEMINI_3_FLASH_PREVIEW,
        label="Gemini 3 Flash (Preview, Deprecated)",
        description=(
            "Deprecated Gemini 3 Flash preview with no announced shutdown date. "
            "Prefer stable Gemini 3.5 Flash for new configurations."
        ),
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3-pro-preview": _preset(
        config=GEMINI_3_PRO_PREVIEW,
        label="Gemini 3 Pro (Retired → Gemini 3.1 Pro Preview)",
        description=(
            "Compatibility key for the retired Gemini 3 Pro preview. Runtime requests are redirected "
            "to Gemini 3.1 Pro Preview."
        ),
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.1-flash-lite": _preset(
        config=GEMINI_3_1_FLASH_LITE,
        label="Gemini 3.1 Flash-Lite",
        description="Stable low-latency Gemini 3.1 tier for high-volume, lightweight tasks.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.1-flash-lite-preview": _preset(
        config=GEMINI_3_1_FLASH_LITE_PREVIEW,
        label="Gemini 3.1 Flash-Lite Preview (Retired → Stable)",
        description=(
            "Compatibility key for the retired Gemini 3.1 Flash-Lite preview. Runtime requests are "
            "redirected to stable Gemini 3.1 Flash-Lite."
        ),
        provider=ModelProvider.GEMINI,
    ),
    "gemini-3.1-pro-preview": _preset(
        config=GEMINI_3_1_PRO_PREVIEW,
        label="Gemini 3.1 Pro (Preview)",
        description="Gemini 3.1 Pro preview with high reasoning depth via thinking_level.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-flash": _preset(
        config=GEMINI_FLASH,
        label="Gemini 2.5 Flash [redirects 2026-12-01] (Thinking Disabled)",
        description="Saved selections use Gemini 3.5 Flash-Lite with minimal thinking on December 1, 2026.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-flash-thinking": _preset(
        config=GEMINI_FLASH_DYNAMIC,
        label="Gemini 2.5 Flash [redirects 2026-12-01] (Dynamic Thinking)",
        description="Saved selections use Gemini 3.5 Flash-Lite with medium thinking on December 1, 2026.",
        provider=ModelProvider.GEMINI,
    ),
    "gemini-pro": _preset(
        config=GEMINI_PRO,
        label="Gemini 2.5 Pro [redirects 2026-12-01]",
        description="Saved selections use Gemini 3.8 Flash with medium thinking on December 1, 2026.",
        provider=ModelProvider.GEMINI,
    ),
    "claude-sonnet": _preset(
        config=CLAUDE_BASIC,
        label="Claude Sonnet 4.5 [retires 2026-11-30 → Sonnet 5.5] (No Upfront Thinking)",
        description=(
            "Saved selection stays on Sonnet 4.5 until retirement, then uses Sonnet 5.5 "
            "with no up-front thinking."
        ),
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-sonnet-reasoning": _preset(
        config=CLAUDE_WITH_REASONING,
        label="Claude Sonnet 4.5 [retires 2026-11-30 → Sonnet 5.5] (Extended Thinking → Adaptive)",
        description=(
            "Saved selection stays on Sonnet 4.5 extended thinking until retirement, "
            "then uses Sonnet 5.5 adaptive thinking."
        ),
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-sonnet-4.6": _preset(
        config=CLAUDE_SONNET_46,
        label="Claude Sonnet 4.6",
        description="Claude Sonnet 4.6 release with adaptive thinking support.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-sonnet-4.6-reasoning-high": _preset(
        config=CLAUDE_SONNET_46_WITH_REASONING._replace(anthropic_effort="high"),
        label="Claude Sonnet 4.6 (Adaptive Thinking, High Effort)",
        description="Claude Sonnet 4.6 adaptive thinking with high effort for deep analysis.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-sonnet-4.6-reasoning-medium": _preset(
        config=CLAUDE_SONNET_46_WITH_REASONING._replace(anthropic_effort="medium"),
        label="Claude Sonnet 4.6 (Adaptive Thinking, Medium Effort)",
        description="Claude Sonnet 4.6 adaptive thinking with medium effort for balanced runs.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-sonnet-4.6-reasoning-low": _preset(
        config=CLAUDE_SONNET_46_WITH_REASONING._replace(anthropic_effort="low"),
        label="Claude Sonnet 4.6 (Adaptive Thinking, Low Effort)",
        description="Claude Sonnet 4.6 adaptive thinking with low effort for faster iteration.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-sonnet-5": _preset(
        config=CLAUDE_SONNET_5,
        label="Claude Sonnet 5 (Thinking Disabled)",
        description="Claude Sonnet 5 with thinking explicitly disabled, structured output, and 1M context.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-sonnet-5-reasoning-low": _preset(
        config=CLAUDE_SONNET_5_WITH_REASONING._replace(anthropic_effort="low"),
        label="Claude Sonnet 5 (Adaptive Thinking, Low Effort)",
        description="Claude Sonnet 5 adaptive thinking at low effort for scoped, latency-sensitive work.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-sonnet-5-reasoning-medium": _preset(
        config=CLAUDE_SONNET_5_WITH_REASONING._replace(anthropic_effort="medium"),
        label="Claude Sonnet 5 (Adaptive Thinking, Medium Effort)",
        description="Claude Sonnet 5 adaptive thinking at medium effort for balanced cost and quality.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-sonnet-5-reasoning-high": _preset(
        config=CLAUDE_SONNET_5_WITH_REASONING._replace(anthropic_effort="high"),
        label="Claude Sonnet 5 (Adaptive Thinking, High Effort)",
        description="Claude Sonnet 5 adaptive thinking at its default high effort for complex work.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-sonnet-5-reasoning-xhigh": _preset(
        config=CLAUDE_SONNET_5_WITH_REASONING._replace(anthropic_effort="xhigh"),
        label="Claude Sonnet 5 (Adaptive Thinking, XHigh Effort)",
        description="Claude Sonnet 5 adaptive thinking at xhigh effort for difficult coding and agentic work.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-sonnet-5-reasoning-max": _preset(
        config=CLAUDE_SONNET_5_WITH_REASONING._replace(anthropic_effort="max"),
        label="Claude Sonnet 5 (Adaptive Thinking, Max Effort)",
        description="Claude Sonnet 5 adaptive thinking at maximum effort for quality-first workloads.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-fable-5-reasoning-low": _preset(
        config=CLAUDE_FABLE_5._replace(anthropic_effort="low"),
        label="Claude Fable 5 [30-day retention] (Always-Adaptive, Low Effort)",
        description="Claude Fable 5 always-on adaptive thinking at low effort with 1M context.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-fable-5-reasoning-medium": _preset(
        config=CLAUDE_FABLE_5._replace(anthropic_effort="medium"),
        label="Claude Fable 5 [30-day retention] (Always-Adaptive, Medium Effort)",
        description="Claude Fable 5 always-on adaptive thinking at medium effort with 1M context.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-fable-5-reasoning-high": _preset(
        config=CLAUDE_FABLE_5._replace(anthropic_effort="high"),
        label="Claude Fable 5 [30-day retention] (Always-Adaptive, High Effort)",
        description="Claude Fable 5 always-on adaptive thinking at high effort with 1M context.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-fable-5-reasoning-xhigh": _preset(
        config=CLAUDE_FABLE_5._replace(anthropic_effort="xhigh"),
        label="Claude Fable 5 [30-day retention] (Always-Adaptive, XHigh Effort)",
        description="Claude Fable 5 always-on adaptive thinking at xhigh effort for long-horizon agentic work.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-fable-5-reasoning-max": _preset(
        config=CLAUDE_FABLE_5._replace(anthropic_effort="max"),
        label="Claude Fable 5 [30-day retention] (Always-Adaptive, Max Effort)",
        description="Claude Fable 5 always-on adaptive thinking at maximum effort for the hardest workloads.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-haiku": _preset(
        config=CLAUDE_HAIKU,
        label="Claude Haiku 4.5",
        description="Latency-optimized Claude 4.5 tier for rapid iteration.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-haiku-reasoning": _preset(
        config=CLAUDE_HAIKU_WITH_REASONING,
        label="Claude Haiku 4.5 (Thinking)",
        description="Fast model with extended thinking enabled.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus": _preset(
        config=CLAUDE_OPUS,
        label="Claude Opus 5 (Generic Key)",
        description="Generic Opus compatibility key routed to the current Claude Opus 5 family.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-reasoning": _preset(
        config=CLAUDE_OPUS_WITH_REASONING,
        label="Claude Opus 5 (Generic Key, Adaptive Thinking)",
        description="Generic Opus reasoning key routed to Claude Opus 5 adaptive thinking at provider defaults.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-5": _preset(
        config=CLAUDE_OPUS_5,
        label="Claude Opus 5",
        description="Current Claude Opus family with 1M context and explicitly disabled thinking.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-5-reasoning-low": _preset(
        config=CLAUDE_OPUS_5_WITH_REASONING._replace(anthropic_effort="low"),
        label="Claude Opus 5 (Adaptive Thinking, Low Effort)",
        description="Claude Opus 5 adaptive thinking at low effort.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-5-reasoning-medium": _preset(
        config=CLAUDE_OPUS_5_WITH_REASONING._replace(anthropic_effort="medium"),
        label="Claude Opus 5 (Adaptive Thinking, Medium Effort)",
        description="Claude Opus 5 adaptive thinking at medium effort.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-5-reasoning-high": _preset(
        config=CLAUDE_OPUS_5_WITH_REASONING._replace(anthropic_effort="high"),
        label="Claude Opus 5 (Adaptive Thinking, High Effort)",
        description="Claude Opus 5 adaptive thinking at the default high effort.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-5-reasoning-xhigh": _preset(
        config=CLAUDE_OPUS_5_WITH_REASONING._replace(anthropic_effort="xhigh"),
        label="Claude Opus 5 (Adaptive Thinking, XHigh Effort)",
        description="Claude Opus 5 adaptive thinking at xhigh effort for agentic work.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-5-reasoning-max": _preset(
        config=CLAUDE_OPUS_5_WITH_REASONING._replace(anthropic_effort="max"),
        label="Claude Opus 5 (Adaptive Thinking, Max Effort)",
        description="Claude Opus 5 adaptive thinking at maximum effort.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.5": _preset(
        config=CLAUDE_OPUS_45,
        label="Claude Opus 4.5 [retires 2027-01-22] (Thinking Disabled)",
        description="Saved selections use Claude Opus 5.5 with low adaptive thinking on January 22, 2027.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.5-reasoning": _preset(
        config=CLAUDE_OPUS_45_WITH_REASONING,
        label="Claude Opus 4.5 [retires 2027-01-22] (Extended Thinking)",
        description="Saved selections use Claude Opus 5.5 with high adaptive thinking on January 22, 2027.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.6": _preset(
        config=CLAUDE_OPUS_46,
        label="Claude Opus 4.6",
        description="Claude Opus 4.6 release; supports adaptive thinking and higher output limits.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.6-reasoning": _preset(
        config=CLAUDE_OPUS_46_WITH_REASONING._replace(anthropic_effort="high"),
        label="Claude Opus 4.6 (Adaptive Thinking, High Effort)",
        description="Opus 4.6 adaptive thinking with high effort (default) for deep reasoning.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.6-reasoning-medium": _preset(
        config=CLAUDE_OPUS_46_WITH_REASONING._replace(anthropic_effort="medium"),
        label="Claude Opus 4.6 (Adaptive Thinking, Medium Effort)",
        description="Opus 4.6 adaptive thinking with medium effort for balanced speed/cost.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.6-reasoning-low": _preset(
        config=CLAUDE_OPUS_46_WITH_REASONING._replace(anthropic_effort="low"),
        label="Claude Opus 4.6 (Adaptive Thinking, Low Effort)",
        description="Opus 4.6 adaptive thinking with low effort for faster, cheaper runs.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.6-reasoning-max": _preset(
        config=CLAUDE_OPUS_46_WITH_REASONING._replace(anthropic_effort="max"),
        label="Claude Opus 4.6 (Adaptive Thinking, Max Effort)",
        description="Opus 4.6 adaptive thinking with max effort for the absolute highest capability.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.7": _preset(
        config=CLAUDE_OPUS_47,
        label="Claude Opus 4.7",
        description="Claude Opus 4.7 release with adaptive-only thinking and 1M context support.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.7-reasoning": _preset(
        config=CLAUDE_OPUS_47_WITH_REASONING._replace(anthropic_effort="high"),
        label="Claude Opus 4.7 (Adaptive Thinking, High Effort)",
        description="Opus 4.7 adaptive thinking with the default high effort level.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.7-reasoning-medium": _preset(
        config=CLAUDE_OPUS_47_WITH_REASONING._replace(anthropic_effort="medium"),
        label="Claude Opus 4.7 (Adaptive Thinking, Medium Effort)",
        description="Opus 4.7 adaptive thinking with medium effort for balanced cost and quality.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.7-reasoning-low": _preset(
        config=CLAUDE_OPUS_47_WITH_REASONING._replace(anthropic_effort="low"),
        label="Claude Opus 4.7 (Adaptive Thinking, Low Effort)",
        description="Opus 4.7 adaptive thinking with low effort for faster iteration.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.7-reasoning-xhigh": _preset(
        config=CLAUDE_OPUS_47_WITH_REASONING._replace(anthropic_effort="xhigh"),
        label="Claude Opus 4.7 (Adaptive Thinking, XHigh Effort)",
        description="Opus 4.7 adaptive thinking with xhigh effort for coding and agentic work.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.7-reasoning-max": _preset(
        config=CLAUDE_OPUS_47_WITH_REASONING._replace(anthropic_effort="max"),
        label="Claude Opus 4.7 (Adaptive Thinking, Max Effort)",
        description="Opus 4.7 adaptive thinking with max effort for the highest available capability.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.8": _preset(
        config=CLAUDE_OPUS_48,
        label="Claude Opus 4.8",
        description="Latest Claude Opus release with adaptive-only thinking, 1M context, and stronger agentic coding.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.8-reasoning": _preset(
        config=CLAUDE_OPUS_48_WITH_REASONING._replace(anthropic_effort="high"),
        label="Claude Opus 4.8 (Adaptive Thinking, High Effort)",
        description="Opus 4.8 adaptive thinking with the default high effort level.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.8-reasoning-medium": _preset(
        config=CLAUDE_OPUS_48_WITH_REASONING._replace(anthropic_effort="medium"),
        label="Claude Opus 4.8 (Adaptive Thinking, Medium Effort)",
        description="Opus 4.8 adaptive thinking with medium effort for balanced runs.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.8-reasoning-low": _preset(
        config=CLAUDE_OPUS_48_WITH_REASONING._replace(anthropic_effort="low"),
        label="Claude Opus 4.8 (Adaptive Thinking, Low Effort)",
        description="Opus 4.8 adaptive thinking with low effort for faster, cheaper runs.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.8-reasoning-xhigh": _preset(
        config=CLAUDE_OPUS_48_WITH_REASONING._replace(anthropic_effort="xhigh"),
        label="Claude Opus 4.8 (Adaptive Thinking, XHigh Effort)",
        description="Opus 4.8 adaptive thinking with xhigh effort for long-horizon coding and agentic tasks.",
        provider=ModelProvider.ANTHROPIC,
    ),
    "claude-opus-4.8-reasoning-max": _preset(
        config=CLAUDE_OPUS_48_WITH_REASONING._replace(anthropic_effort="max"),
        label="Claude Opus 4.8 (Adaptive Thinking, Max Effort)",
        description="Opus 4.8 adaptive thinking with max effort for the deepest available reasoning.",
        provider=ModelProvider.ANTHROPIC,
    ),
    **_claude_latest_presets(
        key="claude-opus-5.5",
        label="Claude Opus 5.5",
        config=CLAUDE_OPUS_55,
        default_effort="medium",
    ),
    **_claude_latest_presets(
        key="claude-sonnet-5.5",
        label="Claude Sonnet 5.5",
        config=CLAUDE_SONNET_55,
        default_effort="high",
        no_upfront_thinking=True,
    ),
    **_claude_latest_presets(
        key="claude-haiku-5.5",
        label="Claude Haiku 5.5",
        config=CLAUDE_HAIKU_55,
        default_effort="medium",
        disabled_efforts=("low", "medium", "high"),
    ),
    **_claude_latest_presets(
        key="claude-fable-5.1",
        label="Claude Fable 5.1",
        config=CLAUDE_FABLE_51,
        default_effort="high",
        retention_notice=" [30-day retention; ZDR unavailable without Anthropic approval]",
    ),
    **_claude_latest_presets(
        key="claude-fable-5.2",
        label="Claude Fable 5.2",
        config=CLAUDE_FABLE_52,
        default_effort="high",
        retention_notice=" [30-day retention, ZDR for eligible accounts]",
    ),
    "o3-low": _preset(
        config=O3_LOW,
        label="OpenAI o3 (low effort)",
        description="Low reasoning effort for lightweight tasks.",
        provider=ModelProvider.OPENAI,
    ),
    "o3-medium": _preset(
        config=O3_MEDIUM,
        label="OpenAI o3 (medium effort)",
        description="Balanced reasoning effort for most tasks.",
        provider=ModelProvider.OPENAI,
    ),
    "o3-high": _preset(
        config=O3_HIGH,
        label="OpenAI o3 (high effort)",
        description="Maximum reasoning effort for critical phases.",
        provider=ModelProvider.OPENAI,
    ),
    "o4-mini-low": _preset(
        config=O4_MINI_LOW,
        label="OpenAI o4-mini (Retired → GPT-5.6 Terra Low)",
        description="Saved selections use GPT-5.6 Terra at low reasoning effort.",
        provider=ModelProvider.OPENAI,
    ),
    "o4-mini-medium": _preset(
        config=O4_MINI_MEDIUM,
        label="OpenAI o4-mini (Retired → GPT-5.6 Terra Medium)",
        description="Saved selections use GPT-5.6 Terra at medium reasoning effort.",
        provider=ModelProvider.OPENAI,
    ),
    "o4-mini-high": _preset(
        config=O4_MINI_HIGH,
        label="OpenAI o4-mini (Retired → GPT-5.6 Terra High)",
        description="Saved selections use GPT-5.6 Terra at high reasoning effort.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt4.1-default": _preset(
        config=GPT4_1_DEFAULT,
        label="GPT-4.1 (temperature 0.7)",
        description="Default GPT-4.1 temperature.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt4.1-creative": _preset(
        config=GPT4_1_CREATIVE,
        label="GPT-4.1 (temperature 0.9)",
        description="Creativity focused output.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt4.1-precise": _preset(
        config=GPT4_1_PRECISE,
        label="GPT-4.1 (temperature 0.2)",
        description="Precise, deterministic responses.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt5-default": _preset(
        config=GPT5_DEFAULT,
        label="GPT-5 (medium reasoning)",
        description="GPT-5 via Responses API with medium reasoning and verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt5-mini": _preset(
        config=GPT5_MINI,
        label="GPT-5 Mini [retires 2026-12-11] (High Reasoning)",
        description="Saved selections use GPT-6.1 Terra at high reasoning effort on December 11, 2026.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt5-mini-low": _preset(
        config=GPT5_MINI_LOW,
        label="GPT-5 Mini [retires 2026-12-11] (Low Reasoning)",
        description="Saved selections use GPT-6.1 Terra at low reasoning effort on December 11, 2026.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt5-mini-medium": _preset(
        config=GPT5_MINI_MEDIUM,
        label="GPT-5 Mini [retires 2026-12-11] (Medium Reasoning)",
        description="Saved selections use GPT-6.1 Terra at medium reasoning effort on December 11, 2026.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt55-none": _preset(
        config=GPT5_5_NONE,
        label="GPT-5.5 (no reasoning)",
        description="GPT-5.5 via Responses API with reasoning disabled and low verbosity for fast runs.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt55-low": _preset(
        config=GPT5_5_LOW,
        label="GPT-5.5 (low reasoning)",
        description="GPT-5.5 via Responses API with low reasoning effort and low verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt55-default": _preset(
        config=GPT5_5_DEFAULT,
        label="GPT-5.5 (medium reasoning)",
        description="GPT-5.5 via Responses API with medium reasoning and verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt55-high": _preset(
        config=GPT5_5_HIGH,
        label="GPT-5.5 (high reasoning)",
        description="GPT-5.5 via Responses API with high reasoning depth and high verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt55-xhigh": _preset(
        config=GPT5_5_XHIGH,
        label="GPT-5.5 (xhigh reasoning)",
        description="GPT-5.5 via Responses API with maximum supported reasoning depth and high verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt56-sol-none": _preset(
        config=GPT5_6_SOL_NONE,
        label="GPT-5.6 Sol (no reasoning)",
        description="Flagship GPT-5.6 Sol with reasoning disabled, low verbosity, and 1.05M context.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt56-sol-low": _preset(
        config=GPT5_6_SOL_LOW,
        label="GPT-5.6 Sol (low reasoning)",
        description="Flagship GPT-5.6 Sol with low reasoning, low verbosity, and 1.05M context.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt56-sol-default": _preset(
        config=GPT5_6_SOL_DEFAULT,
        label="GPT-5.6 Sol (medium reasoning)",
        description="Default flagship GPT-5.6 Sol with balanced reasoning, verbosity, and 1.05M context.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt56-sol-high": _preset(
        config=GPT5_6_SOL_HIGH,
        label="GPT-5.6 Sol (high reasoning)",
        description="Flagship GPT-5.6 Sol with high reasoning depth, high verbosity, and 1.05M context.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt56-sol-xhigh": _preset(
        config=GPT5_6_SOL_XHIGH,
        label="GPT-5.6 Sol (xhigh reasoning)",
        description="Flagship GPT-5.6 Sol with xhigh reasoning, high verbosity, and 1.05M context.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt56-sol-max": _preset(
        config=GPT5_6_SOL_MAX,
        label="GPT-5.6 Sol (max reasoning)",
        description="Flagship GPT-5.6 Sol at maximum reasoning effort for the hardest quality-first workloads.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt56-terra-low": _preset(
        config=GPT5_6_TERRA_LOW,
        label="GPT-5.6 Terra (low reasoning)",
        description="Balanced-cost GPT-5.6 Terra with low reasoning, low verbosity, and 1.05M context.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt56-terra-default": _preset(
        config=GPT5_6_TERRA_DEFAULT,
        label="GPT-5.6 Terra (medium reasoning)",
        description="Balanced-cost GPT-5.6 Terra with medium reasoning, medium verbosity, and 1.05M context.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt56-terra-high": _preset(
        config=GPT5_6_TERRA_HIGH,
        label="GPT-5.6 Terra (high reasoning)",
        description="Balanced-cost GPT-5.6 Terra with high reasoning, high verbosity, and 1.05M context.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt56-luna-low": _preset(
        config=GPT5_6_LUNA_LOW,
        label="GPT-5.6 Luna (low reasoning)",
        description="High-volume GPT-5.6 Luna with low reasoning, low verbosity, and 1.05M context.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt56-luna-default": _preset(
        config=GPT5_6_LUNA_DEFAULT,
        label="GPT-5.6 Luna (medium reasoning)",
        description="High-volume GPT-5.6 Luna with balanced reasoning, verbosity, and 1.05M context.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt5-minimal": _preset(
        config=GPT5_MINIMAL,
        label="GPT-5 [retires 2026-12-11] (Minimal Reasoning)",
        description="Saved selections use GPT-6.1 Sol at low reasoning effort on December 11, 2026.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt5-high": _preset(
        config=GPT5_HIGH,
        label="GPT-5 (high reasoning)",
        description="GPT-5 via Responses API with high reasoning depth and verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt51-default": _preset(
        config=GPT5_1_DEFAULT,
        label="GPT-5.1 (medium reasoning)",
        description="GPT-5.1 via Responses API with medium reasoning and verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt51-minimal": _preset(
        config=GPT5_1_MINIMAL,
        label="GPT-5.1 (no reasoning)",
        description="Legacy GPT-5.1 low-verbosity preset with reasoning disabled for speed.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt51-high": _preset(
        config=GPT5_1_HIGH,
        label="GPT-5.1 (high reasoning)",
        description="GPT-5.1 via Responses API with high reasoning depth and verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt52-default": _preset(
        config=GPT5_2_DEFAULT,
        label="GPT-5.2 (medium reasoning)",
        description="GPT-5.2 via Responses API with medium reasoning and verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt52-minimal": _preset(
        config=GPT5_2_MINIMAL,
        label="GPT-5.2 (no reasoning)",
        description="Legacy GPT-5.2 low-verbosity preset with reasoning disabled for speed.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt52-high": _preset(
        config=GPT5_2_HIGH,
        label="GPT-5.2 (high reasoning)",
        description="GPT-5.2 via Responses API with high reasoning depth and verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt-5.1-codex": _preset(
        config=GPT5_1_CODEX,
        label="GPT-5.1 Codex (Retired; redirects to GPT-5.6 Sol)",
        description=(
            "Retired GPT-5.1 Codex compatibility key. Existing selections resolve to GPT-5.6 Sol "
            "with medium reasoning before dispatch."
        ),
        provider=ModelProvider.OPENAI,
    ),
    "gpt-5.2-codex": _preset(
        config=GPT5_2_CODEX,
        label="GPT-5.2 Codex (Retired; redirects to GPT-5.6 Sol)",
        description=(
            "Retired GPT-5.2 Codex compatibility key. Existing selections resolve to GPT-5.6 Sol "
            "with medium reasoning before dispatch."
        ),
        provider=ModelProvider.OPENAI,
    ),
    "gpt-5.3-codex": _preset(
        config=GPT5_3_CODEX,
        label="GPT-5.3 Codex",
        description="Coding-optimized GPT-5.3 variant via Responses API with medium reasoning.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt-5.4-2026-03-05": _preset(
        config=GPT5_4_2026_03_05,
        label="GPT-5.4 2026-03-05",
        description="Pinned GPT-5.4 March 5 2026 snapshot via Responses API with medium reasoning.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt54-mini-none": _preset(
        config=GPT5_4_MINI_NONE,
        label="GPT-5.4 Mini (no reasoning)",
        description="GPT-5.4 Mini with reasoning disabled and low verbosity for fast, cost-sensitive work.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt54-mini-low": _preset(
        config=GPT5_4_MINI_LOW,
        label="GPT-5.4 Mini (low reasoning)",
        description="GPT-5.4 Mini with low reasoning effort and low verbosity for lightweight analysis.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt54-mini-medium": _preset(
        config=GPT5_4_MINI_MEDIUM,
        label="GPT-5.4 Mini (medium reasoning)",
        description="GPT-5.4 Mini with balanced reasoning and verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt54-mini-high": _preset(
        config=GPT5_4_MINI_HIGH,
        label="GPT-5.4 Mini (high reasoning)",
        description="GPT-5.4 Mini with high reasoning depth and high verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt54-mini-xhigh": _preset(
        config=GPT5_4_MINI_XHIGH,
        label="GPT-5.4 Mini (xhigh reasoning)",
        description="GPT-5.4 Mini with maximum supported reasoning depth and high verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt54-nano-none": _preset(
        config=GPT5_4_NANO_NONE,
        label="GPT-5.4 Nano (no reasoning)",
        description="GPT-5.4 Nano with reasoning disabled and low verbosity for the fastest GPT-5.4 tier.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt54-nano-low": _preset(
        config=GPT5_4_NANO_LOW,
        label="GPT-5.4 Nano (low reasoning)",
        description="GPT-5.4 Nano with low reasoning effort and low verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt54-nano-medium": _preset(
        config=GPT5_4_NANO_MEDIUM,
        label="GPT-5.4 Nano (medium reasoning)",
        description="GPT-5.4 Nano with balanced reasoning and verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt54-nano-high": _preset(
        config=GPT5_4_NANO_HIGH,
        label="GPT-5.4 Nano (high reasoning)",
        description="GPT-5.4 Nano with high reasoning depth and high verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "gpt54-nano-xhigh": _preset(
        config=GPT5_4_NANO_XHIGH,
        label="GPT-5.4 Nano (xhigh reasoning)",
        description="GPT-5.4 Nano with maximum supported reasoning depth and high verbosity.",
        provider=ModelProvider.OPENAI,
    ),
    "deepseek-flash": _preset(
        config=DEEPSEEK_FLASH,
        label="DeepSeek V4.1 Flash (Thinking, High)",
        description=(
            "Current DeepSeek Flash wire model with high thinking, 1M context, "
            "and a 32K application output cap."
        ),
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-flash-low": _preset(
        config=DEEPSEEK_FLASH_LOW,
        label="DeepSeek V4.1 Flash (Thinking, Low)",
        description="Current DeepSeek Flash wire model with low thinking and a 32K application output cap.",
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-flash-max": _preset(
        config=DEEPSEEK_FLASH_MAX,
        label="DeepSeek V4.1 Flash (Thinking, Max)",
        description="Current DeepSeek Flash wire model with max thinking and a 32K application output cap.",
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-flash-non-reasoning": _preset(
        config=DEEPSEEK_FLASH_NON_REASONING,
        label="DeepSeek V4.1 Flash (Non-Thinking)",
        description="Current DeepSeek Flash wire model with thinking disabled and 1M context.",
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-v4-flash": _preset(
        config=DEEPSEEK_V4_FLASH,
        label="DeepSeek V4 Flash (Legacy Key → V4.1 Flash High)",
        description="Saved-key compatibility choice; AgentRules sends deepseek-flash with high thinking.",
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-v4-flash-low": _preset(
        config=DEEPSEEK_V4_FLASH_LOW,
        label="DeepSeek V4 Flash (Legacy Key → V4.1 Flash Low)",
        description="Saved-key compatibility choice; AgentRules sends deepseek-flash with low thinking.",
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-v4-flash-max": _preset(
        config=DEEPSEEK_V4_FLASH_MAX,
        label="DeepSeek V4 Flash (Legacy Key → V4.1 Flash Max)",
        description="Saved-key compatibility choice; AgentRules sends deepseek-flash with max thinking.",
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-v4-flash-non-reasoning": _preset(
        config=DEEPSEEK_V4_FLASH_NON_REASONING,
        label="DeepSeek V4 Flash (Legacy Key → V4.1 Flash Non-Thinking)",
        description="Saved-key compatibility choice; AgentRules sends deepseek-flash with thinking disabled.",
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-v4-pro": _preset(
        config=DEEPSEEK_V4_PRO,
        label="DeepSeek V4 Pro (Thinking, High)",
        description="Highest-capability DeepSeek V4 model with thinking enabled at high effort and 1M context.",
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-v4-pro-low": _preset(
        config=DEEPSEEK_V4_PRO_LOW,
        label="DeepSeek V4 Pro (Thinking, Low)",
        description="DeepSeek V4 Pro with low thinking effort and the conservative 32K output cap.",
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-v4-pro-max": _preset(
        config=DEEPSEEK_V4_PRO_MAX,
        label="DeepSeek V4 Pro (Thinking, Max)",
        description="DeepSeek V4 Pro with maximum reasoning effort and 1M context for the hardest tasks.",
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-v4-pro-non-reasoning": _preset(
        config=DEEPSEEK_V4_PRO_NON_REASONING,
        label="DeepSeek V4 Pro (Non-Thinking)",
        description="DeepSeek V4 Pro with thinking explicitly disabled and 1M context.",
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-reasoner": _preset(
        config=DEEPSEEK_REASONER,
        label="DeepSeek Reasoner (Legacy Key → V4.1 Flash High)",
        description=(
            "Compatibility preset for saved configurations. Uses deepseek-flash "
            "with thinking enabled at high effort."
        ),
        provider=ModelProvider.DEEPSEEK,
    ),
    "deepseek-chat": _preset(
        config=DEEPSEEK_CHAT,
        label="DeepSeek Chat (Legacy Key → V4.1 Flash Non-Thinking)",
        description=(
            "Compatibility preset for saved configurations. Uses deepseek-flash "
            "with thinking disabled."
        ),
        provider=ModelProvider.DEEPSEEK,
    ),
    "grok-4.7": _preset(
        config=GROK_4_7,
        label="Grok 4.7 (Reasoning High, Recommended)",
        description="Recommended general xAI model with default high reasoning and 500K context.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.7-reasoning-low": _preset(
        config=GROK_4_7_LOW,
        label="Grok 4.7 (Reasoning Low)",
        description="Grok 4.7 with low reasoning for latency-sensitive work.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.7-reasoning-medium": _preset(
        config=GROK_4_7_MEDIUM,
        label="Grok 4.7 (Reasoning Medium)",
        description="Grok 4.7 with medium reasoning for balanced latency and depth.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.7-reasoning-xhigh": _preset(
        config=GROK_4_7_XHIGH,
        label="Grok 4.7 (Reasoning XHigh)",
        description="Grok 4.7 with xhigh reasoning for the most complex agentic work.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.6": _preset(
        config=GROK_4_6,
        label="Grok 4.6 (Reasoning High, Fallback; Direct Default)",
        description=(
            "Previous general xAI model and direct-constructor default, retained as a "
            "500K-context fallback pending evaluation."
        ),
        provider=ModelProvider.XAI,
    ),
    "grok-4.6-reasoning-low": _preset(
        config=GROK_4_6_LOW,
        label="Grok 4.6 (Reasoning Low)",
        description="Grok 4.6 with low reasoning for latency-sensitive work.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.6-reasoning-medium": _preset(
        config=GROK_4_6_MEDIUM,
        label="Grok 4.6 (Reasoning Medium)",
        description="Grok 4.6 with medium reasoning for balanced latency and depth.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.6-reasoning-xhigh": _preset(
        config=GROK_4_6_XHIGH,
        label="Grok 4.6 (Reasoning XHigh)",
        description="Grok 4.6 with xhigh reasoning for the most complex agentic work.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.5": _preset(
        config=GROK_4_5,
        label="Grok 4.5 (Reasoning High, Fallback)",
        description="Previous general xAI model retained as a 500K-context fallback.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.5-reasoning-medium": _preset(
        config=GROK_4_5_MEDIUM,
        label="Grok 4.5 (Reasoning Medium)",
        description="Grok 4.5 with medium reasoning for balanced latency and depth.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.5-reasoning-low": _preset(
        config=GROK_4_5_LOW,
        label="Grok 4.5 (Reasoning Low)",
        description="Grok 4.5 with low reasoning for latency-sensitive agentic work.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.20-reasoning": _preset(
        config=GROK_4_20_REASONING,
        label="Grok 4.20 (Specialized, Pinned 0309, Reasoning)",
        description="Pinned Grok 4.20 reasoning model with identity-owned reasoning and 1M context.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.20-non-reasoning": _preset(
        config=GROK_4_20_NON_REASONING,
        label="Grok 4.20 (Specialized, Pinned 0309, Non-Reasoning)",
        description="Pinned Grok 4.20 non-reasoning model with 1M context.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.3": _preset(
        config=GROK_4_3,
        label="Grok 4.3",
        description="Canonical xAI flagship model with configurable reasoning effort and agentic tool calling.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.3-reasoning-medium": _preset(
        config=GROK_4_3_REASONING_MEDIUM,
        label="Grok 4.3 (Reasoning Medium)",
        description="Canonical Grok 4.3 preset with balanced reasoning effort.",
        provider=ModelProvider.XAI,
    ),
    "grok-4.3-non-reasoning": _preset(
        config=GROK_4_3_NON_REASONING,
        label="Grok 4.3 (Non-Reasoning)",
        description="Canonical Grok 4.3 preset with explicit non-reasoning mode.",
        provider=ModelProvider.XAI,
    ),
    "grok-4-0709": _preset(
        config=GROK_4_0709,
        label="Grok 4 (July 09, Legacy)",
        description="Retired Grok 4 slug preserved for backwards compatibility; xAI routes requests to Grok 4.3.",
        provider=ModelProvider.XAI,
    ),
    "grok-4-fast-reasoning": _preset(
        config=GROK_4_FAST_REASONING,
        label="Grok 4 Fast (Reasoning, Legacy)",
        description=(
            "Retired Grok 4 fast reasoning slug preserved for backwards compatibility; "
            "xAI routes requests to Grok 4.3."
        ),
        provider=ModelProvider.XAI,
    ),
    "grok-4-fast-non-reasoning": _preset(
        config=GROK_4_FAST_NON_REASONING,
        label="Grok 4 Fast (Non-Reasoning, Legacy)",
        description=(
            "Retired Grok 4 fast non-reasoning slug preserved for backwards compatibility; "
            "xAI routes requests to Grok 4.3."
        ),
        provider=ModelProvider.XAI,
    ),
    "grok-4-1-fast-reasoning": _preset(
        config=GROK_4_1_FAST_REASONING,
        label="Grok 4.1 Fast (Reasoning, Legacy)",
        description=(
            "Retired Grok 4.1 fast reasoning slug preserved for backwards compatibility; "
            "xAI routes requests to Grok 4.3."
        ),
        provider=ModelProvider.XAI,
    ),
    "grok-4-1-fast-non-reasoning": _preset(
        config=GROK_4_1_FAST_NON_REASONING,
        label="Grok 4.1 Fast (Non-Reasoning, Legacy)",
        description=(
            "Retired Grok 4.1 fast non-reasoning slug preserved for backwards compatibility; "
            "xAI routes requests to Grok 4.3."
        ),
        provider=ModelProvider.XAI,
    ),
    "grok-build-0.1": _preset(
        config=GROK_BUILD_0_1,
        label="Grok Build 0.1 (Retired → Grok 4.7)",
        description="Saved selections use Grok 4.7 at high reasoning effort.",
        provider=ModelProvider.XAI,
    ),
    "grok-code-fast": _preset(
        config=GROK_CODE_FAST,
        label="Grok Code Fast (Retired → Grok 4.7)",
        description="Saved selections use Grok 4.7 at high reasoning effort.",
        provider=ModelProvider.XAI,
    ),
}


def _build_codex_runtime_presets() -> dict[str, PresetDefinition]:
    return {
        "codex-gpt-5.1-codex": _derive_codex_runtime_preset(
            BASE_MODEL_PRESETS["gpt-5.1-codex"],
            label="Codex GPT-5.1 Codex (Deprecated runtime selection)",
            description=(
                "Static compatibility selection retained for saved Codex settings. It remains bound "
                "to GPT-5.1 Codex and is selectable only when the app-server catalog reports it."
            ),
        ),
        "codex-gpt-5.2-codex": _derive_codex_runtime_preset(
            BASE_MODEL_PRESETS["gpt-5.2-codex"],
            label="Codex GPT-5.2 Codex (Deprecated runtime selection)",
            description=(
                "Static compatibility selection retained for saved Codex settings. It remains bound "
                "to GPT-5.2 Codex and is selectable only when the app-server catalog reports it."
            ),
        ),
        "codex-gpt-5.3-codex": _derive_codex_runtime_preset(BASE_MODEL_PRESETS["gpt-5.3-codex"]),
        "codex-gpt-5.4": _derive_codex_runtime_preset(
            BASE_MODEL_PRESETS["gpt-5.4-2026-03-05"],
            label="Codex GPT-5.4",
            description=(
                "GPT-5.4 pinned March 5 2026 snapshot routed through the Codex app-server runtime."
            ),
        ),
    }


def _build_claude_code_runtime_presets() -> dict[str, PresetDefinition]:
    return {
        "claude-code-default": _claude_code_runtime_managed_preset(
            model_name=CLAUDE_CODE_RUNTIME_DEFAULT_MODEL,
            label="Claude Code Runtime Default (Moving)",
            description=(
                "Omits the model override so Claude Code uses the account or organization default. "
                "The resolved model can change with runtime and account policy."
            ),
        ),
        "claude-code-best": _claude_code_runtime_managed_preset(
            model_name="best",
            label="Claude Code Best Alias (Moving)",
            description="Uses Claude Code's moving best alias; model, availability, and cost can change.",
        ),
        "claude-code-sonnet": _claude_code_runtime_managed_preset(
            model_name="sonnet",
            label="Claude Code Sonnet Alias (Moving)",
            description="Uses Claude Code's moving sonnet alias rather than a reproducible model ID.",
        ),
        "claude-code-opus": _claude_code_runtime_managed_preset(
            model_name="opus",
            label="Claude Code Opus Alias (Moving)",
            description="Uses Claude Code's moving opus alias rather than a reproducible model ID.",
        ),
        "claude-code-fable": _claude_code_runtime_managed_preset(
            model_name="fable",
            reasoning=ReasoningMode.DYNAMIC,
            label="Claude Code Fable Alias (Moving, Always Adaptive)",
            description=(
                "Uses Claude Code's moving fable alias with runtime-owned adaptive thinking; "
                "requires Claude Code 2.1.170 or later."
            ),
        ),
        "claude-code-haiku-alias": _claude_code_runtime_managed_preset(
            model_name="haiku",
            label="Claude Code Haiku Alias (Moving)",
            description="Uses Claude Code's moving haiku alias rather than a reproducible model ID.",
        ),
        "claude-code-fable-5.2": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-fable-5.2-reasoning-medium"]
        ),
        "claude-code-fable-5.1": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-fable-5.1"]
        ),
        "claude-code-opus-5.5": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-5.5"]
        ),
        "claude-code-sonnet-5.5": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-sonnet-5.5"]
        ),
        "claude-code-haiku-5.5": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-haiku-5.5"]
        ),
        "claude-code-sonnet-5": _derive_claude_code_runtime_preset(BASE_MODEL_PRESETS["claude-sonnet-5"]),
        "claude-code-sonnet-5-reasoning-low": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-sonnet-5-reasoning-low"]
        ),
        "claude-code-sonnet-5-reasoning-medium": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-sonnet-5-reasoning-medium"]
        ),
        "claude-code-sonnet-5-reasoning-high": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-sonnet-5-reasoning-high"]
        ),
        "claude-code-sonnet-5-reasoning-xhigh": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-sonnet-5-reasoning-xhigh"]
        ),
        "claude-code-sonnet-5-reasoning-max": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-sonnet-5-reasoning-max"]
        ),
        "claude-code-fable-5-reasoning-low": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-fable-5-reasoning-low"]
        ),
        "claude-code-fable-5-reasoning-medium": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-fable-5-reasoning-medium"]
        ),
        "claude-code-fable-5-reasoning-high": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-fable-5-reasoning-high"]
        ),
        "claude-code-fable-5-reasoning-xhigh": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-fable-5-reasoning-xhigh"]
        ),
        "claude-code-fable-5-reasoning-max": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-fable-5-reasoning-max"]
        ),
        "claude-code-sonnet-4.6": _derive_claude_code_runtime_preset(BASE_MODEL_PRESETS["claude-sonnet-4.6"]),
        "claude-code-sonnet-4.6-reasoning-high": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-sonnet-4.6-reasoning-high"]
        ),
        "claude-code-sonnet-4.6-reasoning-medium": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-sonnet-4.6-reasoning-medium"]
        ),
        "claude-code-sonnet-4.6-reasoning-low": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-sonnet-4.6-reasoning-low"]
        ),
        "claude-code-opus-4.6": _derive_claude_code_runtime_preset(BASE_MODEL_PRESETS["claude-opus-4.6"]),
        "claude-code-opus-4.6-reasoning": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.6-reasoning"]
        ),
        "claude-code-opus-4.6-reasoning-medium": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.6-reasoning-medium"]
        ),
        "claude-code-opus-4.6-reasoning-low": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.6-reasoning-low"]
        ),
        "claude-code-opus-4.6-reasoning-max": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.6-reasoning-max"]
        ),
        "claude-code-opus-4.7": _derive_claude_code_runtime_preset(BASE_MODEL_PRESETS["claude-opus-4.7"]),
        "claude-code-opus-4.7-reasoning": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.7-reasoning"]
        ),
        "claude-code-opus-4.7-reasoning-medium": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.7-reasoning-medium"]
        ),
        "claude-code-opus-4.7-reasoning-low": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.7-reasoning-low"]
        ),
        "claude-code-opus-4.7-reasoning-xhigh": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.7-reasoning-xhigh"]
        ),
        "claude-code-opus-4.7-reasoning-max": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.7-reasoning-max"]
        ),
        "claude-code-opus-4.8": _derive_claude_code_runtime_preset(BASE_MODEL_PRESETS["claude-opus-4.8"]),
        "claude-code-opus-4.8-reasoning": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.8-reasoning"]
        ),
        "claude-code-opus-4.8-reasoning-medium": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.8-reasoning-medium"]
        ),
        "claude-code-opus-4.8-reasoning-low": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.8-reasoning-low"]
        ),
        "claude-code-opus-4.8-reasoning-xhigh": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.8-reasoning-xhigh"]
        ),
        "claude-code-opus-4.8-reasoning-max": _derive_claude_code_runtime_preset(
            BASE_MODEL_PRESETS["claude-opus-4.8-reasoning-max"]
        ),
        "claude-code-haiku": _derive_claude_code_runtime_preset(BASE_MODEL_PRESETS["claude-haiku"]),
    }


MODEL_PRESETS: dict[str, PresetDefinition] = {
    **BASE_MODEL_PRESETS,
    **_build_codex_runtime_presets(),
    **_build_claude_code_runtime_presets(),
}

MODEL_PRESET_DEFAULTS: dict[str, str] = {
    "phase1": "gpt56-sol-default",
    "phase2": "gpt56-sol-default",
    "phase3": "gpt56-sol-default",
    "phase4": "gpt56-sol-default",
    "phase5": "gpt56-sol-default",
    "final": "gpt56-sol-default",
    "researcher": "gpt56-sol-default",
}


def _build_default_model_config() -> dict[str, ModelConfig]:
    config: dict[str, ModelConfig] = {}
    for phase, preset_key in MODEL_PRESET_DEFAULTS.items():
        preset: PresetDefinition = MODEL_PRESETS[preset_key]
        config[phase] = preset["config"]
    return config


# Default model configuration (mutated at runtime when overrides are applied)
MODEL_CONFIG = _build_default_model_config()
