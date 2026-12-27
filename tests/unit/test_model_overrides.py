import os
import tempfile
import unittest
from datetime import UTC, date, datetime, time, timedelta
from importlib import reload
from unittest.mock import patch

from agentrules.core.agents.base import ModelProvider, ReasoningMode
from agentrules.core.types import models as model_types
from agentrules.core.types.models import CLAUDE_CODE_RUNTIME_DEFAULT_MODEL


class ModelOverrideTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        os.environ["AGENTRULES_CONFIG_DIR"] = self.temp_dir.name

        import agentrules.core.configuration as configuration_package
        import agentrules.core.configuration.constants as configuration_constants
        import agentrules.core.configuration.manager as configuration_manager_module
        import agentrules.core.configuration.model_presets as model_config
        import agentrules.core.configuration.repository as configuration_repository
        from agentrules.config import agents as agents_module

        reload(configuration_constants)
        reload(configuration_repository)
        reload(configuration_manager_module)
        reload(configuration_package)
        configuration_package.get_config_manager.cache_clear()

        reload(agents_module)
        reload(model_config)

        self.config_manager = configuration_package.get_config_manager()
        self.model_config = model_config
        self.agents_module = agents_module

    def tearDown(self) -> None:
        self.model_config.apply_user_overrides({})
        from agentrules.core.configuration import get_config_manager

        get_config_manager.cache_clear()
        self.temp_dir.cleanup()
        os.environ.pop("AGENTRULES_CONFIG_DIR", None)

    def test_apply_user_overrides_updates_phase_mapping(self) -> None:
        default_key = self.agents_module.MODEL_PRESET_DEFAULTS["phase1"]
        default_config = self.agents_module.MODEL_PRESETS[default_key]["config"]

        # Ensure defaults applied
        self.model_config.apply_user_overrides({})
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase1"], default_config)

        # Apply override
        self.config_manager.set_phase_model("phase1", "claude-sonnet-5.5")
        self.model_config.apply_user_overrides()
        expected = self.agents_module.MODEL_PRESETS["claude-sonnet-5.5"]["config"]
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase1"], expected)

        # Remove override and ensure default restored
        self.config_manager.set_phase_model("phase1", None)
        self.model_config.apply_user_overrides()
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase1"], default_config)

    def test_apply_user_overrides_remaps_legacy_gemini_preview_presets_without_warning_by_default(self) -> None:
        self.config_manager.set_phase_model("phase3", "gemini-3-pro-preview")
        self.config_manager.set_phase_model("phase4", "gemini-3.1-flash-lite-preview")

        with self.assertNoLogs("agentrules.core.configuration.model_presets", level="WARNING"):
            applied = self.model_config.apply_user_overrides()

        self.assertEqual(applied["phase3"], "gemini-3.1-pro-preview")
        self.assertEqual(applied["phase4"], "gemini-3.1-flash-lite")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase3"].model_name, "gemini-3.1-pro-preview")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase4"].model_name, "gemini-3.1-flash-lite")

    def test_apply_user_overrides_can_warn_for_legacy_gemini_preview_runtime_remap(self) -> None:
        self.config_manager.set_phase_model("phase3", "gemini-3-pro-preview")
        self.config_manager.set_phase_model("phase4", "gemini-3.1-flash-lite-preview")

        with self.assertLogs("agentrules.core.configuration.model_presets", level="WARNING") as captured:
            applied = self.model_config.apply_user_overrides(warn_deprecated=True)

        self.assertEqual(applied["phase3"], "gemini-3.1-pro-preview")
        self.assertEqual(applied["phase4"], "gemini-3.1-flash-lite")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase3"].model_name, "gemini-3.1-pro-preview")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase4"].model_name, "gemini-3.1-flash-lite")
        self.assertTrue(any("gemini-3-pro-preview" in message for message in captured.output))
        self.assertTrue(any("gemini-3.1-flash-lite-preview" in message for message in captured.output))

    def test_apply_user_overrides_remaps_legacy_xai_presets_without_warning_by_default(self) -> None:
        self.config_manager.set_phase_model("phase3", "grok-4-0709")
        self.config_manager.set_phase_model("phase4", "grok-code-fast")

        with self.assertNoLogs("agentrules.core.configuration.model_presets", level="WARNING"):
            applied = self.model_config.apply_user_overrides()

        self.assertEqual(applied["phase3"], "grok-4.3-reasoning-medium")
        self.assertEqual(applied["phase4"], "grok-4.7")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase3"].model_name, "grok-4.3")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase3"].reasoning, ReasoningMode.MEDIUM)
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase4"].model_name, "grok-4.7")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase4"].reasoning, ReasoningMode.HIGH)
        self.assertEqual(self.config_manager.get_model_overrides()["phase4"], "grok-code-fast")

    def test_apply_user_overrides_can_warn_for_legacy_xai_runtime_remap(self) -> None:
        self.config_manager.set_phase_model("phase3", "grok-4-fast-non-reasoning")
        self.config_manager.set_phase_model("phase4", "grok-build-0.1")

        with self.assertLogs("agentrules.core.configuration.model_presets", level="WARNING") as captured:
            applied = self.model_config.apply_user_overrides(warn_deprecated=True)

        self.assertEqual(applied["phase3"], "grok-4.3-non-reasoning")
        self.assertEqual(applied["phase4"], "grok-4.7")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase3"].model_name, "grok-4.3")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase3"].reasoning, ReasoningMode.DISABLED)
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase4"].model_name, "grok-4.7")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase4"].reasoning, ReasoningMode.HIGH)
        self.assertTrue(any("grok-4-fast-non-reasoning" in message for message in captured.output))
        self.assertTrue(any("grok-build-0.1" in message and "grok-4.7" in message for message in captured.output))
        self.assertEqual(self.config_manager.get_model_overrides()["phase4"], "grok-build-0.1")

    def test_saved_o4_mini_presets_redirect_to_the_matching_terra_effort(self) -> None:
        cases = {
            "phase2": ("o4-mini-low", "gpt56-terra-low", ReasoningMode.LOW),
            "phase3": ("o4-mini-medium", "gpt56-terra-default", ReasoningMode.MEDIUM),
            "phase4": ("o4-mini-high", "gpt56-terra-high", ReasoningMode.HIGH),
        }
        for phase, (saved_key, _, _) in cases.items():
            self.config_manager.set_phase_model(phase, saved_key)

        with self.assertLogs("agentrules.core.configuration.model_presets", level="WARNING") as captured:
            applied = self.model_config.apply_user_overrides(warn_deprecated=True)

        stored = self.config_manager.get_model_overrides()
        for phase, (saved_key, effective_key, effort) in cases.items():
            with self.subTest(saved_key=saved_key):
                self.assertEqual(stored[phase], saved_key)
                self.assertEqual(applied[phase], effective_key)
                config = self.agents_module.MODEL_CONFIG[phase]
                self.assertEqual((config.model_name, config.reasoning), ("gpt-5.6-terra", effort))
                self.assertTrue(
                    any(saved_key in message and effective_key in message for message in captured.output)
                )

    def test_apply_user_overrides_warns_without_remapping_deprecated_live_openai_model(self) -> None:
        self.config_manager.set_phase_model("phase4", "gpt5-mini-medium")
        with patch.object(self.model_config, "datetime") as clock:
            clock.now.return_value = datetime(2026, 11, 27, tzinfo=UTC)
            with self.assertLogs("agentrules.core.configuration.model_presets", level="WARNING") as captured:
                applied = self.model_config.apply_user_overrides(warn_deprecated=True)

        self.assertEqual(applied["phase4"], "gpt5-mini-medium")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase4"].model_name, "gpt-5-mini")
        self.assertTrue(
            any("gpt5-mini-medium" in message and "remains bound" in message for message in captured.output)
        )

    def test_saved_gemini_and_anthropic_presets_switch_at_cutover_without_rewriting_config(self) -> None:
        # Each configuration tuple is the saved or effective key, wire model, reasoning mode, and Anthropic effort.
        cutovers = (
            (
                date(2026, 11, 30),
                ("claude-sonnet", "claude-sonnet-4-5", ReasoningMode.DISABLED, None),
                ("claude-sonnet-5.5-between-tools", "claude-sonnet-5-5", ReasoningMode.DISABLED, "high"),
            ),
            (
                date(2026, 11, 30),
                ("claude-sonnet-reasoning", "claude-sonnet-4-5", ReasoningMode.ENABLED, None),
                ("claude-sonnet-5.5", "claude-sonnet-5-5", ReasoningMode.DYNAMIC, "high"),
            ),
            (
                date(2026, 12, 1),
                ("gemini-pro", "gemini-2.5-pro", ReasoningMode.DYNAMIC, None),
                ("gemini-3.8-flash", "gemini-3.8-flash", ReasoningMode.MEDIUM, None),
            ),
            (
                date(2026, 12, 1),
                ("gemini-flash", "gemini-2.5-flash", ReasoningMode.DISABLED, None),
                ("gemini-3.5-flash-lite", "gemini-3.5-flash-lite", ReasoningMode.MINIMAL, None),
            ),
            (
                date(2026, 12, 1),
                ("gemini-flash-thinking", "gemini-2.5-flash", ReasoningMode.DYNAMIC, None),
                ("gemini-3.5-flash-lite-reasoning-medium", "gemini-3.5-flash-lite", ReasoningMode.MEDIUM, None),
            ),
            (
                date(2026, 12, 15),
                ("gemini-4-argon", "gemini-4-argon", ReasoningMode.MEDIUM, None),
                ("gemini-4-carbon", "gemini-4-carbon", ReasoningMode.MEDIUM, None),
            ),
            (
                date(2026, 12, 15),
                ("gemini-4-argon-reasoning-low", "gemini-4-argon", ReasoningMode.LOW, None),
                ("gemini-4-carbon-reasoning-low", "gemini-4-carbon", ReasoningMode.LOW, None),
            ),
            (
                date(2026, 12, 15),
                ("gemini-4-argon-reasoning-high", "gemini-4-argon", ReasoningMode.HIGH, None),
                ("gemini-4-carbon-reasoning-high", "gemini-4-carbon", ReasoningMode.HIGH, None),
            ),
            (
                date(2027, 1, 22),
                ("claude-opus-4.5", "claude-opus-4-5-20251101", ReasoningMode.DISABLED, None),
                ("claude-opus-5.5-reasoning-low", "claude-opus-5-5", ReasoningMode.DYNAMIC, "low"),
            ),
            (
                date(2027, 1, 22),
                ("claude-opus-4.5-reasoning", "claude-opus-4-5-20251101", ReasoningMode.ENABLED, None),
                ("claude-opus-5.5-reasoning-high", "claude-opus-5-5", ReasoningMode.DYNAMIC, "high"),
            ),
        )
        for cutover, original, replacement in cutovers:
            saved_key = original[0]
            self.config_manager.set_phase_model("phase3", saved_key)
            for offset, expected in ((-1, original), (0, replacement), (1, replacement)):
                as_of = cutover + timedelta(days=offset)
                with self.subTest(saved_key=saved_key, as_of=as_of):
                    with patch.object(self.model_config, "datetime") as clock:
                        clock.now.return_value = datetime.combine(as_of, time.min, tzinfo=UTC)
                        applied = self.model_config.apply_user_overrides()

                    config = self.agents_module.MODEL_CONFIG["phase3"]
                    self.assertEqual(
                        (applied["phase3"], config.model_name, config.reasoning, config.anthropic_effort),
                        expected,
                    )
                    self.assertEqual(self.config_manager.get_model_overrides()["phase3"], saved_key)

    def test_apply_user_overrides_redirects_retired_openai_codex_models(self) -> None:
        self.config_manager.set_phase_model("phase3", "gpt-5.1-codex")
        self.config_manager.set_phase_model("phase4", "gpt-5.2-codex")

        with self.assertLogs("agentrules.core.configuration.model_presets", level="WARNING") as captured:
            applied = self.model_config.apply_user_overrides(warn_deprecated=True)

        self.assertEqual(applied["phase3"], "gpt56-sol-default")
        self.assertEqual(applied["phase4"], "gpt56-sol-default")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase3"].model_name, "gpt-5.6-sol")
        self.assertEqual(self.agents_module.MODEL_CONFIG["phase4"].model_name, "gpt-5.6-sol")
        self.assertTrue(any("gpt-5.1-codex" in message and "will resolve" in message for message in captured.output))
        self.assertTrue(any("gpt-5.2-codex" in message and "will resolve" in message for message in captured.output))

    def test_saved_deepseek_flash_keys_keep_identity_and_dispatch_canonical_model(self) -> None:
        selections = {
            "phase1": ("deepseek-v4-flash", "deepseek-flash", ReasoningMode.HIGH),
            "phase2": ("deepseek-v4-flash-low", "deepseek-flash-low", ReasoningMode.LOW),
            "phase3": ("deepseek-v4-flash-max", "deepseek-flash-max", ReasoningMode.MAX),
            "phase4": (
                "deepseek-v4-flash-non-reasoning",
                "deepseek-flash-non-reasoning",
                ReasoningMode.DISABLED,
            ),
            "phase5": ("deepseek-chat", "deepseek-flash-non-reasoning", ReasoningMode.DISABLED),
            "final": ("deepseek-reasoner", "deepseek-flash", ReasoningMode.HIGH),
        }
        for phase, (saved_key, _, _) in selections.items():
            self.config_manager.set_phase_model(phase, saved_key)

        configured = self.model_config.get_configured_presets()
        with self.assertLogs("agentrules.core.configuration.model_presets", level="WARNING"):
            active = self.model_config.apply_user_overrides(warn_deprecated=True)

        for phase, (saved_key, active_key, reasoning) in selections.items():
            self.assertEqual(configured[phase], saved_key)
            self.assertEqual(active[phase], active_key)
            self.assertEqual(self.agents_module.MODEL_CONFIG[phase].model_name, "deepseek-flash")
            self.assertEqual(self.agents_module.MODEL_CONFIG[phase].reasoning, reasoning)

    def test_get_configured_presets_preserves_legacy_deepseek_keys(self) -> None:
        configured = self.model_config.get_configured_presets(
            {"phase3": "deepseek-chat", "phase4": "deepseek-reasoner"}
        )

        self.assertEqual(configured["phase3"], "deepseek-chat")
        self.assertEqual(configured["phase4"], "deepseek-reasoner")

    def test_get_active_presets_remaps_legacy_gemini_preview_presets_for_runtime(self) -> None:
        active = self.model_config.get_active_presets(
            {
                "phase3": "gemini-3-pro-preview",
                "phase4": "gemini-3.1-flash-lite-preview",
            }
        )

        self.assertEqual(active["phase3"], "gemini-3.1-pro-preview")
        self.assertEqual(active["phase4"], "gemini-3.1-flash-lite")

    def test_get_active_presets_remaps_legacy_xai_presets_for_runtime(self) -> None:
        active = self.model_config.get_active_presets(
            {
                "phase3": "grok-4-0709",
                "phase4": "grok-code-fast",
            }
        )

        self.assertEqual(active["phase3"], "grok-4.3-reasoning-medium")
        self.assertEqual(active["phase4"], "grok-4.7")

    def test_get_active_presets_respects_explicit_empty_overrides(self) -> None:
        self.config_manager.set_phase_model("phase3", "gemini-3-pro-preview")
        active = self.model_config.get_active_presets({})

        self.assertEqual(active["phase3"], self.agents_module.MODEL_PRESET_DEFAULTS["phase3"])

    def test_get_configured_presets_preserves_legacy_gemini_preview_presets(self) -> None:
        configured = self.model_config.get_configured_presets(
            {
                "phase3": "gemini-3-pro-preview",
                "phase4": "gemini-3.1-flash-lite-preview",
            }
        )

        self.assertEqual(configured["phase3"], "gemini-3-pro-preview")
        self.assertEqual(configured["phase4"], "gemini-3.1-flash-lite-preview")

    def test_get_configured_presets_preserves_legacy_xai_presets(self) -> None:
        configured = self.model_config.get_configured_presets(
            {
                "phase3": "grok-4-fast-non-reasoning",
                "phase4": "grok-code-fast",
            }
        )

        self.assertEqual(configured["phase3"], "grok-4-fast-non-reasoning")
        self.assertEqual(configured["phase4"], "grok-code-fast")

    def test_get_configured_presets_respects_explicit_empty_overrides(self) -> None:
        self.config_manager.set_phase_model("phase3", "gemini-3-pro-preview")
        configured = self.model_config.get_configured_presets({})

        self.assertEqual(configured["phase3"], self.agents_module.MODEL_PRESET_DEFAULTS["phase3"])

    def test_get_active_preset_key_remaps_legacy_gemini_preview_presets_for_runtime(self) -> None:
        self.assertEqual(
            self.model_config.get_active_preset_key("phase3", {"phase3": "gemini-3-pro-preview"}),
            "gemini-3.1-pro-preview",
        )
        self.assertEqual(
            self.model_config.get_active_preset_key("phase4", {"phase4": "gemini-3.1-flash-lite-preview"}),
            "gemini-3.1-flash-lite",
        )

    def test_get_active_preset_key_remaps_legacy_xai_presets_for_runtime(self) -> None:
        self.assertEqual(
            self.model_config.get_active_preset_key("phase3", {"phase3": "grok-4-0709"}),
            "grok-4.3-reasoning-medium",
        )
        self.assertEqual(
            self.model_config.get_active_preset_key("phase4", {"phase4": "grok-code-fast"}),
            "grok-4.7",
        )

    def test_get_model_config_for_preset_key_remaps_legacy_gemini_preview_presets_for_runtime(self) -> None:
        phase3_config = self.model_config.get_model_config_for_preset_key("gemini-3-pro-preview")
        phase4_config = self.model_config.get_model_config_for_preset_key("gemini-3.1-flash-lite-preview")

        assert phase3_config is not None
        assert phase4_config is not None
        self.assertEqual(phase3_config.model_name, "gemini-3.1-pro-preview")
        self.assertEqual(phase4_config.model_name, "gemini-3.1-flash-lite")

    def test_get_model_config_for_preset_key_remaps_legacy_xai_presets_for_runtime(self) -> None:
        phase3_config = self.model_config.get_model_config_for_preset_key("grok-4-fast-non-reasoning")
        phase4_config = self.model_config.get_model_config_for_preset_key("grok-code-fast")

        assert phase3_config is not None
        assert phase4_config is not None
        self.assertEqual(phase3_config.model_name, "grok-4.3")
        self.assertEqual(phase3_config.reasoning, ReasoningMode.DISABLED)
        self.assertEqual(phase4_config.model_name, "grok-4.7")
        self.assertEqual(phase4_config.reasoning, ReasoningMode.HIGH)

    def test_apply_user_overrides_respects_explicit_empty_overrides(self) -> None:
        default_key = self.agents_module.MODEL_PRESET_DEFAULTS["phase3"]
        default_config = self.agents_module.MODEL_PRESETS[default_key]["config"]

        self.config_manager.set_phase_model("phase3", "gemini-3-pro-preview")
        self.model_config.apply_user_overrides({})

        self.assertEqual(self.agents_module.MODEL_CONFIG["phase3"], default_config)

    def test_customized_retired_phase_default_resolves_for_runtime(self) -> None:
        with patch.dict(self.agents_module.MODEL_PRESET_DEFAULTS, {"phase3": "o4-mini-low"}):
            applied = self.model_config.apply_user_overrides({})
            active = self.model_config.get_active_presets({})
            configured = self.model_config.get_configured_presets({})

        self.assertEqual(applied["phase3"], "gpt56-terra-low")
        self.assertEqual(active["phase3"], "gpt56-terra-low")
        self.assertEqual(configured["phase3"], "o4-mini-low")
        config = self.agents_module.MODEL_CONFIG["phase3"]
        self.assertEqual(config.model_name, "gpt-5.6-terra")
        self.assertEqual(config.reasoning, ReasoningMode.LOW)

    def test_legacy_exported_gemini_constants_preserve_original_model_names(self) -> None:
        self.assertEqual(model_types.GEMINI_3_PRO_PREVIEW.model_name, "gemini-3-pro-preview")
        self.assertEqual(
            model_types.GEMINI_3_1_FLASH_LITE_PREVIEW.model_name,
            "gemini-3.1-flash-lite-preview",
        )

    def test_default_phase_presets_use_gpt56_sol_default(self) -> None:
        self.assertTrue(self.agents_module.MODEL_PRESET_DEFAULTS)
        self.assertTrue(
            all(
                value == "gpt56-sol-default"
                for value in self.agents_module.MODEL_PRESET_DEFAULTS.values()
            )
        )

    def test_explicit_gpt55_preset_remains_unchanged(self) -> None:
        config = self.model_config.get_model_config_for_preset_key("gpt55-default")

        self.assertIsNotNone(config)
        assert config is not None
        self.assertEqual(config.model_name, "gpt-5.5")
        self.assertEqual(config.reasoning, ReasoningMode.MEDIUM)

    def test_apply_user_overrides_accepts_dynamic_codex_runtime_model(self) -> None:
        runtime_model_key = self.model_config.make_codex_runtime_preset_key("gpt-6-codex-preview")

        self.config_manager.set_phase_model("phase3", runtime_model_key)
        self.model_config.apply_user_overrides()

        phase3_config = self.agents_module.MODEL_CONFIG["phase3"]
        self.assertEqual(phase3_config.provider, ModelProvider.CODEX)
        self.assertEqual(phase3_config.model_name, "gpt-6-codex-preview")
        self.assertEqual(phase3_config.reasoning, ReasoningMode.DYNAMIC)

    def test_apply_user_overrides_accepts_codex_runtime_default_key(self) -> None:
        self.config_manager.set_phase_model("phase3", self.model_config.CODEX_RUNTIME_DEFAULT_KEY)
        self.model_config.apply_user_overrides()

        phase3_config = self.agents_module.MODEL_CONFIG["phase3"]
        self.assertEqual(phase3_config.provider, ModelProvider.CODEX)
        self.assertEqual(phase3_config.model_name, self.model_config.CODEX_RUNTIME_DEFAULT_MODEL_NAME)
        self.assertEqual(phase3_config.reasoning, ReasoningMode.DYNAMIC)

    def test_dynamic_codex_runtime_key_generates_preset_info(self) -> None:
        runtime_model_key = self.model_config.make_codex_runtime_preset_key("gpt-6-codex-preview")

        preset_info = self.model_config.get_preset_info(runtime_model_key)

        self.assertIsNotNone(preset_info)
        assert preset_info is not None
        self.assertEqual(preset_info.provider, ModelProvider.CODEX)
        self.assertIn("gpt-6-codex-preview", preset_info.label)

    def test_codex_runtime_default_key_generates_preset_info(self) -> None:
        preset_info = self.model_config.get_preset_info(self.model_config.CODEX_RUNTIME_DEFAULT_KEY)

        self.assertIsNotNone(preset_info)
        assert preset_info is not None
        self.assertEqual(preset_info.provider, ModelProvider.CODEX)
        self.assertEqual(preset_info.key, self.model_config.CODEX_RUNTIME_DEFAULT_KEY)
        self.assertIn("runtime default", preset_info.label.lower())

    def test_legacy_codex_gpt54_resolves_to_runtime_model_name(self) -> None:
        model_name = self.model_config.resolve_codex_model_name_for_preset_key("codex-gpt-5.4")

        self.assertEqual(model_name, "gpt-5.4")

    def test_legacy_codex_runtime_gpt54_key_resolves_to_runtime_model_name(self) -> None:
        model_name = self.model_config.resolve_codex_model_name_for_preset_key(
            "codex-runtime:gpt-5.4-2026-03-05|effort=medium"
        )

        self.assertEqual(model_name, "gpt-5.4")

    def test_apply_user_overrides_accepts_legacy_codex_runtime_model_key(self) -> None:
        self.config_manager.set_phase_model("phase3", "codex-runtime:gpt-5.4-2026-03-05|effort=medium")
        self.model_config.apply_user_overrides()

        phase3_config = self.agents_module.MODEL_CONFIG["phase3"]
        self.assertEqual(phase3_config.provider, ModelProvider.CODEX)
        self.assertEqual(phase3_config.model_name, "gpt-5.4-2026-03-05")
        self.assertEqual(phase3_config.reasoning, ReasoningMode.MEDIUM)

    def test_dynamic_codex_runtime_key_with_effort_generates_reasoning_variant(self) -> None:
        runtime_model_key = self.model_config.make_codex_runtime_preset_key(
            "gpt-6-codex-preview",
            reasoning_effort="high",
        )

        preset_info = self.model_config.get_preset_info(runtime_model_key)

        self.assertIsNotNone(preset_info)
        assert preset_info is not None
        self.assertEqual(preset_info.provider, ModelProvider.CODEX)
        self.assertIn("(high)", preset_info.label.lower())

    def test_apply_user_overrides_accepts_dynamic_codex_runtime_model_with_default_effort(self) -> None:
        runtime_model_key = self.model_config.make_codex_runtime_preset_key(
            "gpt-6-codex-preview",
            reasoning_effort="medium",
        )

        self.config_manager.set_phase_model("phase3", runtime_model_key)
        self.model_config.apply_user_overrides()

        phase3_config = self.agents_module.MODEL_CONFIG["phase3"]
        self.assertEqual(phase3_config.provider, ModelProvider.CODEX)
        self.assertEqual(phase3_config.model_name, "gpt-6-codex-preview")
        self.assertEqual(phase3_config.reasoning, ReasoningMode.MEDIUM)

    def test_apply_user_overrides_accepts_dynamic_codex_runtime_model_with_explicit_effort(self) -> None:
        runtime_model_key = self.model_config.make_codex_runtime_preset_key(
            "gpt-6-codex-preview",
            reasoning_effort="low",
        )

        self.config_manager.set_phase_model("phase3", runtime_model_key)
        self.model_config.apply_user_overrides()

        phase3_config = self.agents_module.MODEL_CONFIG["phase3"]
        self.assertEqual(phase3_config.provider, ModelProvider.CODEX)
        self.assertEqual(phase3_config.model_name, "gpt-6-codex-preview")
        self.assertEqual(phase3_config.reasoning, ReasoningMode.LOW)

    def test_runtime_codex_catalog_presets_include_catalog_models(self) -> None:
        catalog_entries = [
            self.model_config.CodexRuntimeModelCatalogEntry(
                model="gpt-5.3-codex",
                display_name="GPT-5.3 Codex",
                description="Already defined internally.",
                is_default=True,
            ),
            self.model_config.CodexRuntimeModelCatalogEntry(
                model="gpt-6-codex-preview",
                display_name="GPT-6 Codex Preview",
                description="Runtime-only.",
            ),
        ]

        presets = self.model_config.build_codex_runtime_preset_infos(catalog_entries)
        preset_keys = {preset.key for preset in presets}

        self.assertIn(self.model_config.CODEX_RUNTIME_DEFAULT_KEY, preset_keys)
        self.assertIn(self.model_config.make_codex_runtime_preset_key("gpt-5.3-codex"), preset_keys)
        self.assertIn(self.model_config.make_codex_runtime_preset_key("gpt-6-codex-preview"), preset_keys)

    def test_runtime_codex_catalog_presets_expand_reasoning_variants(self) -> None:
        catalog_entries = [
            self.model_config.CodexRuntimeModelCatalogEntry(
                model="gpt-6-codex-preview",
                display_name="GPT-6 Codex Preview",
                description="Runtime-only.",
                default_reasoning_effort="medium",
                supported_reasoning_efforts=(
                    self.model_config.CodexRuntimeModelReasoningOption(
                        reasoning_effort="none",
                        description="Disable reasoning.",
                    ),
                    self.model_config.CodexRuntimeModelReasoningOption(
                        reasoning_effort="medium",
                        description="Balanced reasoning.",
                    ),
                    self.model_config.CodexRuntimeModelReasoningOption(
                        reasoning_effort="xhigh",
                        description="Maximum depth.",
                    ),
                ),
            ),
        ]

        presets = self.model_config.build_codex_runtime_preset_infos(catalog_entries)
        preset_keys = {preset.key for preset in presets}

        self.assertNotIn(
            self.model_config.make_codex_runtime_preset_key("gpt-6-codex-preview"),
            preset_keys,
        )
        self.assertIn(
            self.model_config.make_codex_runtime_preset_key("gpt-6-codex-preview", reasoning_effort="none"),
            preset_keys,
        )
        self.assertIn(
            self.model_config.make_codex_runtime_preset_key("gpt-6-codex-preview", reasoning_effort="medium"),
            preset_keys,
        )
        self.assertIn(
            self.model_config.make_codex_runtime_preset_key("gpt-6-codex-preview", reasoning_effort="xhigh"),
            preset_keys,
        )

    def test_runtime_codex_catalog_presets_include_no_effort_and_supported_efforts(self) -> None:
        catalog_entries = [
            self.model_config.CodexRuntimeModelCatalogEntry(
                model="gpt-5.2-codex",
                display_name="GPT-5.2 Codex",
                description="Doc-shaped entry.",
                default_reasoning_effort="medium",
                supported_reasoning_efforts=(
                    self.model_config.CodexRuntimeModelReasoningOption(
                        reasoning_effort="low",
                        description="Lower latency.",
                    ),
                ),
            ),
        ]

        presets = self.model_config.build_codex_runtime_preset_infos(catalog_entries)
        preset_keys = {preset.key for preset in presets}

        self.assertNotIn(
            self.model_config.make_codex_runtime_preset_key("gpt-5.2-codex"),
            preset_keys,
        )
        self.assertIn(
            self.model_config.make_codex_runtime_preset_key("gpt-5.2-codex", reasoning_effort="low"),
            preset_keys,
        )
        self.assertIn(
            self.model_config.make_codex_runtime_preset_key("gpt-5.2-codex", reasoning_effort="medium"),
            preset_keys,
        )

    def test_runtime_codex_catalog_presets_dedupe_alias_equivalent_models(self) -> None:
        catalog_entries = [
            self.model_config.CodexRuntimeModelCatalogEntry(
                model="gpt-5.4-2026-03-05",
                display_name="GPT-5.4",
                description="Legacy identifier.",
                default_reasoning_effort="medium",
            ),
            self.model_config.CodexRuntimeModelCatalogEntry(
                model="gpt-5.4",
                display_name="GPT-5.4",
                description="Canonical identifier.",
                default_reasoning_effort="medium",
            ),
        ]

        presets = self.model_config.build_codex_runtime_preset_infos(catalog_entries)
        preset_keys = {preset.key for preset in presets}

        self.assertIn(
            self.model_config.make_codex_runtime_preset_key("gpt-5.4", reasoning_effort="medium"),
            preset_keys,
        )
        self.assertNotIn(
            self.model_config.make_codex_runtime_preset_key("gpt-5.4-2026-03-05", reasoning_effort="medium"),
            preset_keys,
        )

    def test_runtime_codex_preset_key_round_trips_reasoning_effort(self) -> None:
        runtime_model_key = self.model_config.make_codex_runtime_preset_key(
            "gpt-6-codex-preview",
            reasoning_effort="xhigh",
        )

        selection = self.model_config.parse_codex_runtime_preset_selection(runtime_model_key)

        self.assertIsNotNone(selection)
        assert selection is not None
        self.assertEqual(selection.model_name, "gpt-6-codex-preview")
        self.assertEqual(selection.reasoning_effort, "xhigh")

    def test_runtime_codex_catalog_preserves_max_ultra_and_future_efforts_in_order(self) -> None:
        catalog_entries = [
            self.model_config.CodexRuntimeModelCatalogEntry(
                model="gpt-5.6-sol",
                default_reasoning_effort="medium",
                supported_reasoning_efforts=tuple(
                    self.model_config.CodexRuntimeModelReasoningOption(reasoning_effort=effort)
                    for effort in ("extreme", "ultra", "max", "low")
                ),
            )
        ]

        presets = self.model_config.build_codex_runtime_preset_infos(catalog_entries)
        efforts = [
            self.model_config.parse_codex_runtime_reasoning_for_preset_key(preset.key)
            for preset in presets
        ]

        self.assertEqual(efforts, ["medium", "low", "max", "ultra", "extreme"])

    def test_runtime_codex_future_effort_survives_preset_config(self) -> None:
        runtime_key = self.model_config.make_codex_runtime_preset_key(
            "gpt-5.6-sol",
            reasoning_effort="extreme",
        )

        config = self.model_config.get_model_config_for_preset_key(runtime_key)

        self.assertIsNotNone(config)
        assert config is not None
        self.assertEqual(config.runtime_reasoning_effort, "extreme")

    def test_runtime_codex_rejects_malformed_effort_tokens(self) -> None:
        for effort in ("UPPER", "bad effort", "", "a" * 33, "semi;colon"):
            with self.subTest(effort=effort):
                with self.assertRaises(ValueError):
                    self.model_config.make_codex_runtime_preset_key(
                        "gpt-5.6-sol",
                        reasoning_effort=effort,
                    )
                self.assertIsNone(
                    self.model_config.parse_codex_runtime_preset_selection(
                        f"codex-runtime:gpt-5.6-sol|effort={effort}"
                    )
                )

    def test_codex_gpt56_models_remain_runtime_discovered(self) -> None:
        static_codex_model_names = {
            preset["config"].model_name
            for preset in self.agents_module.MODEL_PRESETS.values()
            if preset["provider"] == ModelProvider.CODEX
        }

        self.assertFalse(
            {"gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna"} & static_codex_model_names
        )
        self.assertFalse(
            any(key.startswith("codex-gpt-5.6") for key in self.agents_module.MODEL_PRESETS)
        )

    def test_openai_registry_includes_new_gpt5_codex_and_snapshot_presets(self) -> None:
        self.assertIn("gpt5-mini-low", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt5-mini-medium", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt5-mini", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt55-none", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt55-default", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt55-xhigh", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt-5.2-codex", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt-5.3-codex", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt-5.4-2026-03-05", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt54-mini-none", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt54-mini-xhigh", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt54-nano-none", self.agents_module.MODEL_PRESETS)
        self.assertIn("gpt54-nano-xhigh", self.agents_module.MODEL_PRESETS)

        gpt56_keys = {
            "gpt56-sol-none",
            "gpt56-sol-low",
            "gpt56-sol-default",
            "gpt56-sol-high",
            "gpt56-sol-xhigh",
            "gpt56-sol-max",
            "gpt56-terra-low",
            "gpt56-terra-default",
            "gpt56-terra-high",
            "gpt56-luna-low",
            "gpt56-luna-default",
        }
        self.assertTrue(gpt56_keys.issubset(self.agents_module.MODEL_PRESETS))
        self.assertEqual(
            self.agents_module.MODEL_PRESETS["gpt56-sol-max"]["config"].reasoning,
            ReasoningMode.MAX,
        )
        self.assertNotIn("gpt55-pro", self.agents_module.MODEL_PRESETS)
        self.assertNotIn("gpt56-pro", self.agents_module.MODEL_PRESETS)

    def test_deprecated_codex_pins_remain_bound_to_their_runtime_models(self) -> None:
        deprecated_live_keys = (
            "codex-gpt-5.1-codex",
            "codex-gpt-5.2-codex",
        )

        for preset_key in deprecated_live_keys:
            with self.subTest(preset_key=preset_key):
                deprecation = self.model_config.get_preset_deprecation_info(preset_key)
                self.assertIsNotNone(deprecation)
                assert deprecation is not None
                self.assertIsNone(deprecation.replacement_key)
                self.assertEqual(self.model_config.resolve_runtime_preset_key(preset_key), preset_key)
                self.assertEqual(
                    self.model_config.get_model_config_for_preset_key(preset_key),
                    self.agents_module.MODEL_PRESETS[preset_key]["config"],
                )
                self.assertIn("Deprecated", self.agents_module.MODEL_PRESETS[preset_key]["label"])

    def test_december_openai_cutover_reports_effort_change_and_preserves_saved_keys(self) -> None:
        self.config_manager.set_phase_model("phase3", "gpt5-minimal")
        self.config_manager.set_phase_model("phase4", "gpt5-mini-medium")

        with patch.object(self.model_config, "datetime") as clock:
            clock.now.return_value = datetime(2026, 12, 11, tzinfo=UTC)
            with self.assertLogs("agentrules.core.configuration.model_presets", level="WARNING") as captured:
                applied = self.model_config.apply_user_overrides(warn_deprecated=True)

        self.assertEqual(applied["phase3"], "gpt61-sol-low")
        self.assertEqual(applied["phase4"], "gpt61-terra-default")
        sol = self.agents_module.MODEL_CONFIG["phase3"]
        terra = self.agents_module.MODEL_CONFIG["phase4"]
        self.assertEqual((sol.model_name, sol.reasoning), ("gpt-6.1-sol", ReasoningMode.LOW))
        self.assertEqual((terra.model_name, terra.reasoning), ("gpt-6.1-terra", ReasoningMode.MEDIUM))
        stored = self.config_manager.get_model_overrides()
        self.assertEqual(stored["phase3"], "gpt5-minimal")
        self.assertEqual(stored["phase4"], "gpt5-mini-medium")
        self.assertTrue(
            any("gpt5-minimal" in message and "uses low reasoning" in message for message in captured.output)
        )

    def test_codex_registry_includes_derived_runtime_presets(self) -> None:
        self.assertIn("codex-gpt-5.1-codex", self.agents_module.MODEL_PRESETS)
        self.assertIn("codex-gpt-5.2-codex", self.agents_module.MODEL_PRESETS)
        self.assertIn("codex-gpt-5.3-codex", self.agents_module.MODEL_PRESETS)
        self.assertIn("codex-gpt-5.4", self.agents_module.MODEL_PRESETS)

        preset = self.agents_module.MODEL_PRESETS["codex-gpt-5.3-codex"]
        self.assertEqual(preset["provider"], ModelProvider.CODEX)
        self.assertEqual(preset["config"].provider, ModelProvider.CODEX)
        self.assertEqual(preset["config"].model_name, "gpt-5.3-codex")

    def test_codex_presets_are_gated_by_runtime_availability(self) -> None:
        unavailable = self.model_config.get_available_presets_for_phase(
            "phase3",
            provider_availability={
                "anthropic": False,
                "claude_code": False,
                "openai": False,
                "codex": False,
                "deepseek": False,
                "gemini": False,
                "xai": False,
            },
        )
        unavailable_keys = {preset.key for preset in unavailable}
        self.assertIn(self.agents_module.MODEL_PRESET_DEFAULTS["phase3"], unavailable_keys)
        self.assertNotIn("codex-gpt-5.3-codex", unavailable_keys)

        available = self.model_config.get_available_presets_for_phase(
            "phase3",
            provider_availability={
                "anthropic": False,
                "claude_code": False,
                "openai": False,
                "codex": True,
                "deepseek": False,
                "gemini": False,
                "xai": False,
            },
        )
        available_keys = {preset.key for preset in available}
        self.assertIn("codex-gpt-5.3-codex", available_keys)

    def test_claude_code_registry_includes_derived_runtime_presets(self) -> None:
        self.assertIn("claude-code-sonnet-4.6", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-code-sonnet-4.6-reasoning-high", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-code-opus-4.6-reasoning-max", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-code-opus-4.7-reasoning-xhigh", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-code-opus-4.8-reasoning-max", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-code-haiku", self.agents_module.MODEL_PRESETS)

        base_preset = self.agents_module.MODEL_PRESETS["claude-sonnet-4.6"]
        preset = self.agents_module.MODEL_PRESETS["claude-code-sonnet-4.6"]
        self.assertEqual(preset["provider"], ModelProvider.CLAUDE_CODE)
        self.assertEqual(preset["config"].provider, ModelProvider.CLAUDE_CODE)
        self.assertEqual(preset["config"].model_name, "claude-sonnet-4-6")
        self.assertEqual(base_preset["config"].estimator_family, "anthropic_api")
        self.assertEqual(preset["config"].estimator_family, "tiktoken")
        self.assertEqual(
            self.agents_module.MODEL_PRESETS["claude-code-sonnet-4.6-reasoning-high"]["config"].estimator_family,
            "tiktoken",
        )

    def test_claude_code_registry_includes_moving_aliases_and_claude5_pins(self) -> None:
        alias_models = {
            "claude-code-default": CLAUDE_CODE_RUNTIME_DEFAULT_MODEL,
            "claude-code-best": "best",
            "claude-code-sonnet": "sonnet",
            "claude-code-opus": "opus",
            "claude-code-fable": "fable",
            "claude-code-haiku-alias": "haiku",
        }
        for preset_key, model_name in alias_models.items():
            preset = self.agents_module.MODEL_PRESETS[preset_key]
            self.assertEqual(preset["provider"], ModelProvider.CLAUDE_CODE)
            self.assertEqual(preset["config"].model_name, model_name)
            self.assertIsNone(preset["config"].max_input_tokens)
            self.assertIn("Moving", preset["label"])

        sonnet_keys = {
            "claude-code-sonnet-5",
            "claude-code-sonnet-5-reasoning-low",
            "claude-code-sonnet-5-reasoning-medium",
            "claude-code-sonnet-5-reasoning-high",
            "claude-code-sonnet-5-reasoning-xhigh",
            "claude-code-sonnet-5-reasoning-max",
        }
        fable_keys = {
            "claude-code-fable-5-reasoning-low",
            "claude-code-fable-5-reasoning-medium",
            "claude-code-fable-5-reasoning-high",
            "claude-code-fable-5-reasoning-xhigh",
            "claude-code-fable-5-reasoning-max",
        }
        self.assertTrue(sonnet_keys.issubset(self.agents_module.MODEL_PRESETS))
        self.assertTrue(fable_keys.issubset(self.agents_module.MODEL_PRESETS))
        for key, model_name, effort in (
            ("claude-code-fable-5.1", "claude-fable-5-1", "high"),
            ("claude-code-opus-5.5", "claude-opus-5-5", "medium"),
            ("claude-code-sonnet-5.5", "claude-sonnet-5-5", "high"),
            ("claude-code-haiku-5.5", "claude-haiku-5-5", "medium"),
        ):
            preset = self.agents_module.MODEL_PRESETS[key]
            self.assertEqual(preset["config"].provider, ModelProvider.CLAUDE_CODE)
            self.assertEqual(preset["config"].model_name, model_name)
            self.assertEqual(preset["config"].anthropic_effort, effort)
            self.assertEqual(preset["config"].max_input_tokens, 872_000)
        self.assertIn("30-day retention", self.agents_module.MODEL_PRESETS["claude-code-fable-5.1"]["label"])
        self.assertFalse(
            any(
                key.startswith("claude-code-fable-5") and "non-reasoning" in key
                for key in self.agents_module.MODEL_PRESETS
            )
        )

    def test_claude_code_presets_are_gated_by_runtime_availability(self) -> None:
        unavailable = self.model_config.get_available_presets_for_phase(
            "phase3",
            provider_availability={
                "anthropic": False,
                "claude_code": False,
                "openai": False,
                "codex": False,
                "deepseek": False,
                "gemini": False,
                "xai": False,
            },
        )
        unavailable_keys = {preset.key for preset in unavailable}
        self.assertNotIn("claude-code-sonnet-4.6", unavailable_keys)

        available = self.model_config.get_available_presets_for_phase(
            "phase3",
            provider_availability={
                "anthropic": False,
                "claude_code": True,
                "openai": False,
                "codex": False,
                "deepseek": False,
                "gemini": False,
                "xai": False,
            },
        )
        available_keys = {preset.key for preset in available}
        self.assertIn("claude-code-sonnet-4.6", available_keys)

    def test_anthropic_registry_includes_claude_sonnet_46_presets(self) -> None:
        self.assertIn("claude-sonnet-4.6", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-sonnet-4.6-reasoning-high", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-sonnet-4.6-reasoning-medium", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-sonnet-4.6-reasoning-low", self.agents_module.MODEL_PRESETS)

    def test_anthropic_registry_includes_current_and_pinned_opus_presets(self) -> None:
        self.assertIn("claude-opus-4.7", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-opus-4.7-reasoning-xhigh", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-opus-4.8", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-opus-4.8-reasoning-max", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-opus-5", self.agents_module.MODEL_PRESETS)
        self.assertIn("claude-opus-5-reasoning-max", self.agents_module.MODEL_PRESETS)
        self.assertNotIn("claude-code-opus-5", self.agents_module.MODEL_PRESETS)

    def test_anthropic_registry_includes_claude5_presets_without_fable_disabled(self) -> None:
        sonnet_keys = {
            "claude-sonnet-5",
            "claude-sonnet-5-reasoning-low",
            "claude-sonnet-5-reasoning-medium",
            "claude-sonnet-5-reasoning-high",
            "claude-sonnet-5-reasoning-xhigh",
            "claude-sonnet-5-reasoning-max",
        }
        fable_keys = {
            "claude-fable-5-reasoning-low",
            "claude-fable-5-reasoning-medium",
            "claude-fable-5-reasoning-high",
            "claude-fable-5-reasoning-xhigh",
            "claude-fable-5-reasoning-max",
        }

        self.assertTrue(sonnet_keys.issubset(self.agents_module.MODEL_PRESETS))
        self.assertTrue(fable_keys.issubset(self.agents_module.MODEL_PRESETS))
        self.assertFalse(
            any(
                key.startswith("claude-fable-5") and "non-reasoning" in key
                for key in self.agents_module.MODEL_PRESETS
            )
        )

    def test_generic_opus_presets_use_opus5_semantics(self) -> None:
        basic = self.agents_module.MODEL_PRESETS["claude-opus"]["config"]
        reasoning = self.agents_module.MODEL_PRESETS["claude-opus-reasoning"]["config"]

        self.assertEqual(basic.model_name, "claude-opus-5")
        self.assertEqual(basic.reasoning, ReasoningMode.DISABLED)
        self.assertEqual(reasoning.model_name, "claude-opus-5")
        self.assertEqual(reasoning.reasoning, ReasoningMode.DYNAMIC)

    def test_xai_registry_includes_new_grok41_fast_presets(self) -> None:
        self.assertIn("grok-4-1-fast-reasoning", self.agents_module.MODEL_PRESETS)
        self.assertIn("grok-4-1-fast-non-reasoning", self.agents_module.MODEL_PRESETS)

    def test_xai_registry_preserves_grok43_and_legacy_build_keys(self) -> None:
        self.assertIn("grok-4.3", self.agents_module.MODEL_PRESETS)
        self.assertIn("grok-4.3-reasoning-medium", self.agents_module.MODEL_PRESETS)
        self.assertIn("grok-4.3-non-reasoning", self.agents_module.MODEL_PRESETS)
        self.assertIn("grok-build-0.1", self.agents_module.MODEL_PRESETS)
        self.assertEqual(self.agents_module.MODEL_PRESETS["grok-4.3"]["config"].model_name, "grok-4.3")
        self.assertEqual(
            self.agents_module.MODEL_PRESETS["grok-4.3-reasoning-medium"]["config"].reasoning,
            ReasoningMode.MEDIUM,
        )
        self.assertEqual(
            self.agents_module.MODEL_PRESETS["grok-4.3-non-reasoning"]["config"].reasoning,
            ReasoningMode.DISABLED,
        )
        self.assertEqual(
            self.agents_module.MODEL_PRESETS["grok-build-0.1"]["config"].model_name,
            "grok-build-0.1",
        )

    def test_xai_registry_includes_grok47_and_fallback_presets(self) -> None:
        grok47_keys = {
            "grok-4.7": ReasoningMode.HIGH,
            "grok-4.7-reasoning-medium": ReasoningMode.MEDIUM,
            "grok-4.7-reasoning-low": ReasoningMode.LOW,
            "grok-4.7-reasoning-xhigh": ReasoningMode.XHIGH,
        }
        self.assertTrue(grok47_keys.keys() <= self.agents_module.MODEL_PRESETS.keys())
        for key, effort in grok47_keys.items():
            preset = self.agents_module.MODEL_PRESETS[key]
            self.assertEqual(preset["config"].model_name, "grok-4.7")
            self.assertEqual(preset["config"].reasoning, effort)
            self.assertEqual(preset["config"].max_input_tokens, 500_000)
        self.assertIn("Recommended", self.agents_module.MODEL_PRESETS["grok-4.7"]["label"])

        grok46_keys = {
            "grok-4.6",
            "grok-4.6-reasoning-medium",
            "grok-4.6-reasoning-low",
            "grok-4.6-reasoning-xhigh",
        }
        self.assertTrue(grok46_keys.issubset(self.agents_module.MODEL_PRESETS))
        self.assertEqual(
            self.agents_module.MODEL_PRESETS["grok-4.6"]["config"].max_input_tokens,
            500_000,
        )
        self.assertIn("Fallback", self.agents_module.MODEL_PRESETS["grok-4.6"]["label"])

        grok45_keys = {
            "grok-4.5",
            "grok-4.5-reasoning-medium",
            "grok-4.5-reasoning-low",
        }
        self.assertTrue(grok45_keys.issubset(self.agents_module.MODEL_PRESETS))
        self.assertIn("Fallback", self.agents_module.MODEL_PRESETS["grok-4.5"]["label"])
        self.assertEqual(
            self.agents_module.MODEL_PRESETS["grok-4.5"]["config"].reasoning,
            ReasoningMode.HIGH,
        )
        self.assertEqual(
            self.agents_module.MODEL_PRESETS["grok-4.5"]["config"].max_input_tokens,
            500_000,
        )

        reasoning = self.agents_module.MODEL_PRESETS["grok-4.20-reasoning"]
        non_reasoning = self.agents_module.MODEL_PRESETS["grok-4.20-non-reasoning"]
        self.assertEqual(reasoning["config"].model_name, "grok-4.20-0309-reasoning")
        self.assertEqual(non_reasoning["config"].model_name, "grok-4.20-0309-non-reasoning")
        self.assertEqual(reasoning["config"].max_input_tokens, 1_000_000)
        self.assertEqual(non_reasoning["config"].max_input_tokens, 1_000_000)
        self.assertIn("Pinned 0309", reasoning["label"])
        self.assertIn("Pinned 0309", non_reasoning["label"])
        self.assertNotIn("grok-4.20-multi-agent", self.agents_module.MODEL_PRESETS)

    def test_gemini_registry_includes_current_gemini3_presets(self) -> None:
        current_flash_keys = {
            "gemini-3.7-flash",
            "gemini-3.7-flash-reasoning-low",
            "gemini-3.7-flash-reasoning-high",
            "gemini-3.6-flash",
            "gemini-3.6-flash-reasoning-minimal",
            "gemini-3.6-flash-reasoning-low",
            "gemini-3.6-flash-reasoning-high",
            "gemini-3.5-flash-lite",
            "gemini-3.5-flash-lite-reasoning-low",
            "gemini-3.5-flash-lite-reasoning-medium",
            "gemini-3.5-flash-lite-reasoning-high",
        }
        self.assertTrue(current_flash_keys.issubset(self.agents_module.MODEL_PRESETS))
        self.assertIn("gemini-3.5-flash", self.agents_module.MODEL_PRESETS)
        self.assertIn("gemini-3-flash-preview", self.agents_module.MODEL_PRESETS)
        self.assertIn("gemini-3.1-flash-lite", self.agents_module.MODEL_PRESETS)
        self.assertIn("gemini-3.1-flash-lite-preview", self.agents_module.MODEL_PRESETS)
        self.assertIn("gemini-3.1-pro-preview", self.agents_module.MODEL_PRESETS)
        self.assertIn("gemini-3-pro-preview", self.agents_module.MODEL_PRESETS)

        gemini35 = self.agents_module.MODEL_PRESETS["gemini-3.5-flash"]
        self.assertEqual(gemini35["config"].model_name, "gemini-3.5-flash")
        self.assertEqual(gemini35["config"].reasoning, ReasoningMode.MEDIUM)

    def test_gemini_retired_preview_labels_disclose_redirects(self) -> None:
        retired_pro = self.agents_module.MODEL_PRESETS["gemini-3-pro-preview"]
        retired_lite = self.agents_module.MODEL_PRESETS["gemini-3.1-flash-lite-preview"]
        self.assertIn("Retired", retired_pro["label"])
        self.assertIn("redirected", retired_pro["description"])
        self.assertIn("Retired", retired_lite["label"])
        self.assertIn("redirected", retired_lite["description"])
