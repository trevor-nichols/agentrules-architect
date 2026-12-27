import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner


class ExecPlanCLITests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.runner = CliRunner()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_init_creates_only_the_guides_and_empty_registry_in_cwd(self) -> None:
        from agentrules import cli

        with self.runner.isolated_filesystem(temp_dir=self.root):
            result = self.runner.invoke(cli.app, ["execplan", "init"])
            self.assertEqual(result.exit_code, 0, msg=result.output)
            expected = {
                ".exec_plans/PLANS.md",
                ".exec_plans/templates/MILESTONE_TEMPLATE.md",
                ".exec_plans/registry.json",
            }
            self.assertEqual({p.as_posix() for p in Path(".").rglob("*") if p.is_file()}, expected)
            for path in expected:
                self.assertIn(f"Created {path}", result.output)
            self.assertIn("# Execution Plans (ExecPlans)", Path(".exec_plans/PLANS.md").read_text(encoding="utf-8"))
            guide = Path(".exec_plans/templates/MILESTONE_TEMPLATE.md")
            self.assertIn("# Milestone Template", guide.read_text(encoding="utf-8"))
            self.assertIn(".exec_plans/active/", guide.read_text(encoding="utf-8"))
            self.assertFalse(Path(".agent").exists())
            registry = Path(".exec_plans/registry.json")
            self.assertEqual(json.loads(registry.read_text(encoding="utf-8")), {"schema_version": 1, "plans": []})

    def test_init_ignores_unrelated_agent_directory_and_preserves_current_files(self) -> None:
        from agentrules import cli

        note = self.root / ".agent/notes.md"
        note.parent.mkdir()
        note.write_bytes(b"Unrelated")
        args = ["execplan", "init", "--root", str(self.root)]
        first = self.runner.invoke(cli.app, args)
        self.assertEqual(first.exit_code, 0, msg=first.output)
        self.assertEqual(list(note.parent.iterdir()), [note])
        self.assertEqual(note.read_bytes(), b"Unrelated")
        workspace = self.root / ".exec_plans"
        guides = [workspace / "PLANS.md", workspace / "templates/MILESTONE_TEMPLATE.md"]
        registry = workspace / "registry.json"
        for file in [*guides, registry]:
            file.write_bytes(b"Custom file")
        again = self.runner.invoke(cli.app, args)
        self.assertEqual(again.exit_code, 0, msg=again.output)
        self.assertEqual(again.output.count("already exists"), 3)
        for file in [*guides, registry]:
            self.assertEqual(file.read_bytes(), b"Custom file")

    def test_init_preserves_legacy_files_and_reports_skips_on_rerun(self) -> None:
        from agentrules import cli

        args = ["execplan", "init", "--root", str(self.root)]
        registry = self.root / ".agent/exec_plans/registry.json"
        registry.parent.mkdir(parents=True)
        registry.write_bytes(b'{"custom": true}')
        plans = self.root / ".agent/PLANS.md"
        plans.write_bytes(b"Custom guidance")
        result = self.runner.invoke(cli.app, args)
        self.assertEqual(result.exit_code, 0, msg=result.output)
        self.assertIn("Skipped .agent/PLANS.md (already exists)", result.output)
        self.assertIn("Skipped .agent/exec_plans/registry.json (already exists)", result.output)
        self.assertIn("Created .agent/templates/MILESTONE_TEMPLATE.md", result.output)
        self.assertIn("agentrules execplan migrate", result.output)

        milestone = self.root / ".agent/templates/MILESTONE_TEMPLATE.md"
        self.assertIn(".agent/exec_plans/active/", milestone.read_text(encoding="utf-8"))
        milestone.write_bytes(b"Custom milestone")
        rerun = self.runner.invoke(cli.app, args)
        self.assertEqual(rerun.exit_code, 0, msg=rerun.output)
        self.assertEqual(rerun.output.count("already exists"), 3)
        self.assertEqual(registry.read_bytes(), b'{"custom": true}')
        self.assertEqual(plans.read_bytes(), b"Custom guidance")
        self.assertEqual(milestone.read_bytes(), b"Custom milestone")
        self.assertFalse((self.root / ".exec_plans").exists())

    def test_init_completes_legacy_workspace_then_follows_explicit_migration(self) -> None:
        from agentrules import cli

        root = ["--root", str(self.root)]
        legacy = self.root / ".agent"
        plans_dir = legacy / "exec_plans"
        plans_dir.mkdir(parents=True)
        created = self.runner.invoke(cli.app, ["execplan", "new", "Legacy Work", "--no-update-registry", *root])
        self.assertEqual(created.exit_code, 0, msg=created.output)
        result = self.runner.invoke(cli.app, ["execplan", "init", *root])
        self.assertEqual(result.exit_code, 0, msg=result.output)
        self.assertIn("agentrules execplan migrate", result.output)
        self.assertFalse((self.root / ".exec_plans").exists())
        guide = (legacy / "PLANS.md").read_text(encoding="utf-8")
        self.assertIn(".agent/templates/MILESTONE_TEMPLATE.md", guide)
        self.assertIn(".agent/exec_plans/registry.json", guide)
        self.assertNotIn(".exec_plans/", guide)
        registry = json.loads((plans_dir / "registry.json").read_bytes())
        self.assertTrue(registry["plans"][0]["path"].startswith(".agent/exec_plans/active/"))

        migrated = self.runner.invoke(cli.app, ["execplan", "migrate", *root])
        self.assertEqual(migrated.exit_code, 0, msg=migrated.output)
        rerun = self.runner.invoke(cli.app, ["execplan", "init", *root])
        self.assertEqual(rerun.exit_code, 0, msg=rerun.output)
        self.assertEqual(rerun.output.count("Skipped .exec_plans/"), 3)
        self.assertFalse(legacy.exists())
        check = self.runner.invoke(cli.app, ["scaffold", "sync", "--check", *root])
        self.assertEqual(check.exit_code, 0, msg=check.output)

    def test_init_rejects_both_layouts_before_writing(self) -> None:
        from agentrules import cli

        legacy = self.root / ".agent/PLANS.md"
        legacy.parent.mkdir()
        legacy.write_bytes(b"Keep me")
        current = self.root / ".exec_plans"
        current.mkdir()
        result = self.runner.invoke(cli.app, ["execplan", "init", "--root", str(self.root)])
        self.assertEqual(result.exit_code, 2, msg=result.output)
        self.assertIn("agentrules execplan migrate", result.output)
        self.assertNotIn("--execplans-dir", result.output)
        self.assertEqual(set(self.root.rglob("*")), {legacy.parent, legacy, current})
        self.assertEqual(legacy.read_bytes(), b"Keep me")

    def test_init_indexes_existing_plans_when_registry_is_missing(self) -> None:
        from agentrules import cli

        root = ["--root", str(self.root)]
        created = self.runner.invoke(cli.app, ["execplan", "new", "Offline Plan", "--no-update-registry", *root])
        self.assertEqual(created.exit_code, 0, msg=created.output)
        result = self.runner.invoke(cli.app, ["execplan", "init", *root])
        self.assertEqual(result.exit_code, 0, msg=result.output)
        registry = self.root / ".exec_plans/registry.json"
        payload = json.loads(registry.read_text(encoding="utf-8"))
        self.assertEqual([plan["title"] for plan in payload["plans"]], ["Offline Plan"])

    def test_init_reports_invalid_plans_before_writing_files(self) -> None:
        from agentrules import cli

        plan = self.root / ".exec_plans/active/bad/EP-20260207-001_bad.md"
        plan.parent.mkdir(parents=True)
        plan.write_text("---\nid: EP-20260207-001\n---\n", encoding="utf-8")
        result = self.runner.invoke(cli.app, ["execplan", "init", "--root", str(self.root)])
        self.assertEqual(result.exit_code, 2, msg=result.output)
        self.assertIn(plan.name, result.output)
        self.assertIn("Missing required", result.output)
        self.assertEqual([p for p in self.root.rglob("*") if p.is_file()], [plan])

    def test_init_rejects_missing_root_and_conflicting_paths(self) -> None:
        from agentrules import cli

        missing = self.root / "missing"
        result = self.runner.invoke(cli.app, ["execplan", "init", "--root", str(missing)])
        self.assertEqual(result.exit_code, 2, msg=result.output)
        self.assertFalse(missing.exists())

        registry = self.root / ".exec_plans/registry.json"
        registry.mkdir(parents=True)
        result = self.runner.invoke(cli.app, ["execplan", "init", "--root", str(self.root)])
        self.assertEqual(result.exit_code, 2, msg=result.output)
        self.assertIn("registry.json", result.output)
        self.assertFalse((self.root / ".exec_plans/PLANS.md").exists())

    def test_init_rejects_symlinked_paths_including_dangling_links(self) -> None:
        from agentrules import cli

        for relative in (
            ".exec_plans",
            ".exec_plans/registry.json",
            ".exec_plans/PLANS.md",
            ".agent/exec_plans",
            ".agent/exec_plans/registry.json",
            ".agent/PLANS.md",
        ):
            with self.subTest(relative=relative), tempfile.TemporaryDirectory(dir=self.root) as directory:
                link = Path(directory) / relative
                link.parent.mkdir(parents=True, exist_ok=True)
                is_directory = link.name in {"exec_plans", ".exec_plans"}
                target = self.root if is_directory else self.root / "missing"
                try:
                    link.symlink_to(target, target_is_directory=is_directory)
                except OSError as error:
                    self.skipTest(f"Symlinks unavailable on this platform: {error}")
                result = self.runner.invoke(cli.app, ["execplan", "init", "--root", directory])
                self.assertEqual(result.exit_code, 2, msg=result.output)
                self.assertIn("Symlink", result.output)
                self.assertTrue(link.is_symlink())
                self.assertFalse((self.root / "registry.json").exists())

    def test_new_creates_execplan_and_registry_by_default(self) -> None:
        from agentrules import cli

        result = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "new",
                "Auth Refresh",
                "--root",
                str(self.root),
                "--date",
                "20260207",
            ],
        )

        self.assertEqual(result.exit_code, 0, msg=result.output)

        plan_path = (
            self.root
            / ".exec_plans"
            / "active"
            / "auth-refresh"
            / "EP-20260207-001_auth-refresh.md"
        )
        self.assertTrue(plan_path.exists())

        registry_path = self.root / ".exec_plans" / "registry.json"
        self.assertTrue(registry_path.exists())
        payload = json.loads(registry_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["plans"][0]["id"], "EP-20260207-001")

    def test_new_keeps_using_legacy_workspace_and_suggests_migration(self) -> None:
        from agentrules import cli

        legacy_execplans_dir = self.root / ".agent" / "exec_plans"
        legacy_execplans_dir.mkdir(parents=True)

        result = self.runner.invoke(
            cli.app,
            ["execplan", "new", "Legacy Plan", "--root", str(self.root), "--date", "20260207"],
        )

        self.assertEqual(result.exit_code, 0, msg=result.output)
        self.assertIn("Run `agentrules execplan migrate`", " ".join(result.output.split()))
        self.assertTrue(
            (legacy_execplans_dir / "active" / "legacy-plan" / "EP-20260207-001_legacy-plan.md").exists()
        )
        self.assertTrue((legacy_execplans_dir / "registry.json").exists())
        self.assertFalse((self.root / ".exec_plans").exists())

    def test_commands_exit_when_current_and_legacy_workspaces_both_exist(self) -> None:
        from agentrules import cli

        (self.root / ".exec_plans").mkdir()
        (self.root / ".agent" / "exec_plans").mkdir(parents=True)

        result = self.runner.invoke(cli.app, ["execplan", "list", "--root", str(self.root)])

        self.assertEqual(result.exit_code, 2, msg=result.output)
        self.assertIn("Run `agentrules execplan migrate`", " ".join(result.output.split()))

    def test_migrate_moves_legacy_workspace_and_second_run_is_noop(self) -> None:
        from agentrules import cli

        (self.root / ".agent" / "exec_plans").mkdir(parents=True)
        created = self.runner.invoke(
            cli.app,
            ["execplan", "new", "Old Plan", "--root", str(self.root), "--date", "20261101"],
        )
        self.assertEqual(created.exit_code, 0, msg=created.output)

        migrated = self.runner.invoke(cli.app, ["execplan", "migrate", "--root", str(self.root)])

        self.assertEqual(migrated.exit_code, 0, msg=migrated.output)
        migrated_output = " ".join(migrated.output.split())
        self.assertIn("Moved .agent/exec_plans/active -> .exec_plans/active", migrated_output)
        self.assertIn("Updated registry: .exec_plans/registry.json", migrated_output)
        self.assertIn("Migration complete.", migrated_output)

        listed = self.runner.invoke(cli.app, ["execplan", "list", "--root", str(self.root), "--path"])
        self.assertEqual(listed.exit_code, 0, msg=listed.output)
        self.assertIn("-> .exec_plans/active/old-plan/EP-20261101-001_old-plan.md", listed.output)
        self.assertNotIn("agentrules execplan migrate", " ".join(listed.output.split()))

        rerun = self.runner.invoke(cli.app, ["execplan", "migrate", "--root", str(self.root)])
        self.assertEqual(rerun.exit_code, 0, msg=rerun.output)
        self.assertIn("Nothing to migrate.", rerun.output)

    def test_migrate_exit_codes_for_refusal_and_registry_errors(self) -> None:
        from agentrules import cli

        def colliding_guides(root: Path) -> None:
            (root / ".agent").mkdir()
            (root / ".agent" / "PLANS.md").write_text("legacy guide\n", encoding="utf-8")
            (root / ".exec_plans").mkdir()
            (root / ".exec_plans" / "PLANS.md").write_text("current guide\n", encoding="utf-8")

        def invalid_legacy_plan(root: Path) -> None:
            plan_dir = root / ".agent" / "exec_plans" / "active" / "broken"
            plan_dir.mkdir(parents=True)
            (plan_dir / "EP-20261101-001_broken.md").write_text("no front matter\n", encoding="utf-8")
            (root / ".agent" / "exec_plans" / "registry.json").write_text(
                '{"schema_version": 1, "plans": []}\n', encoding="utf-8"
            )

        cases = (
            ("destination exists", colliding_guides, 2, ".exec_plans/PLANS.md already exists"),
            ("registry rebuild errors", invalid_legacy_plan, 1, "Registry rebuild failed."),
        )
        for label, arrange, expected_exit_code, expected_message in cases:
            with self.subTest(label), tempfile.TemporaryDirectory() as tmpdir:
                root = Path(tmpdir)
                arrange(root)

                result = self.runner.invoke(cli.app, ["execplan", "migrate", "--root", str(root)])

                self.assertEqual(result.exit_code, expected_exit_code, msg=result.output)
                self.assertIn(expected_message, " ".join(result.output.split()))

    def test_new_supports_no_update_registry(self) -> None:
        from agentrules import cli

        result = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "new",
                "Offline Plan",
                "--root",
                str(self.root),
                "--date",
                "20260207",
                "--no-update-registry",
            ],
        )

        self.assertEqual(result.exit_code, 0, msg=result.output)
        registry_path = self.root / ".exec_plans" / "registry.json"
        self.assertFalse(registry_path.exists())

    def test_new_returns_non_zero_when_registry_update_fails(self) -> None:
        from agentrules import cli

        bad_path = self.root / ".exec_plans" / "bad" / "EP-20260207-001_bad.md"
        bad_path.parent.mkdir(parents=True, exist_ok=True)
        bad_path.write_text("---\nid: EP-20260207-001\n---\n", encoding="utf-8")

        result = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "new",
                "Good Plan",
                "--root",
                str(self.root),
                "--date",
                "20260207",
            ],
        )

        self.assertEqual(result.exit_code, 1, msg=result.output)
        created = (
            self.root
            / ".exec_plans"
            / "active"
            / "good-plan"
            / "EP-20260207-002_good-plan.md"
        )
        self.assertTrue(created.exists())

    def test_new_handles_filesystem_oserror(self) -> None:
        from agentrules import cli

        with patch(
            "agentrules.cli.commands.execplan.create_execplan",
            side_effect=PermissionError("permission denied"),
        ):
            result = self.runner.invoke(
                cli.app,
                [
                    "execplan",
                    "new",
                    "Permission Test",
                    "--root",
                    str(self.root),
                    "--date",
                    "20260207",
                ],
            )

        self.assertEqual(result.exit_code, 2, msg=result.output)
        self.assertIn("filesystem error", result.output.lower())

    def test_complete_moves_execplan_directory_and_updates_registry(self) -> None:
        from agentrules import cli

        create_result = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "new",
                "Frontend Architecture Refactor",
                "--root",
                str(self.root),
                "--date",
                "20260207",
            ],
        )
        self.assertEqual(create_result.exit_code, 0, msg=create_result.output)

        source_root = self.root / ".exec_plans" / "active" / "frontend-architecture-refactor"
        source_plan = source_root / "EP-20260207-001_frontend-architecture-refactor.md"
        self.assertTrue(source_plan.exists())

        complete_result = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "complete",
                "EP-20260207-001",
                "--root",
                str(self.root),
                "--date",
                "20260212",
            ],
        )
        self.assertEqual(complete_result.exit_code, 0, msg=complete_result.output)
        self.assertIn("Active ExecPlans: none", complete_result.output)
        self.assertFalse(source_root.exists())

        completed_root = (
            self.root
            / ".exec_plans"
            / "complete"
            / "2026"
            / "02"
            / "12"
            / "EP-20260207-001_frontend-architecture-refactor"
        )
        completed_plan = completed_root / "EP-20260207-001_frontend-architecture-refactor.md"
        self.assertTrue(completed_plan.exists())
        content = completed_plan.read_text(encoding="utf-8")
        self.assertIn("status: done", content)
        self.assertIn("updated: '2026-02-12'", content)

        registry_path = self.root / ".exec_plans" / "registry.json"
        payload = json.loads(registry_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["plans"][0]["id"], "EP-20260207-001")
        self.assertIn("complete/2026/02/12/", payload["plans"][0]["path"])

    def test_complete_rejects_already_completed_execplan(self) -> None:
        from agentrules import cli

        create_result = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "new",
                "Complete Once",
                "--root",
                str(self.root),
                "--date",
                "20260207",
                "--no-update-registry",
            ],
        )
        self.assertEqual(create_result.exit_code, 0, msg=create_result.output)

        first_complete = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "complete",
                "EP-20260207-001",
                "--root",
                str(self.root),
                "--date",
                "20260212",
                "--no-update-registry",
            ],
        )
        self.assertEqual(first_complete.exit_code, 0, msg=first_complete.output)
        completed_root = (
            self.root
            / ".exec_plans"
            / "complete"
            / "2026"
            / "02"
            / "12"
            / "EP-20260207-001_complete-once"
        )
        self.assertTrue(completed_root.exists())
        self.assertTrue((completed_root / "EP-20260207-001_complete-once.md").exists())

        second_complete = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "complete",
                "EP-20260207-001",
                "--root",
                str(self.root),
                "--date",
                "20260212",
                "--no-update-registry",
            ],
        )
        self.assertNotEqual(second_complete.exit_code, 0)
        self.assertIn("already completed", second_complete.output.lower())

    def test_archive_execplan_command_is_removed(self) -> None:
        from agentrules import cli

        result = self.runner.invoke(cli.app, ["execplan", "archive", "EP-20260207-001"])

        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("no such command", result.output.lower())

    def test_complete_prints_remaining_active_execplan_count(self) -> None:
        from agentrules import cli

        first_create = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "new",
                "First Plan",
                "--root",
                str(self.root),
                "--date",
                "20260207",
                "--no-update-registry",
            ],
        )
        self.assertEqual(first_create.exit_code, 0, msg=first_create.output)

        second_create = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "new",
                "Second Plan",
                "--root",
                str(self.root),
                "--date",
                "20260208",
                "--no-update-registry",
            ],
        )
        self.assertEqual(second_create.exit_code, 0, msg=second_create.output)

        complete_result = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "complete",
                "EP-20260207-001",
                "--root",
                str(self.root),
                "--date",
                "20260212",
                "--no-update-registry",
            ],
        )

        self.assertEqual(complete_result.exit_code, 0, msg=complete_result.output)
        self.assertIn("Active ExecPlans: 1", complete_result.output)

    def test_list_execplans_prints_compact_progress(self) -> None:
        from agentrules import cli

        first_create = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "new",
                "Checkout Improvements",
                "--root",
                str(self.root),
                "--date",
                "20260207",
                "--no-update-registry",
            ],
        )
        self.assertEqual(first_create.exit_code, 0, msg=first_create.output)

        second_create = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "new",
                "Search Improvements",
                "--root",
                str(self.root),
                "--date",
                "20260208",
                "--no-update-registry",
            ],
        )
        self.assertEqual(second_create.exit_code, 0, msg=second_create.output)

        create_milestone = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "milestone",
                "new",
                "EP-20260207-001",
                "Wire checkout endpoint",
                "--root",
                str(self.root),
            ],
        )
        self.assertEqual(create_milestone.exit_code, 0, msg=create_milestone.output)

        complete_milestone = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "milestone",
                "complete",
                "EP-20260207-001",
                "--ms",
                "1",
                "--root",
                str(self.root),
            ],
        )
        self.assertEqual(complete_milestone.exit_code, 0, msg=complete_milestone.output)

        listed = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "list",
                "--root",
                str(self.root),
            ],
        )
        self.assertEqual(listed.exit_code, 0, msg=listed.output)
        self.assertIn("Active ExecPlans: 2 (milestones 1/1 completed)", listed.output)
        self.assertIn("EP-20260207-001 [planned] Checkout Improvements (milestones 1/1 completed)", listed.output)
        self.assertIn("EP-20260208-001 [planned] Search Improvements (milestones none)", listed.output)
        self.assertNotIn("-> .exec_plans", listed.output)

    def test_list_execplans_with_path_includes_plan_path(self) -> None:
        from agentrules import cli

        created = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "new",
                "Path Visibility",
                "--root",
                str(self.root),
                "--date",
                "20260207",
                "--no-update-registry",
            ],
        )
        self.assertEqual(created.exit_code, 0, msg=created.output)

        listed = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "list",
                "--root",
                str(self.root),
                "--path",
            ],
        )
        self.assertEqual(listed.exit_code, 0, msg=listed.output)
        self.assertIn("-> .exec_plans/active/path-visibility/EP-20260207-001_path-visibility.md", listed.output)

    def test_complete_rejects_when_active_milestones_exist(self) -> None:
        from typer import BadParameter

        from agentrules import cli

        create_result = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "new",
                "Complete Guard Rail",
                "--root",
                str(self.root),
                "--date",
                "20260207",
                "--no-update-registry",
            ],
        )
        self.assertEqual(create_result.exit_code, 0, msg=create_result.output)

        active_milestone = (
            self.root
            / ".exec_plans"
            / "active"
            / "complete-guard-rail"
            / "milestones"
            / "active"
            / "MS001_blocking.md"
        )
        active_milestone.parent.mkdir(parents=True, exist_ok=True)
        active_milestone.write_text(
            (
                "---\n"
                "id: EP-20260207-001/MS001\n"
                "execplan_id: EP-20260207-001\n"
                'title: "Blocking"\n'
                "status: active\n"
                "domain: backend\n"
                'owner: "@codex"\n'
                "created: 2026-02-07\n"
                "updated: 2026-02-07\n"
                "---\n\n"
                "# Blocking\n"
            ),
            encoding="utf-8",
        )

        complete_result = self.runner.invoke(
            cli.app,
            [
                "execplan",
                "complete",
                "EP-20260207-001",
                "--root",
                str(self.root),
                "--date",
                "20260212",
                "--no-update-registry",
            ],
            # Inspect the CLI error before Rich wraps the path to the terminal width.
            standalone_mode=False,
        )

        self.assertNotEqual(complete_result.exit_code, 0)
        self.assertIsInstance(complete_result.exception, BadParameter)
        message = str(complete_result.exception)
        self.assertIn("active milestones still exist", message.lower())
        self.assertIn(str(active_milestone.resolve()), message)
        self.assertTrue(active_milestone.is_file())


if __name__ == "__main__":
    unittest.main()
