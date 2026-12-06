import logging
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import chdir
from importlib import reload
from pathlib import Path
from unittest.mock import patch

from agentrules.core.configuration.repository import TomlConfigRepository
from agentrules.core.configuration.services.claude_code import (
    ClaudeCodeVersion,
    clear_claude_code_version_probe_cache,
    minimum_claude_code_version_for_model,
    parse_claude_code_version,
    probe_claude_code_executable_version,
)


class ConfigServiceTestCase(unittest.TestCase):
    def setUp(self) -> None:
        clear_claude_code_version_probe_cache()
        self.temp_dir = tempfile.TemporaryDirectory()
        os.environ["AGENTRULES_CONFIG_DIR"] = self.temp_dir.name
        self._codex_home_backup = os.environ.pop("CODEX_HOME", None)

        import agentrules.core.configuration as configuration_package
        import agentrules.core.configuration.constants as configuration_constants
        import agentrules.core.configuration.manager as configuration_manager_module
        import agentrules.core.configuration.repository as configuration_repository

        reload(configuration_constants)
        reload(configuration_repository)
        reload(configuration_manager_module)
        reload(configuration_package)
        configuration_package.get_config_manager.cache_clear()

        self.configuration = configuration_package
        self.config_manager = configuration_package.get_config_manager()
        self._env_backup = {}
        for env_var in self.configuration.PROVIDER_ENV_MAP.values():
            self._env_backup[env_var] = os.environ.pop(env_var, None)
        self._verbosity_backup = os.environ.pop(self.configuration.VERBOSITY_ENV_VAR, None)
        self._rules_filename_backup = os.environ.pop(self.configuration.RULES_FILENAME_ENV_VAR, None)
        self._offline_backup = os.environ.pop("OFFLINE", None)

    def tearDown(self) -> None:
        clear_claude_code_version_probe_cache()
        self.temp_dir.cleanup()
        self.configuration.get_config_manager.cache_clear()
        os.environ.pop("AGENTRULES_CONFIG_DIR", None)
        for env_var, value in self._env_backup.items():
            if value is None:
                os.environ.pop(env_var, None)
            else:
                os.environ[env_var] = value
        if self._verbosity_backup is None:
            os.environ.pop(self.configuration.VERBOSITY_ENV_VAR, None)
        else:
            os.environ[self.configuration.VERBOSITY_ENV_VAR] = self._verbosity_backup
        if self._rules_filename_backup is None:
            os.environ.pop(self.configuration.RULES_FILENAME_ENV_VAR, None)
        else:
            os.environ[self.configuration.RULES_FILENAME_ENV_VAR] = self._rules_filename_backup
        if self._codex_home_backup is None:
            os.environ.pop(self.configuration.CODEX_HOME_ENV_VAR, None)
        else:
            os.environ[self.configuration.CODEX_HOME_ENV_VAR] = self._codex_home_backup
        if self._offline_backup is None:
            os.environ.pop("OFFLINE", None)
        else:
            os.environ["OFFLINE"] = self._offline_backup

    def test_set_provider_key_persists_and_sets_env(self) -> None:
        self.config_manager.set_provider_key("openai", "test-key-123")
        config = self.config_manager.load()

        self.assertIn("openai", config.providers)
        self.assertEqual(config.providers["openai"].api_key, "test-key-123")
        self.assertEqual(os.environ.get("OPENAI_API_KEY"), "test-key-123")

    def test_get_current_provider_keys_masks_missing(self) -> None:
        keys = self.config_manager.get_current_provider_keys()
        self.assertIsInstance(keys, dict)
        self.assertIn("openai", keys)
        self.assertIsNone(keys.get("openai"))

    def test_codex_runtime_config_persists_and_serializes_dedicated_section(self) -> None:
        self.config_manager.set_codex_cli_path("/usr/local/bin/codex")
        self.config_manager.set_codex_managed_home("~/agentrules-codex-home")

        config = self.config_manager.load()
        self.assertEqual(config.codex.cli_path, "/usr/local/bin/codex")
        self.assertEqual(config.codex.home_strategy, "managed")
        self.assertEqual(config.codex.managed_home, "~/agentrules-codex-home")
        self.assertEqual(
            os.environ.get(self.configuration.CODEX_HOME_ENV_VAR),
            os.path.expanduser("~/agentrules-codex-home"),
        )

        persisted = self.configuration.CONFIG_FILE.read_text(encoding="utf-8")
        self.assertIn("[codex]", persisted)
        self.assertIn('cli_path = "/usr/local/bin/codex"', persisted)
        self.assertIn('managed_home = "~/agentrules-codex-home"', persisted)

    def test_codex_effective_home_defaults_to_managed_config_dir(self) -> None:
        expected = str(self.configuration.CONFIG_DIR / self.configuration.DEFAULT_CODEX_HOME_DIRNAME)
        self.assertEqual(self.config_manager.get_effective_codex_home(), expected)
        self.config_manager.apply_config_to_environment()
        self.assertEqual(os.environ.get(self.configuration.CODEX_HOME_ENV_VAR), expected)

    def test_codex_inherit_home_uses_existing_environment_value(self) -> None:
        inherited_home = str(Path(self.temp_dir.name) / "existing-codex-home")
        os.environ[self.configuration.CODEX_HOME_ENV_VAR] = inherited_home

        self.config_manager.set_codex_home_strategy("inherit")

        self.assertEqual(self.config_manager.get_effective_codex_home(), inherited_home)
        self.config_manager.apply_config_to_environment()
        self.assertEqual(os.environ.get(self.configuration.CODEX_HOME_ENV_VAR), inherited_home)

    def test_codex_inherit_home_restores_original_value_after_managed_override(self) -> None:
        inherited_home = str(Path(self.temp_dir.name) / "existing-codex-home")
        managed_home = str(Path(self.temp_dir.name) / "managed-codex-home")
        env = {self.configuration.CODEX_HOME_ENV_VAR: inherited_home}
        repository = TomlConfigRepository(Path(self.temp_dir.name) / "isolated-config.toml")
        manager = self.configuration.ConfigManager(repository=repository, environ=env)

        manager.set_codex_cli_path(sys.executable)
        manager.set_codex_managed_home(managed_home)
        self.assertEqual(env.get(self.configuration.CODEX_HOME_ENV_VAR), managed_home)
        self.assertEqual(manager.get_effective_codex_home(), managed_home)

        manager.set_codex_home_strategy("inherit")

        self.assertEqual(manager.get_effective_codex_home(), inherited_home)
        self.assertEqual(env.get(self.configuration.CODEX_HOME_ENV_VAR), inherited_home)

        launch = manager.build_codex_launch_config(cwd=self.temp_dir.name)
        self.assertEqual(launch.codex_home, inherited_home)

    def test_codex_inherit_home_allows_unset_environment_value(self) -> None:
        self.config_manager.set_codex_home_strategy("inherit")

        self.assertIsNone(self.config_manager.get_effective_codex_home())
        self.config_manager.apply_config_to_environment()
        self.assertIsNone(os.environ.get(self.configuration.CODEX_HOME_ENV_VAR))

    def test_codex_availability_uses_resolved_executable(self) -> None:
        self.config_manager.set_codex_cli_path(sys.executable)
        self.assertTrue(self.config_manager.is_codex_available())
        availability = self.config_manager.get_provider_availability()
        self.assertTrue(availability["codex"])

    def test_claude_code_runtime_config_persists_dedicated_section(self) -> None:
        self.config_manager.set_claude_code_cli_path("/usr/local/bin/claude")
        self.config_manager.set_claude_code_sanitize_api_key_env(False)

        config = self.config_manager.load()
        self.assertEqual(config.claude_code.cli_path, "/usr/local/bin/claude")
        self.assertEqual(config.claude_code.auth_strategy, "oauth")
        self.assertFalse(config.claude_code.sanitize_api_key_env)

        persisted = self.configuration.CONFIG_FILE.read_text(encoding="utf-8")
        self.assertIn("[claude_code]", persisted)
        self.assertIn('cli_path = "/usr/local/bin/claude"', persisted)
        self.assertIn("sanitize_api_key_env = false", persisted)

    def test_claude_code_defaults_do_not_persist_dedicated_section(self) -> None:
        config = self.config_manager.get_claude_code_config()

        self.assertIsNone(config.cli_path)
        self.assertFalse(self.configuration.CONFIG_FILE.exists())

    def test_config_save_updates_target_of_relative_symlink(self) -> None:
        path = self.configuration.CONFIG_FILE
        target = path.parent / "dotfiles" / "agentrules.toml"
        target.parent.mkdir()
        target.write_text('[claude_code]\ncli_path = "claude"\n', encoding="utf-8")
        link_destination = target.relative_to(path.parent)
        path.symlink_to(link_destination)

        self.config_manager.set_claude_code_sanitize_api_key_env(False)

        self.assertEqual(path.readlink(), link_destination)
        saved = TomlConfigRepository(target).load().claude_code
        self.assertEqual(saved.cli_path, "claude")
        self.assertFalse(saved.sanitize_api_key_env)

    def test_failed_config_replace_preserves_existing_settings(self) -> None:
        self.config_manager.set_claude_code_cli_path("/usr/local/bin/claude")
        path = self.configuration.CONFIG_FILE
        original = path.read_bytes()

        with (
            patch("agentrules.core.utils.file_creation.atomic_write.os.replace", side_effect=OSError("write failed")),
            self.assertRaisesRegex(OSError, "write failed"),
        ):
            self.config_manager.set_claude_code_sanitize_api_key_env(False)

        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.config_manager.get_claude_code_config().cli_path, "/usr/local/bin/claude")

    def test_claude_code_runtime_guardrail_config_persists_non_defaults(self) -> None:
        config = self.config_manager.load()
        config.claude_code = self.configuration.ClaudeCodeConfig(
            cli_path=sys.executable,
            max_turns=4,
            request_timeout_seconds=12.5,
            max_budget_usd=0.75,
        )
        self.config_manager.save(config)

        loaded = self.config_manager.get_claude_code_config()

        self.assertEqual(loaded.max_turns, 4)
        self.assertEqual(loaded.request_timeout_seconds, 12.5)
        self.assertEqual(loaded.max_budget_usd, 0.75)
        persisted = self.configuration.CONFIG_FILE.read_text(encoding="utf-8")
        self.assertIn("max_turns = 4", persisted)
        self.assertIn("request_timeout_seconds = 12.5", persisted)
        self.assertIn("max_budget_usd = 0.75", persisted)

    def test_claude_code_runtime_guardrail_config_normalizes_invalid_values(self) -> None:
        self.configuration.CONFIG_FILE.write_text(
            "\n".join(
                [
                    "[claude_code]",
                    'cli_path = "claude"',
                    "max_turns = 0",
                    "request_timeout_seconds = -1",
                    "max_budget_usd = 0",
                ]
            ),
            encoding="utf-8",
        )

        config = self.config_manager.get_claude_code_config()

        self.assertEqual(config.cli_path, "claude")
        self.assertEqual(config.max_turns, 12)
        self.assertEqual(config.request_timeout_seconds, 300.0)
        self.assertIsNone(config.max_budget_usd)

    def test_claude_code_sdk_default_requires_resolved_executable(self) -> None:
        config = self.config_manager.get_claude_code_config()

        with (
            patch(
                "agentrules.core.configuration.services.claude_code.is_claude_agent_sdk_available",
                return_value=True,
            ),
            patch(
                "agentrules.core.configuration.services.claude_code._resolve_sdk_default_executable",
                return_value=None,
            ),
        ):
            resolved = self.config_manager.resolve_claude_code_executable()
            availability = self.config_manager.get_provider_availability()

        self.assertIsNone(config.cli_path)
        self.assertIsNone(resolved)
        self.assertFalse(availability["claude_code"])

    def test_claude_code_sdk_default_is_available_when_executable_resolves(self) -> None:
        with (
            patch(
                "agentrules.core.configuration.services.claude_code.is_claude_agent_sdk_available",
                return_value=True,
            ),
            patch(
                "agentrules.core.configuration.services.claude_code._resolve_sdk_default_executable",
                return_value=sys.executable,
            ),
        ):
            self.assertEqual(self.config_manager.resolve_claude_code_executable(), sys.executable)
            self.assertTrue(self.config_manager.is_claude_code_available())
            availability = self.config_manager.get_provider_availability()

        self.assertTrue(availability["claude_code"])

    def test_claude_code_sdk_default_is_unavailable_when_sdk_is_missing(self) -> None:
        with patch(
            "agentrules.core.configuration.services.claude_code.is_claude_agent_sdk_available",
            return_value=False,
        ):
            self.assertFalse(self.config_manager.is_claude_code_available())
            availability = self.config_manager.get_provider_availability()

        self.assertFalse(availability["claude_code"])

    def test_parse_claude_code_version_extracts_semver_from_cli_output(self) -> None:
        self.assertEqual(parse_claude_code_version("2.1.156 (Claude Code)"), ClaudeCodeVersion(2, 1, 156))
        self.assertEqual(
            parse_claude_code_version("Claude Code version 2.1.111\nCommit: abc123"),
            ClaudeCodeVersion(2, 1, 111),
        )
        self.assertIsNone(parse_claude_code_version("Claude Code"))

    def test_claude_code_model_support_checks_resolved_runtime_version(self) -> None:
        with (
            patch(
                "agentrules.core.configuration.services.claude_code.is_claude_agent_sdk_available",
                return_value=True,
            ),
            patch(
                "agentrules.core.configuration.services.claude_code.resolve_claude_code_executable",
                return_value="/usr/local/bin/claude",
            ),
            patch(
                "agentrules.core.configuration.services.claude_code._probe_claude_code_executable_version",
                return_value=ClaudeCodeVersion(2, 1, 128),
            ),
        ):
            self.assertTrue(self.config_manager.is_claude_code_model_supported("claude-opus-4-7"))
            self.assertFalse(self.config_manager.is_claude_code_model_supported("claude-opus-4-8"))

    def test_claude_code_model_minimums_distinguish_aliases_and_full_ids(self) -> None:
        for model_name, expected in (
            ("claude-fable-5-1", ClaudeCodeVersion(2, 1, 257)),
            ("claude-opus-5-5", ClaudeCodeVersion(2, 1, 280)),
            ("claude-sonnet-5-5", ClaudeCodeVersion(2, 1, 284)),
            ("claude-haiku-5-5", ClaudeCodeVersion(2, 1, 293)),
        ):
            self.assertEqual(minimum_claude_code_version_for_model(model_name), expected)
            self.assertEqual(minimum_claude_code_version_for_model(f"{model_name}-20261023"), expected)

        self.assertEqual(
            minimum_claude_code_version_for_model("claude-fable-5"),
            ClaudeCodeVersion(2, 1, 170),
        )
        self.assertEqual(
            minimum_claude_code_version_for_model("claude-sonnet-5"),
            ClaudeCodeVersion(2, 1, 197),
        )
        self.assertEqual(
            minimum_claude_code_version_for_model("claude-opus-5"),
            ClaudeCodeVersion(2, 1, 219),
        )
        self.assertEqual(
            minimum_claude_code_version_for_model("fable"),
            ClaudeCodeVersion(2, 1, 170),
        )
        self.assertIsNone(minimum_claude_code_version_for_model("best"))
        self.assertIsNone(minimum_claude_code_version_for_model("sonnet"))
        self.assertIsNone(minimum_claude_code_version_for_model("opus"))
        self.assertIsNone(minimum_claude_code_version_for_model("haiku"))

    def test_claude_code_model_support_fails_closed_for_unknown_version(self) -> None:
        with (
            patch(
                "agentrules.core.configuration.services.claude_code.resolve_claude_code_executable",
                return_value="/usr/local/bin/claude",
            ),
            patch(
                "agentrules.core.configuration.services.claude_code._probe_claude_code_executable_version",
                return_value=None,
            ),
        ):
            self.assertFalse(self.config_manager.is_claude_code_model_supported("claude-sonnet-5"))
            error = self.config_manager.claude_code_model_support_error("claude-sonnet-5")

        self.assertIn("could not be verified", error or "")

    def test_claude_code_version_probe_reports_timeout_distinctly(self) -> None:
        with patch(
            "agentrules.core.configuration.services.claude_code.subprocess.run",
            side_effect=subprocess.TimeoutExpired(cmd="claude --version", timeout=0.1),
        ):
            probe = probe_claude_code_executable_version("/tmp/timeout-claude", 0.1)

        self.assertIsNone(probe.version)
        self.assertEqual(probe.error_code, "timeout")
        self.assertIn("0.1 seconds", probe.error_message or "")

    def test_claude_code_version_probe_retries_after_transient_failure(self) -> None:
        completed = subprocess.CompletedProcess(
            args=["/tmp/claude", "--version"],
            returncode=0,
            stdout="2.1.197",
            stderr="",
        )
        with patch(
            "agentrules.core.configuration.services.claude_code.subprocess.run",
            side_effect=[
                subprocess.TimeoutExpired(cmd="claude --version", timeout=0.1),
                completed,
            ],
        ) as run_mock:
            first_probe = probe_claude_code_executable_version("/tmp/claude", 0.1)
            second_probe = probe_claude_code_executable_version("/tmp/claude", 0.1)

        self.assertEqual(first_probe.error_code, "timeout")
        self.assertEqual(second_probe.version, ClaudeCodeVersion(2, 1, 197))
        self.assertEqual(run_mock.call_count, 2)

    def test_claude_code_version_probe_rechecks_changed_executable(self) -> None:
        executable = Path(self.temp_dir.name) / "claude"
        executable.write_text("first", encoding="utf-8")
        with patch(
            "agentrules.core.configuration.services.claude_code.subprocess.run",
            side_effect=[
                subprocess.CompletedProcess(
                    args=[str(executable), "--version"],
                    returncode=0,
                    stdout="2.1.170",
                    stderr="",
                ),
                subprocess.CompletedProcess(
                    args=[str(executable), "--version"],
                    returncode=0,
                    stdout="2.1.197",
                    stderr="",
                ),
            ],
        ) as run_mock:
            first_probe = probe_claude_code_executable_version(str(executable))
            executable.write_text("second-version", encoding="utf-8")
            second_probe = probe_claude_code_executable_version(str(executable))

        self.assertEqual(first_probe.version, ClaudeCodeVersion(2, 1, 170))
        self.assertEqual(second_probe.version, ClaudeCodeVersion(2, 1, 197))
        self.assertEqual(run_mock.call_count, 2)

    def test_clear_claude_code_version_probe_cache_forces_refresh(self) -> None:
        completed_probes = [
            subprocess.CompletedProcess(
                args=["/tmp/claude", "--version"],
                returncode=0,
                stdout=version,
                stderr="",
            )
            for version in ("2.1.170", "2.1.197")
        ]
        with patch(
            "agentrules.core.configuration.services.claude_code.subprocess.run",
            side_effect=completed_probes,
        ) as run_mock:
            first_probe = probe_claude_code_executable_version("/tmp/claude")
            cached_probe = probe_claude_code_executable_version("/tmp/claude")
            clear_claude_code_version_probe_cache()
            refreshed_probe = probe_claude_code_executable_version("/tmp/claude")

        self.assertEqual(first_probe.version, ClaudeCodeVersion(2, 1, 170))
        self.assertEqual(cached_probe.version, ClaudeCodeVersion(2, 1, 170))
        self.assertEqual(refreshed_probe.version, ClaudeCodeVersion(2, 1, 197))
        self.assertEqual(run_mock.call_count, 2)

    def test_claude_code_version_probe_reports_parse_failure_distinctly(self) -> None:
        with patch(
            "agentrules.core.configuration.services.claude_code.subprocess.run",
            return_value=subprocess.CompletedProcess(
                args=["/tmp/unparseable-claude", "--version"],
                returncode=0,
                stdout="Claude Code development build",
                stderr="",
            ),
        ):
            probe = probe_claude_code_executable_version("/tmp/unparseable-claude")

        self.assertIsNone(probe.version)
        self.assertEqual(probe.error_code, "parse")
        self.assertIn("did not contain a semantic version", probe.error_message or "")

    def test_claude_code_runtime_version_probe_uses_sanitized_environment(self) -> None:
        self.config_manager.set_claude_code_cli_path(sys.executable)
        completed = subprocess.CompletedProcess(
            args=[sys.executable, "--version"],
            returncode=0,
            stdout="2.1.197",
            stderr="",
        )
        with (
            patch.dict(
                os.environ,
                {
                    "ANTHROPIC_API_KEY": "api-key",
                    "ANTHROPIC_AUTH_TOKEN": "auth-token",
                    "CLAUDE_CODE_OAUTH_TOKEN": "oauth-token",
                },
                clear=True,
            ),
            patch(
                "agentrules.core.configuration.services.claude_code.subprocess.run",
                return_value=completed,
            ) as run_mock,
        ):
            probe = self.config_manager.get_claude_code_runtime_version_probe()

        self.assertIsNotNone(probe)
        self.assertEqual(probe.version if probe else None, ClaudeCodeVersion(2, 1, 197))
        child_env = run_mock.call_args.kwargs["env"]
        self.assertNotIn("ANTHROPIC_API_KEY", child_env)
        self.assertNotIn("ANTHROPIC_AUTH_TOKEN", child_env)
        self.assertEqual(child_env["CLAUDE_CODE_OAUTH_TOKEN"], "oauth-token")

    def test_unknown_provider_key_round_trips_through_config_save(self) -> None:
        self.configuration.CONFIG_FILE.write_text(
            "\n".join(
                [
                    "[providers.custom_ai]",
                    'api_key = "legacy-key"',
                ]
            ),
            encoding="utf-8",
        )

        self.config_manager.set_logging_verbosity("standard")
        config = self.config_manager.load()
        persisted = self.configuration.CONFIG_FILE.read_text(encoding="utf-8")

        self.assertIn("custom_ai", config.providers)
        self.assertEqual(config.providers["custom_ai"].api_key, "legacy-key")
        self.assertIn("[providers.custom_ai]", persisted)
        self.assertIn('api_key = "legacy-key"', persisted)

    def test_claude_code_availability_uses_resolved_executable(self) -> None:
        self.config_manager.set_claude_code_cli_path(sys.executable)

        with patch(
            "agentrules.core.configuration.services.claude_code.is_claude_agent_sdk_available",
            return_value=True,
        ):
            self.assertTrue(self.config_manager.is_claude_code_available())
            availability = self.config_manager.get_provider_availability()

        self.assertTrue(availability["claude_code"])

    def test_claude_code_relative_cli_path_resolves_to_absolute_path(self) -> None:
        executable = Path(self.temp_dir.name) / "bin" / "claude"
        executable.parent.mkdir(parents=True, exist_ok=True)
        executable.write_text("#!/bin/sh\n", encoding="utf-8")
        executable.chmod(executable.stat().st_mode | stat.S_IXUSR)

        previous_cwd = os.getcwd()
        try:
            os.chdir(self.temp_dir.name)
            self.config_manager.set_claude_code_cli_path("bin/claude")
            resolved = self.config_manager.resolve_claude_code_executable()
        finally:
            os.chdir(previous_cwd)

        self.assertEqual(resolved, str(executable.resolve()))

    def test_claude_code_command_cli_path_resolves_to_absolute_path(self) -> None:
        executable = Path(self.temp_dir.name) / "bin" / "claude"
        executable.parent.mkdir(parents=True, exist_ok=True)
        executable.write_text("#!/bin/sh\n", encoding="utf-8")
        executable.chmod(executable.stat().st_mode | stat.S_IXUSR)
        self.config_manager.set_claude_code_cli_path("claude")

        with patch.dict(os.environ, {"PATH": str(executable.parent)}):
            resolved = self.config_manager.resolve_claude_code_executable()

        self.assertEqual(resolved, str(executable.resolve()))

    def test_claude_code_windows_default_uses_native_executable_on_absolute_path(self) -> None:
        root = Path(self.temp_dir.name).resolve()
        project = root / "project"
        relative_bin = project / "relative-bin"
        cmd_shim = root / "npm" / "claude.cmd"
        native = root / "native" / "claude.exe"
        cwd_executable = project / "claude.exe"
        for candidate in (cwd_executable, relative_bin / "claude.exe", cmd_shim, native):
            candidate.parent.mkdir(parents=True, exist_ok=True)
            candidate.touch()

        path_entries = ("", ".", relative_bin.name, str(cmd_shim.parent), str(native.parent))

        with (
            chdir(project),
            patch.dict(os.environ, {"PATH": os.pathsep.join(path_entries)}),
            patch(
                "agentrules.core.configuration.services.claude_code._resolve_sdk_bundled_executable",
                return_value=None,
            ),
            patch(
                "agentrules.core.configuration.services.claude_code._running_on_windows",
                return_value=True,
            ),
            patch(
                "agentrules.core.configuration.services.claude_code.shutil.which",
                return_value=str(cwd_executable),
            ),
        ):
            resolved = self.config_manager.resolve_claude_code_executable()

        self.assertEqual(resolved, str(native.resolve()))

    def test_claude_code_default_rejects_windows_cmd_only_installation(self) -> None:
        cmd_shim = Path(self.temp_dir.name) / "npm" / "claude.cmd"
        cmd_shim.parent.mkdir(parents=True)
        cmd_shim.touch()

        with (
            patch.dict(os.environ, {"PATH": str(cmd_shim.parent)}),
            patch(
                "agentrules.core.configuration.services.claude_code._resolve_sdk_bundled_executable",
                return_value=None,
            ),
            patch(
                "agentrules.core.configuration.services.claude_code._running_on_windows",
                return_value=True,
            ),
            patch(
                "agentrules.core.configuration.services.claude_code._claude_code_default_locations",
                return_value=(),
            ),
            patch(
                "agentrules.core.configuration.services.claude_code.shutil.which",
                side_effect=lambda command: str(cmd_shim) if command == "claude" else None,
            ),
        ):
            resolved = self.config_manager.resolve_claude_code_executable()

        self.assertIsNone(resolved)

    @unittest.skipIf(os.name == "nt", "Executable-bit validation is platform-specific on Windows")
    def test_claude_code_non_executable_cli_path_is_unavailable(self) -> None:
        candidate = Path(self.temp_dir.name) / "bin" / "claude"
        candidate.parent.mkdir(parents=True, exist_ok=True)
        candidate.write_text("#!/bin/sh\n", encoding="utf-8")
        candidate.chmod(stat.S_IRUSR | stat.S_IWUSR)

        previous_cwd = os.getcwd()
        try:
            os.chdir(self.temp_dir.name)
            self.config_manager.set_claude_code_cli_path("bin/claude")
            resolved = self.config_manager.resolve_claude_code_executable()
            with patch(
                "agentrules.core.configuration.services.claude_code.is_claude_agent_sdk_available",
                return_value=True,
            ):
                is_available = self.config_manager.is_claude_code_available()
                provider_availability = self.config_manager.get_provider_availability()
        finally:
            os.chdir(previous_cwd)

        self.assertIsNone(resolved)
        self.assertFalse(is_available)
        self.assertFalse(provider_availability["claude_code"])

    def test_claude_code_environment_sanitizes_api_key_credentials_for_oauth(self) -> None:
        env = {
            "ANTHROPIC_API_KEY": "api-key",
            "ANTHROPIC_AUTH_TOKEN": "auth-token",
            self.configuration.CLAUDE_CODE_OAUTH_TOKEN_ENV_VAR: "oauth-token",
            "PATH": "/usr/bin",
        }
        repository = TomlConfigRepository(Path(self.temp_dir.name) / "isolated-config.toml")
        manager = self.configuration.ConfigManager(repository=repository, environ=env)

        child_env = manager.build_claude_code_environment()

        self.assertNotIn("ANTHROPIC_API_KEY", child_env)
        self.assertNotIn("ANTHROPIC_AUTH_TOKEN", child_env)
        self.assertEqual(child_env[self.configuration.CLAUDE_CODE_OAUTH_TOKEN_ENV_VAR], "oauth-token")
        self.assertEqual(env["ANTHROPIC_API_KEY"], "api-key")

    def test_claude_code_environment_can_preserve_api_key_credentials_when_configured(self) -> None:
        env = {
            "ANTHROPIC_API_KEY": "api-key",
            "ANTHROPIC_AUTH_TOKEN": "auth-token",
            self.configuration.CLAUDE_CODE_OAUTH_TOKEN_ENV_VAR: "oauth-token",
        }
        repository = TomlConfigRepository(Path(self.temp_dir.name) / "isolated-config.toml")
        manager = self.configuration.ConfigManager(repository=repository, environ=env)
        manager.set_claude_code_sanitize_api_key_env(False)

        child_env = manager.build_claude_code_environment()

        self.assertEqual(child_env["ANTHROPIC_API_KEY"], "api-key")
        self.assertEqual(child_env["ANTHROPIC_AUTH_TOKEN"], "auth-token")

    def test_codex_relative_cli_path_resolves_to_absolute_path(self) -> None:
        executable = Path(self.temp_dir.name) / "bin" / "codex"
        executable.parent.mkdir(parents=True, exist_ok=True)
        executable.write_text("#!/bin/sh\n", encoding="utf-8")
        executable.chmod(executable.stat().st_mode | stat.S_IXUSR)

        previous_cwd = os.getcwd()
        try:
            os.chdir(self.temp_dir.name)
            self.config_manager.set_codex_cli_path("bin/codex")
            resolved = self.config_manager.resolve_codex_executable()
        finally:
            os.chdir(previous_cwd)

        self.assertEqual(resolved, str(executable.resolve()))

    @unittest.skipIf(os.name == "nt", "Executable-bit validation is platform-specific on Windows")
    def test_codex_non_executable_cli_path_is_unavailable(self) -> None:
        candidate = Path(self.temp_dir.name) / "bin" / "codex"
        candidate.parent.mkdir(parents=True, exist_ok=True)
        candidate.write_text("#!/bin/sh\n", encoding="utf-8")
        candidate.chmod(stat.S_IRUSR | stat.S_IWUSR)

        previous_cwd = os.getcwd()
        try:
            os.chdir(self.temp_dir.name)
            self.config_manager.set_codex_cli_path("bin/codex")
            resolved = self.config_manager.resolve_codex_executable()
            is_available = self.config_manager.is_codex_available()
            provider_availability = self.config_manager.get_provider_availability()
        finally:
            os.chdir(previous_cwd)

        self.assertIsNone(resolved)
        self.assertFalse(is_available)
        self.assertFalse(provider_availability["codex"])

    def test_build_codex_launch_config_uses_resolved_executable_and_home(self) -> None:
        self.config_manager.set_codex_cli_path(sys.executable)
        self.config_manager.set_codex_managed_home("~/agentrules-codex-home")

        launch = self.config_manager.build_codex_launch_config(
            cwd=self.temp_dir.name,
            config_overrides={"developer_instructions": "Test instructions"},
        )

        self.assertEqual(launch.executable_path, str(Path(sys.executable).resolve()))
        self.assertEqual(launch.codex_home, os.path.expanduser("~/agentrules-codex-home"))
        self.assertEqual(launch.cwd, self.temp_dir.name)
        self.assertEqual(launch.config_overrides["developer_instructions"], "Test instructions")

    def test_set_phase_model_persists_override(self) -> None:
        self.config_manager.set_phase_model("phase1", "claude-sonnet-reasoning")
        cfg = self.config_manager.load()
        self.assertEqual(cfg.models["phase1"], "claude-sonnet-reasoning")
        overrides = self.config_manager.get_model_overrides()
        self.assertEqual(overrides["phase1"], "claude-sonnet-reasoning")

        self.config_manager.set_phase_model("phase1", None)
        cfg = self.config_manager.load()
        self.assertNotIn("phase1", cfg.models)

    def test_set_logging_verbosity_normalizes_and_persists(self) -> None:
        self.config_manager.set_logging_verbosity("Verbose")
        cfg = self.config_manager.load()
        self.assertEqual(cfg.verbosity, "verbose")

        self.config_manager.set_logging_verbosity(None)
        cfg = self.config_manager.load()
        self.assertIsNone(cfg.verbosity)

    def test_resolve_log_level_honors_env_override(self) -> None:
        self.config_manager.set_logging_verbosity("quiet")
        os.environ[self.configuration.VERBOSITY_ENV_VAR] = "verbose"
        level = self.config_manager.resolve_log_level()
        self.assertEqual(level, logging.DEBUG)

    def test_resolve_log_level_defaults_to_quiet(self) -> None:
        self.config_manager.set_logging_verbosity(None)
        os.environ.pop(self.configuration.VERBOSITY_ENV_VAR, None)
        level = self.config_manager.resolve_log_level()
        self.assertEqual(level, logging.WARNING)

    def test_researcher_mode_enables_when_tavily_key_added(self) -> None:
        self.assertEqual(self.config_manager.get_researcher_mode(), "off")
        self.assertFalse(self.config_manager.has_tavily_credentials())
        self.assertFalse(self.config_manager.is_researcher_enabled())

        self.config_manager.set_provider_key("tavily", "tavily-test-key")
        self.assertTrue(self.config_manager.has_tavily_credentials())
        self.assertEqual(self.config_manager.get_researcher_mode(), "on")
        self.assertTrue(self.config_manager.is_researcher_enabled())

    def test_researcher_mode_resets_when_tavily_key_removed(self) -> None:
        self.config_manager.set_phase_model("researcher", "gpt5-mini")
        self.config_manager.set_provider_key("tavily", "tavily-test-key")
        self.assertEqual(self.config_manager.get_researcher_mode(), "on")

        self.config_manager.set_provider_key("tavily", None)
        self.assertFalse(self.config_manager.has_tavily_credentials())
        self.assertEqual(self.config_manager.get_researcher_mode(), "off")
        self.assertFalse(self.config_manager.is_researcher_enabled())

    def test_researcher_mode_explicit_overrides(self) -> None:
        self.config_manager.set_phase_model("researcher", "gpt5-mini")
        self.config_manager.set_researcher_mode("off")
        self.assertEqual(self.config_manager.get_researcher_mode(), "off")
        self.assertFalse(self.config_manager.is_researcher_enabled())

        self.config_manager.set_researcher_mode("on")
        self.assertEqual(self.config_manager.get_researcher_mode(), "on")
        self.assertFalse(self.config_manager.is_researcher_enabled())

        self.config_manager.set_provider_key("tavily", "tavily-test-key")
        self.assertTrue(self.config_manager.is_researcher_enabled())

    def test_codex_researcher_enabled_without_tavily_credentials(self) -> None:
        self.config_manager.set_phase_model("researcher", "codex-gpt-5.3-codex")
        self.config_manager.set_researcher_mode("on")

        self.assertFalse(self.config_manager.has_tavily_credentials())
        self.assertEqual(self.config_manager.get_researcher_mode(), "on")
        self.assertTrue(self.config_manager.is_researcher_enabled())

    def test_removing_tavily_key_does_not_disable_codex_researcher_mode(self) -> None:
        self.config_manager.set_phase_model("researcher", "codex-gpt-5.3-codex")
        self.config_manager.set_researcher_mode("on")

        self.config_manager.set_provider_key("tavily", None)

        self.assertEqual(self.config_manager.get_researcher_mode(), "on")
        self.assertTrue(self.config_manager.is_researcher_enabled())

    def test_tree_depth_defaults_set_and_reset(self) -> None:
        self.assertEqual(self.config_manager.get_tree_max_depth(), 5)

        self.config_manager.set_tree_max_depth(7)
        self.assertEqual(self.config_manager.get_tree_max_depth(), 7)

        cfg = self.config_manager.load()
        self.assertEqual(cfg.exclusions.tree_max_depth, 7)

        self.config_manager.reset_tree_max_depth()
        self.assertEqual(self.config_manager.get_tree_max_depth(), 5)
        cfg = self.config_manager.load()
        self.assertIsNone(cfg.exclusions.tree_max_depth)

    def test_generate_agent_scaffold_preference_persists(self) -> None:
        self.assertFalse(self.config_manager.should_generate_agent_scaffold())

        self.config_manager.set_generate_agent_scaffold(True)
        cfg = self.config_manager.load()
        self.assertTrue(cfg.outputs.generate_agent_scaffold)
        self.assertTrue(self.config_manager.should_generate_agent_scaffold())

        self.config_manager.set_generate_agent_scaffold(False)
        cfg = self.config_manager.load()
        self.assertFalse(cfg.outputs.generate_agent_scaffold)
        self.assertFalse(self.config_manager.should_generate_agent_scaffold())

    def test_generate_snapshot_preference_persists(self) -> None:
        self.assertTrue(self.config_manager.should_generate_snapshot())

        self.config_manager.set_generate_snapshot(True)
        cfg = self.config_manager.load()
        self.assertTrue(cfg.outputs.generate_snapshot)
        self.assertTrue(self.config_manager.should_generate_snapshot())

        self.config_manager.set_generate_snapshot(False)
        cfg = self.config_manager.load()
        self.assertFalse(cfg.outputs.generate_snapshot)
        self.assertFalse(self.config_manager.should_generate_snapshot())

    def test_snapshot_filename_persists_and_normalizes(self) -> None:
        self.config_manager.set_snapshot_filename("SNAPSHOT.custom.md")
        self.assertEqual(self.config_manager.get_snapshot_filename(), "SNAPSHOT.custom.md")

        self.config_manager.set_snapshot_filename("nested/SNAPSHOT.md")
        self.assertEqual(self.config_manager.get_snapshot_filename(), "SNAPSHOT.md")

    def test_managed_outputs_use_root_relative_paths(self) -> None:
        self.config_manager.set_rules_filename("CLAUDE.custom.md")
        self.config_manager.set_snapshot_filename("SNAPSHOT.custom.md")
        self.config_manager.remove_exclusion_entry("directories", "phases_output")
        self.config_manager.remove_exclusion_entry("files", "CLAUDE.custom.md")
        self.config_manager.remove_exclusion_entry("files", "SNAPSHOT.custom.md")

        directories, files, _extensions = self.config_manager.get_effective_exclusions()
        managed_paths = self.config_manager.get_managed_output_relative_paths()

        self.assertNotIn("phases_output", directories)
        self.assertNotIn("CLAUDE.custom.md", files)
        self.assertNotIn("SNAPSHOT.custom.md", files)
        self.assertEqual(
            managed_paths,
            {".cursorignore", "CLAUDE.custom.md", "SNAPSHOT.custom.md", "phases_output"},
        )

    def test_rules_tree_depth_defaults_set_and_normalizes(self) -> None:
        self.assertEqual(self.config_manager.get_rules_tree_max_depth(), 3)

        self.config_manager.set_rules_tree_max_depth(6)
        self.assertEqual(self.config_manager.get_rules_tree_max_depth(), 6)
        cfg = self.config_manager.load()
        self.assertEqual(cfg.outputs.rules_tree_max_depth, 6)

        self.config_manager.set_rules_tree_max_depth(0)
        self.assertEqual(self.config_manager.get_rules_tree_max_depth(), 3)
        cfg = self.config_manager.load()
        self.assertEqual(cfg.outputs.rules_tree_max_depth, 3)

    def test_resolve_rules_filename_uses_config_by_default(self) -> None:
        self.config_manager.set_rules_filename("CLAUDE.md")
        self.assertEqual(self.config_manager.resolve_rules_filename(), "CLAUDE.md")

    def test_resolve_rules_filename_env_overrides_config(self) -> None:
        self.config_manager.set_rules_filename("AGENTS.md")
        os.environ[self.configuration.RULES_FILENAME_ENV_VAR] = "CLAUDE.md"
        self.assertEqual(self.config_manager.resolve_rules_filename(), "CLAUDE.md")

    def test_resolve_rules_filename_invalid_env_falls_back_to_config(self) -> None:
        self.config_manager.set_rules_filename("AGENTS.md")
        os.environ[self.configuration.RULES_FILENAME_ENV_VAR] = "nested/CLAUDE.md"
        self.assertEqual(self.config_manager.resolve_rules_filename(), "AGENTS.md")

    def test_resolve_rules_filename_cli_override_beats_env(self) -> None:
        os.environ[self.configuration.RULES_FILENAME_ENV_VAR] = "CLAUDE.md"
        self.assertEqual(self.config_manager.resolve_rules_filename(override="CURSOR.md"), "CURSOR.md")
