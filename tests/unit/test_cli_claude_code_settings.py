from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from agentrules.cli.services.claude_code_runtime import ClaudeCodeRuntimeDiagnostics
from agentrules.cli.services.configuration import ClaudeCodeRuntimeState
from agentrules.cli.ui.settings import claude_code as claude_code_settings
from agentrules.cli.ui.settings.claude_code import build_runtime_guidance
from agentrules.cli.ui.settings.models import _filter_claude_code_presets_for_runtime
from agentrules.core.configuration import ConfigManager, model_presets
from agentrules.core.configuration.repository import TomlConfigRepository
from agentrules.core.configuration.services.claude_code import ClaudeCodeVersion, ClaudeCodeVersionProbe


def _build_config_manager(tmp_path: Path, env: dict[str, str] | None = None) -> ConfigManager:
    return ConfigManager(
        repository=TomlConfigRepository(tmp_path / "config.toml"),
        environ=env or {},
    )


def test_claude_code_runtime_state_exposes_config_and_availability(tmp_path: Path, monkeypatch) -> None:
    from agentrules.cli.services import configuration

    manager = _build_config_manager(tmp_path)
    monkeypatch.setattr(manager, "is_claude_code_available", lambda: True)
    manager.set_claude_code_cli_path(sys.executable)
    monkeypatch.setattr(configuration, "CONFIG_MANAGER", manager)

    state = configuration.get_claude_code_runtime_state()

    assert state.cli_path == sys.executable
    assert state.auth_strategy == "oauth"
    assert state.sanitize_api_key_env is True
    assert state.executable_path == str(Path(sys.executable).resolve())
    assert state.is_available is True


def test_claude_code_runtime_refresh_invalidates_cached_version(monkeypatch) -> None:
    state = ClaudeCodeRuntimeState(
        cli_path=None,
        auth_strategy="oauth",
        sanitize_api_key_env=True,
        executable_path="/usr/local/bin/claude",
        is_available=True,
    )
    diagnostics = ClaudeCodeRuntimeDiagnostics(
        cli_path=None,
        executable_path="/usr/local/bin/claude",
        sdk_available=True,
        auth_strategy="oauth",
        sanitize_api_key_env=True,
        oauth_token_present=True,
        api_key_env_present_after_sanitization=False,
        version="2.1.197",
    )
    selections = iter(("__REFRESH__", "__BACK__"))
    refresh_mock = Mock()

    monkeypatch.setattr(
        claude_code_settings.questionary,
        "select",
        lambda *_args, **_kwargs: SimpleNamespace(ask=lambda: next(selections)),
    )
    monkeypatch.setattr(
        claude_code_settings.configuration,
        "get_claude_code_runtime_state",
        lambda: state,
    )
    monkeypatch.setattr(
        claude_code_settings.claude_code_runtime,
        "get_claude_code_runtime_diagnostics",
        lambda: diagnostics,
    )
    monkeypatch.setattr(
        claude_code_settings.claude_code_runtime,
        "clear_claude_code_runtime_version_probe_cache",
        refresh_mock,
    )

    claude_code_settings.configure_claude_code_runtime(Mock(console=Mock()))

    refresh_mock.assert_called_once_with()


def test_claude_code_runtime_state_uses_sdk_default_when_path_is_unset(
    tmp_path: Path,
    monkeypatch,
) -> None:
    from agentrules.cli.services import configuration

    manager = _build_config_manager(tmp_path)
    monkeypatch.setattr(manager, "is_claude_code_available", lambda: True)
    monkeypatch.setattr(manager, "is_claude_agent_sdk_available", lambda: True)
    monkeypatch.setattr(manager, "resolve_claude_code_executable", lambda: "/resolved/sdk/claude")
    monkeypatch.setattr(configuration, "CONFIG_MANAGER", manager)

    state = configuration.get_claude_code_runtime_state()

    assert state.cli_path is None
    assert state.executable_path == "/resolved/sdk/claude"
    assert state.is_available is True


def test_claude_code_diagnostics_use_sanitized_child_environment(tmp_path: Path, monkeypatch) -> None:
    from agentrules.cli.services.claude_code_runtime import get_claude_code_runtime_diagnostics

    manager = _build_config_manager(
        tmp_path,
        env={
            "ANTHROPIC_API_KEY": "api-key",
            "ANTHROPIC_AUTH_TOKEN": "auth-token",
            "CLAUDE_CODE_OAUTH_TOKEN": "oauth-token",
            "PATH": os.environ.get("PATH", ""),
        },
    )
    manager.set_claude_code_cli_path(sys.executable)
    monkeypatch.setattr(manager, "is_claude_agent_sdk_available", lambda: True)

    diagnostics = get_claude_code_runtime_diagnostics(config_manager=manager)

    assert diagnostics.executable_path == str(Path(sys.executable).resolve())
    assert diagnostics.executable_source == "configured"
    assert diagnostics.sdk_available is True
    assert diagnostics.is_available is True
    assert diagnostics.oauth_token_present is True
    assert diagnostics.api_key_env_present_after_sanitization is False
    assert diagnostics.version is not None


def test_claude_code_diagnostics_report_missing_executable(tmp_path: Path, monkeypatch) -> None:
    from agentrules.cli.services.claude_code_runtime import get_claude_code_runtime_diagnostics

    manager = _build_config_manager(tmp_path)
    manager.set_claude_code_cli_path(str(tmp_path / "missing-claude"))
    monkeypatch.setattr(manager, "is_claude_agent_sdk_available", lambda: True)

    diagnostics = get_claude_code_runtime_diagnostics(config_manager=manager)

    assert diagnostics.executable_path is None
    assert diagnostics.is_available is False
    assert "could not be resolved" in (diagnostics.runtime_error or "")


def test_claude_code_diagnostics_validate_sdk_default_executable(
    tmp_path: Path,
    monkeypatch,
) -> None:
    from agentrules.cli.services.claude_code_runtime import get_claude_code_runtime_diagnostics

    manager = _build_config_manager(
        tmp_path,
        env={"CLAUDE_CODE_OAUTH_TOKEN": "oauth-token"},
    )
    monkeypatch.setattr(manager, "is_claude_agent_sdk_available", lambda: True)
    monkeypatch.setattr(manager, "resolve_claude_code_executable", lambda: None)

    diagnostics = get_claude_code_runtime_diagnostics(config_manager=manager)

    assert diagnostics.cli_path is None
    assert diagnostics.executable_path is None
    assert diagnostics.sdk_available is True
    assert diagnostics.is_available is False
    assert "SDK default runtime" in (diagnostics.runtime_error or "")
    assert diagnostics.version is None


def test_claude_code_diagnostics_treat_resolved_sdk_default_as_available(
    tmp_path: Path,
    monkeypatch,
) -> None:
    from agentrules.cli.services.claude_code_runtime import get_claude_code_runtime_diagnostics

    manager = _build_config_manager(
        tmp_path,
        env={"CLAUDE_CODE_OAUTH_TOKEN": "oauth-token"},
    )
    monkeypatch.setattr(manager, "is_claude_agent_sdk_available", lambda: True)
    monkeypatch.setattr(manager, "resolve_claude_code_executable", lambda: sys.executable)

    diagnostics = get_claude_code_runtime_diagnostics(config_manager=manager)

    assert diagnostics.cli_path is None
    assert diagnostics.executable_path == sys.executable
    assert diagnostics.sdk_available is True
    assert diagnostics.is_available is True
    assert diagnostics.runtime_error is None
    assert diagnostics.version


def test_claude_code_diagnostics_report_missing_sdk(tmp_path: Path, monkeypatch) -> None:
    from agentrules.cli.services.claude_code_runtime import get_claude_code_runtime_diagnostics

    manager = _build_config_manager(tmp_path)
    monkeypatch.setattr(manager, "is_claude_agent_sdk_available", lambda: False)

    diagnostics = get_claude_code_runtime_diagnostics(config_manager=manager)

    assert diagnostics.sdk_available is False
    assert diagnostics.is_available is False
    assert "SDK package" in (diagnostics.runtime_error or "")


@pytest.mark.parametrize(
    ("patch_version", "unavailable"),
    [
        (None, ("claude-fable-5-2: needs 2.1.321+; runtime version is unverified",)),
        (320, ("claude-fable-5-2: needs 2.1.321+; resolved runtime is 2.1.320",)),
        (321, ()),
    ],
)
def test_claude_code_diagnostics_explain_version_gated_models(
    tmp_path: Path, monkeypatch, patch_version: int | None, unavailable: tuple[str, ...],
) -> None:
    from agentrules.cli.services.claude_code_runtime import get_claude_code_runtime_diagnostics

    manager = _build_config_manager(tmp_path)
    manager.set_claude_code_cli_path(sys.executable)
    monkeypatch.setattr(manager, "is_claude_agent_sdk_available", lambda: True)
    version = ClaudeCodeVersion(2, 1, patch_version) if patch_version is not None else None
    monkeypatch.setattr(
        manager,
        "get_claude_code_runtime_version_probe",
        lambda **_kwargs: ClaudeCodeVersionProbe(version=version),
    )

    diagnostics = get_claude_code_runtime_diagnostics(config_manager=manager)

    assert diagnostics.version == (str(version) if version is not None else None)
    fable_reasons = tuple(reason for reason in diagnostics.unavailable_model_reasons if reason.startswith("claude-fable-5-2:"))
    assert fable_reasons == unavailable


def test_claude_code_model_picker_filters_opus48_when_runtime_is_too_old(tmp_path: Path, monkeypatch) -> None:
    from agentrules.cli.services import configuration

    manager = _build_config_manager(tmp_path)
    monkeypatch.setattr(manager, "get_claude_code_runtime_version", lambda: ClaudeCodeVersion(2, 1, 128))
    monkeypatch.setattr(configuration, "CONFIG_MANAGER", manager)

    presets = [
        model_presets.get_preset_info("claude-code-sonnet-4.6"),
        model_presets.get_preset_info("claude-code-opus-4.7"),
        model_presets.get_preset_info("claude-code-opus-4.8"),
    ]
    filtered = _filter_claude_code_presets_for_runtime(
        [preset for preset in presets if preset is not None], preserved_key=None
    )

    filtered_keys = {preset.key for preset in filtered}
    assert "claude-code-sonnet-4.6" in filtered_keys
    assert "claude-code-opus-4.7" in filtered_keys
    assert "claude-code-opus-4.8" not in filtered_keys


def test_claude_code_model_picker_preserves_current_unsupported_selection(tmp_path: Path, monkeypatch) -> None:
    from agentrules.cli.services import configuration

    manager = _build_config_manager(tmp_path)
    monkeypatch.setattr(manager, "get_claude_code_runtime_version", lambda: ClaudeCodeVersion(2, 1, 128))
    monkeypatch.setattr(configuration, "CONFIG_MANAGER", manager)

    preset = model_presets.get_preset_info("claude-code-opus-4.8")
    assert preset is not None

    filtered = _filter_claude_code_presets_for_runtime([preset], preserved_key="claude-code-opus-4.8")

    assert [entry.key for entry in filtered] == ["claude-code-opus-4.8"]
    assert "needs 2.1.154+" in filtered[0].label


def test_claude_code_model_picker_fails_closed_when_runtime_version_is_unknown(
    tmp_path: Path,
    monkeypatch,
) -> None:
    from agentrules.cli.services import configuration

    manager = _build_config_manager(tmp_path)
    monkeypatch.setattr(manager, "get_claude_code_runtime_version", lambda: None)
    monkeypatch.setattr(configuration, "CONFIG_MANAGER", manager)

    presets = [
        model_presets.get_preset_info("claude-code-sonnet-4.6"),
        model_presets.get_preset_info("claude-code-fable"),
        model_presets.get_preset_info("claude-code-sonnet-5"),
    ]
    available = _filter_claude_code_presets_for_runtime(
        [preset for preset in presets if preset is not None],
        preserved_key=None,
    )

    assert {preset.key for preset in available} == {"claude-code-sonnet-4.6"}

    preserved = _filter_claude_code_presets_for_runtime(
        [preset for preset in presets if preset is not None],
        preserved_key="claude-code-sonnet-5",
    )
    preserved_sonnet = next(preset for preset in preserved if preset.key == "claude-code-sonnet-5")
    assert "runtime version unverified; needs 2.1.197+" in preserved_sonnet.label


def test_claude_code_runtime_guidance_explains_oauth_and_api_key_sanitization() -> None:
    state = ClaudeCodeRuntimeState(
        cli_path=None,
        auth_strategy="oauth",
        sanitize_api_key_env=True,
        executable_path=None,
        is_available=True,
    )
    diagnostics = ClaudeCodeRuntimeDiagnostics(
        cli_path=None,
        executable_path=None,
        sdk_available=True,
        auth_strategy="oauth",
        sanitize_api_key_env=True,
        oauth_token_present=False,
        api_key_env_present_after_sanitization=False,
        version="1.0.0",
    )

    guidance = build_runtime_guidance(state, diagnostics)

    assert any("SDK default runtime" in note for note in guidance)
    assert any("claude auth login" in note for note in guidance)
    assert any("claude setup-token" in note for note in guidance)
    assert any("CLAUDE_CODE_OAUTH_TOKEN" in note for note in guidance)
    assert any("Anthropic API-key environment variables are stripped" in note for note in guidance)
    assert any("choose a Claude Code preset" in note for note in guidance)


def test_claude_code_runtime_guidance_warns_when_sanitization_disabled() -> None:
    state = ClaudeCodeRuntimeState(
        cli_path="claude",
        auth_strategy="oauth",
        sanitize_api_key_env=False,
        executable_path="/usr/local/bin/claude",
        is_available=True,
    )
    diagnostics = ClaudeCodeRuntimeDiagnostics(
        cli_path="claude",
        executable_path="/usr/local/bin/claude",
        sdk_available=True,
        auth_strategy="oauth",
        sanitize_api_key_env=False,
        oauth_token_present=True,
        api_key_env_present_after_sanitization=True,
        version="1.0.0",
    )

    guidance = build_runtime_guidance(state, diagnostics)

    assert any("API-key precedence" in note for note in guidance)
