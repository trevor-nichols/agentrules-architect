"""Implementation of the `execplan` command group."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

import typer
from rich.console import Console

from agentrules.core.configuration import get_config_manager
from agentrules.core.execplan.creator import complete_execplan, create_execplan
from agentrules.core.execplan.layout import LEGACY_LAYOUT, MIGRATE_COMMAND
from agentrules.core.execplan.migration import migrate_execplan_workspace
from agentrules.core.execplan.milestones import (
    complete_execplan_milestone,
    create_execplan_milestone,
    list_execplan_milestones,
)
from agentrules.core.execplan.registry import (
    RegistryIssue,
    collect_execplan_registry,
    list_active_execplan_summaries,
    summarize_registry_activity,
)
from agentrules.core.utils.file_creation.agent_scaffold import create_agent_scaffold

from ..bootstrap import bootstrap_runtime
from ..services.execplan_paths import resolve_cli_execplan_paths

TITLE_ARGUMENT = typer.Argument(..., help="Human-readable ExecPlan title.")
EXECPLAN_ID_ARGUMENT = typer.Argument(..., help="Canonical ExecPlan ID (EP-YYYYMMDD-NNN).")
MILESTONE_TITLE_ARGUMENT = typer.Argument(..., help="Human-readable milestone title.")
ROOT_OPTION = typer.Option(
    None,
    "--root",
    help="Repository root directory. Defaults to current working directory.",
)
SLUG_OPTION = typer.Option(
    None,
    "--slug",
    help="Optional directory/file slug. Defaults to a slugified title.",
)
OWNER_OPTION = typer.Option("@codex", "--owner", help="ExecPlan owner metadata.")
KIND_OPTION = typer.Option("feature", "--kind", help="ExecPlan kind metadata.")
DOMAIN_OPTION = typer.Option("backend", "--domain", help="ExecPlan domain metadata.")
DATE_OPTION = typer.Option(
    None,
    "--date",
    metavar="YYYYMMDD",
    help="Override date token used in ExecPlan ID generation.",
)
COMPLETION_DATE_OPTION = typer.Option(
    None,
    "--date",
    metavar="YYYYMMDD",
    help="Override completion date token used in destination path and metadata update.",
)
EXECPLANS_DIR_OPTION = typer.Option(
    None,
    "--execplans-dir",
    help=(
        "Path to ExecPlans directory (relative to --root unless absolute). "
        "Defaults to .exec_plans, or legacy .agent/exec_plans when only that exists."
    ),
)
OUT_OPTION = typer.Option(
    None,
    "--out",
    help="Path to registry output (relative to --root unless absolute). Defaults to <execplans-dir>/registry.json.",
)
UPDATE_REGISTRY_OPTION = typer.Option(
    True,
    "--update-registry/--no-update-registry",
    help="Update the ExecPlans registry.json after the command completes.",
)
FAIL_ON_REGISTRY_WARN_OPTION = typer.Option(
    False,
    "--fail-on-registry-warn",
    help="Treat registry warnings as blocking when updating registry.",
)
REGISTRY_TIMESTAMP_OPTION = typer.Option(
    False,
    "--registry-timestamp",
    help="Include generated_at timestamp when refreshing registry.",
)
MILESTONE_SLUG_OPTION = typer.Option(
    None,
    "--slug",
    help="Optional milestone slug. Defaults to a slugified milestone title.",
)
MILESTONE_OWNER_OPTION = typer.Option(
    None,
    "--owner",
    help="Override milestone owner metadata. Defaults to parent ExecPlan owner.",
)
MILESTONE_DOMAIN_OPTION = typer.Option(
    None,
    "--domain",
    help="Override milestone domain metadata. Defaults to parent ExecPlan domain.",
)
MILESTONE_NEW_MS_OPTION = typer.Option(
    None,
    "--ms",
    min=1,
    max=999,
    help="Optional milestone sequence number (MS###). Defaults to automatic assignment.",
)
MILESTONE_MS_OPTION = typer.Option(
    ...,
    "--ms",
    min=1,
    max=999,
    help="Milestone sequence number (MS###) to complete.",
)
MILESTONE_INCLUDE_COMPLETED_OPTION = typer.Option(
    True,
    "--completed/--active-only",
    help="Include completed milestones in list output.",
)
PLAN_LIST_INCLUDE_PATH_OPTION = typer.Option(
    False,
    "--path/--no-path",
    help="Include ExecPlan file path in list output.",
)
MILESTONE_REMAINING_INCLUDE_PATH_OPTION = typer.Option(
    False,
    "--path/--no-path",
    help="Include milestone file path in remaining output.",
)
MIGRATE_DRY_RUN_OPTION = typer.Option(
    False,
    "--dry-run",
    help="Show the planned moves without changing any files.",
)


def _print_registry_issues(console: Console, issues: Iterable[RegistryIssue]) -> None:
    for issue in issues:
        prefix = "[yellow]WARNING[/]" if issue.severity == "warning" else "[red]ERROR[/]"
        if issue.path:
            console.print(f"{prefix} {issue.path}: {issue.message}")
        else:
            console.print(f"{prefix} {issue.message}")


def _count_active_execplans(
    *,
    root: Path,
    execplans_dir: Path,
    registry: dict[str, Any] | None = None,
) -> int:
    if registry is None:
        collected = collect_execplan_registry(root=root, execplans_dir=execplans_dir)
        registry = collected.registry
    summary = summarize_registry_activity(
        registry=registry,
        root=root,
        execplans_dir=execplans_dir,
    )
    return summary.active_execplans


def _format_milestone_progress(*, active_milestones: int, total_milestones: int) -> str:
    if total_milestones <= 0:
        return "milestones none"
    completed = total_milestones - active_milestones
    return f"milestones {completed}/{total_milestones} completed"


def register(app: typer.Typer) -> None:
    """Register the `execplan` command group."""

    execplan_app = typer.Typer(help="Create and manage ExecPlan documents.")
    app.add_typer(execplan_app, name="execplan")
    milestone_app = typer.Typer(help="Create and manage milestones for a specific ExecPlan.")
    execplan_app.add_typer(milestone_app, name="milestone")

    @execplan_app.command("init")
    def init_execplan(root: Path | None = ROOT_OPTION) -> None:
        """Create missing guides and registry.json in .exec_plans/ or the existing legacy workspace."""
        console = bootstrap_runtime().console
        target = (root or Path.cwd()).resolve()
        if not target.is_dir():
            raise typer.BadParameter(f"Expected an existing directory at {target}", param_hint="--root")

        success, messages = create_agent_scaffold(target, include_registry=True)
        for message in messages:
            console.print(message, markup=False, soft_wrap=True)
        if not success:
            raise typer.Exit(2)

    @execplan_app.command("new")
    def create_new_execplan(  # type: ignore[func-returns-value]
        title: str = TITLE_ARGUMENT,
        root: Path | None = ROOT_OPTION,
        slug: str | None = SLUG_OPTION,
        owner: str = OWNER_OPTION,
        kind: str = KIND_OPTION,
        domain: str = DOMAIN_OPTION,
        date: str | None = DATE_OPTION,
        execplans_dir: Path | None = EXECPLANS_DIR_OPTION,
        out: Path | None = OUT_OPTION,
        update_registry: bool = UPDATE_REGISTRY_OPTION,
        fail_on_registry_warn: bool = FAIL_ON_REGISTRY_WARN_OPTION,
        registry_timestamp: bool = REGISTRY_TIMESTAMP_OPTION,
    ) -> None:
        context = bootstrap_runtime()
        console = context.console

        resolved_root = (root or Path.cwd()).resolve()
        paths = resolve_cli_execplan_paths(context, root=resolved_root, execplans_dir=execplans_dir, registry_path=out)

        try:
            result = create_execplan(
                root=resolved_root,
                title=title,
                slug=slug,
                owner=owner,
                kind=kind,
                domain=domain,
                date_yyyymmdd=date,
                execplans_dir=paths.execplans_dir,
                update_registry=update_registry,
                registry_path=paths.registry_path,
                include_registry_timestamp=registry_timestamp,
                fail_on_registry_warn=fail_on_registry_warn,
            )
        except (ValueError, FileNotFoundError) as error:
            raise typer.BadParameter(str(error)) from error
        except FileExistsError as error:
            console.print(f"[red]{error}[/]")
            raise typer.Exit(2) from error
        except OSError as error:
            console.print(f"[red]ExecPlan creation failed due to filesystem error: {error}[/]")
            raise typer.Exit(2) from error

        created_path = result.plan_path.as_posix()
        console.print(f"[green]Created ExecPlan:[/] {created_path}")
        console.print(f"[green]ExecPlan ID:[/] {result.plan_id}")

        registry_result = result.registry_result
        if not update_registry or registry_result is None:
            raise typer.Exit(0)

        _print_registry_issues(console, registry_result.issues)

        if registry_result.wrote_registry and registry_result.output_path is not None:
            console.print(f"[green]Updated registry:[/] {registry_result.output_path.as_posix()}")
            raise typer.Exit(0)

        if registry_result.error_count > 0:
            console.print(
                "[red]Registry update failed.[/] "
                f"errors={registry_result.error_count}, warnings={registry_result.warning_count}"
            )
            raise typer.Exit(1)

        if fail_on_registry_warn and registry_result.warning_count > 0:
            console.print(
                "[yellow]Registry not written due to warnings.[/] "
                f"errors={registry_result.error_count}, warnings={registry_result.warning_count}"
            )
            raise typer.Exit(1)

        console.print("[yellow]Registry was not updated.[/]")
        raise typer.Exit(1)

    def _complete_execplan(  # type: ignore[func-returns-value]
        *,
        execplan_id: str = EXECPLAN_ID_ARGUMENT,
        root: Path | None = ROOT_OPTION,
        execplans_dir: Path | None = EXECPLANS_DIR_OPTION,
        date: str | None = COMPLETION_DATE_OPTION,
        out: Path | None = OUT_OPTION,
        update_registry: bool = UPDATE_REGISTRY_OPTION,
        fail_on_registry_warn: bool = FAIL_ON_REGISTRY_WARN_OPTION,
        registry_timestamp: bool = REGISTRY_TIMESTAMP_OPTION,
    ) -> None:
        context = bootstrap_runtime()
        console = context.console

        resolved_root = (root or Path.cwd()).resolve()
        paths = resolve_cli_execplan_paths(context, root=resolved_root, execplans_dir=execplans_dir, registry_path=out)

        try:
            result = complete_execplan(
                root=resolved_root,
                execplan_id=execplan_id.strip(),
                execplans_dir=paths.execplans_dir,
                completion_date_yyyymmdd=date,
                update_registry=update_registry,
                registry_path=paths.registry_path,
                include_registry_timestamp=registry_timestamp,
                fail_on_registry_warn=fail_on_registry_warn,
            )
        except (ValueError, FileNotFoundError) as error:
            raise typer.BadParameter(str(error)) from error
        except FileExistsError as error:
            console.print(f"[red]{error}[/]")
            raise typer.Exit(2) from error
        except OSError as error:
            console.print(f"[red]ExecPlan completion failed due to filesystem error: {error}[/]")
            raise typer.Exit(2) from error

        console.print(f"[green]Completed ExecPlan:[/] {result.plan_id}")
        console.print(f"[green]From:[/] {result.source_plan_root.as_posix()}")
        console.print(f"[green]To:[/] {result.completed_plan_root.as_posix()}")
        active_count = _count_active_execplans(
            root=resolved_root,
            execplans_dir=paths.execplans_dir,
            registry=result.registry_result.registry if result.registry_result is not None else None,
        )
        if active_count == 0:
            console.print("[green]Active ExecPlans:[/] none")
        else:
            console.print(f"[green]Active ExecPlans:[/] {active_count}")

        registry_result = result.registry_result
        if not update_registry or registry_result is None:
            raise typer.Exit(0)

        _print_registry_issues(console, registry_result.issues)

        if registry_result.wrote_registry and registry_result.output_path is not None:
            console.print(f"[green]Updated registry:[/] {registry_result.output_path.as_posix()}")
            raise typer.Exit(0)

        if registry_result.error_count > 0:
            console.print(
                "[red]Registry update failed.[/] "
                f"errors={registry_result.error_count}, warnings={registry_result.warning_count}"
            )
            raise typer.Exit(1)

        if fail_on_registry_warn and registry_result.warning_count > 0:
            console.print(
                "[yellow]Registry not written due to warnings.[/] "
                f"errors={registry_result.error_count}, warnings={registry_result.warning_count}"
            )
            raise typer.Exit(1)

        console.print("[yellow]Registry was not updated.[/]")
        raise typer.Exit(1)

    @execplan_app.command("complete")
    def complete_existing_execplan(  # type: ignore[func-returns-value]
        execplan_id: str = EXECPLAN_ID_ARGUMENT,
        root: Path | None = ROOT_OPTION,
        execplans_dir: Path | None = EXECPLANS_DIR_OPTION,
        date: str | None = COMPLETION_DATE_OPTION,
        out: Path | None = OUT_OPTION,
        update_registry: bool = UPDATE_REGISTRY_OPTION,
        fail_on_registry_warn: bool = FAIL_ON_REGISTRY_WARN_OPTION,
        registry_timestamp: bool = REGISTRY_TIMESTAMP_OPTION,
    ) -> None:
        _complete_execplan(
            execplan_id=execplan_id,
            root=root,
            execplans_dir=execplans_dir,
            date=date,
            out=out,
            update_registry=update_registry,
            fail_on_registry_warn=fail_on_registry_warn,
            registry_timestamp=registry_timestamp,
        )

    @execplan_app.command("list")
    def list_execplans(  # type: ignore[func-returns-value]
        root: Path | None = ROOT_OPTION,
        execplans_dir: Path | None = EXECPLANS_DIR_OPTION,
        include_path: bool = PLAN_LIST_INCLUDE_PATH_OPTION,
    ) -> None:
        context = bootstrap_runtime()
        console = context.console

        resolved_root = (root or Path.cwd()).resolve()
        resolved_execplans_dir = resolve_cli_execplan_paths(
            context, root=resolved_root, execplans_dir=execplans_dir
        ).execplans_dir

        try:
            collected = collect_execplan_registry(
                root=resolved_root,
                execplans_dir=resolved_execplans_dir,
            )
        except FileNotFoundError as error:
            raise typer.BadParameter(str(error)) from error

        if collected.error_count > 0:
            console.print(
                "[red]Cannot list ExecPlans due to registry validation errors.[/] "
                "Run `execplan-registry check` for details."
            )
            raise typer.Exit(2)

        if collected.warning_count > 0:
            console.print(
                "[yellow]Registry warnings detected; listing active plans from valid entries.[/] "
                "Run `execplan-registry check` for details."
            )

        summaries = list_active_execplan_summaries(
            registry=collected.registry,
            root=resolved_root,
            execplans_dir=resolved_execplans_dir,
        )
        if not summaries:
            console.print("[yellow]No active ExecPlans found.[/]")
            raise typer.Exit(0)

        total_milestones = sum(summary.total_milestones for summary in summaries)
        active_milestones = sum(summary.active_milestones for summary in summaries)
        overall_progress = _format_milestone_progress(
            active_milestones=active_milestones,
            total_milestones=total_milestones,
        )
        console.print(f"[green]Active ExecPlans:[/] {len(summaries)} ({overall_progress})")

        for summary in summaries:
            per_plan_progress = _format_milestone_progress(
                active_milestones=summary.active_milestones,
                total_milestones=summary.total_milestones,
            )
            line = (
                f"{summary.id} [{summary.status}] {summary.title} "
                f"({per_plan_progress})"
            )
            if include_path:
                line += f" -> {summary.path}"
            console.print(line, markup=False, soft_wrap=True)
        raise typer.Exit(0)

    @execplan_app.command("migrate")
    def migrate_legacy_workspace(  # type: ignore[func-returns-value]
        root: Path | None = ROOT_OPTION,
        dry_run: bool = MIGRATE_DRY_RUN_OPTION,
    ) -> None:
        """Move a legacy .agent/ ExecPlan workspace to .exec_plans/."""
        context = bootstrap_runtime()
        console = context.console

        resolved_root = (root or Path.cwd()).resolve()
        rules_filename = get_config_manager().resolve_rules_filename()
        try:
            result = migrate_execplan_workspace(resolved_root, rules_filename=rules_filename, dry_run=dry_run)
        except ValueError as error:
            console.print(f"[red]{error}[/]")
            raise typer.Exit(2) from error
        except OSError as error:
            console.print(
                f"[red]ExecPlan migration failed due to filesystem error: {error}[/] "
                f"Rerun `{MIGRATE_COMMAND}` to finish."
            )
            raise typer.Exit(2) from error

        if result.is_noop:
            console.print("[green]Nothing to migrate.[/]")
            raise typer.Exit(0)

        def relative(path: Path) -> str:
            return path.relative_to(resolved_root).as_posix()

        move_verb = "Would move" if result.dry_run else "Moved"
        for move in result.moves:
            console.print(
                f"{move_verb} {relative(move.source)} -> {relative(move.destination)}",
                markup=False,
                soft_wrap=True,
            )
        if result.dry_run:
            console.print("[yellow]Dry run: no files changed.[/]")
            raise typer.Exit(0)

        for guide in result.rewritten_guides:
            console.print(f"Updated paths in {relative(guide)}", markup=False)
        for directory in result.removed_directories:
            console.print(f"Removed empty {relative(directory)}/", markup=False)
        if result.rules_message:
            console.print(f"[green]{rules_filename}:[/] {result.rules_message}")
        if (resolved_root / LEGACY_LAYOUT.workspace_dir).is_dir():
            console.print(
                f"[yellow]Kept {LEGACY_LAYOUT.workspace_dir.as_posix()}/ because it contains other files.[/]"
            )

        registry_result = result.registry_result
        if registry_result is not None:
            _print_registry_issues(console, registry_result.issues)
            if registry_result.output_path is None:
                console.print(
                    "[red]Registry rebuild failed.[/] "
                    f"errors={registry_result.error_count}, warnings={registry_result.warning_count}"
                )
                raise typer.Exit(1)
            console.print(f"[green]Updated registry:[/] {relative(registry_result.output_path)}")

        console.print("[green]Migration complete.[/]")
        raise typer.Exit(0)

    @milestone_app.command("new")
    def create_new_milestone(  # type: ignore[func-returns-value]
        execplan_id: str = EXECPLAN_ID_ARGUMENT,
        title: str = MILESTONE_TITLE_ARGUMENT,
        root: Path | None = ROOT_OPTION,
        execplans_dir: Path | None = EXECPLANS_DIR_OPTION,
        slug: str | None = MILESTONE_SLUG_OPTION,
        owner: str | None = MILESTONE_OWNER_OPTION,
        domain: str | None = MILESTONE_DOMAIN_OPTION,
        ms: int | None = MILESTONE_NEW_MS_OPTION,
    ) -> None:
        context = bootstrap_runtime()
        console = context.console

        resolved_root = (root or Path.cwd()).resolve()
        resolved_execplans_dir = resolve_cli_execplan_paths(
            context, root=resolved_root, execplans_dir=execplans_dir
        ).execplans_dir

        try:
            result = create_execplan_milestone(
                root=resolved_root,
                execplan_id=execplan_id.strip(),
                title=title,
                slug=slug,
                owner=owner,
                domain=domain,
                execplans_dir=resolved_execplans_dir,
                sequence=ms,
            )
        except (ValueError, FileNotFoundError) as error:
            raise typer.BadParameter(str(error)) from error
        except FileExistsError as error:
            console.print(f"[red]{error}[/]")
            raise typer.Exit(2) from error
        except OSError as error:
            console.print(f"[red]Milestone creation failed due to filesystem error: {error}[/]")
            raise typer.Exit(2) from error

        console.print(f"[green]Created milestone:[/] {result.milestone_path.as_posix()}")
        console.print(f"[green]Milestone ID:[/] {result.milestone_id}")
        raise typer.Exit(0)

    @milestone_app.command("list")
    def list_milestones(  # type: ignore[func-returns-value]
        execplan_id: str = EXECPLAN_ID_ARGUMENT,
        root: Path | None = ROOT_OPTION,
        execplans_dir: Path | None = EXECPLANS_DIR_OPTION,
        include_completed: bool = MILESTONE_INCLUDE_COMPLETED_OPTION,
    ) -> None:
        context = bootstrap_runtime()
        console = context.console

        resolved_root = (root or Path.cwd()).resolve()
        resolved_execplans_dir = resolve_cli_execplan_paths(
            context, root=resolved_root, execplans_dir=execplans_dir
        ).execplans_dir

        try:
            milestones = list_execplan_milestones(
                root=resolved_root,
                execplan_id=execplan_id.strip(),
                execplans_dir=resolved_execplans_dir,
                include_completed=include_completed,
            )
        except (ValueError, FileNotFoundError) as error:
            raise typer.BadParameter(str(error)) from error

        if not milestones:
            console.print(f"[yellow]No milestones found for {execplan_id.strip()}.[/]")
            raise typer.Exit(0)

        for milestone in milestones:
            status = "[green]active[/]" if milestone.location == "active" else "[yellow]completed[/]"
            console.print(f"{status} {milestone.milestone_id} -> {milestone.path.as_posix()}")
        raise typer.Exit(0)

    def _complete_milestone(  # type: ignore[func-returns-value]
        *,
        execplan_id: str = EXECPLAN_ID_ARGUMENT,
        root: Path | None = ROOT_OPTION,
        execplans_dir: Path | None = EXECPLANS_DIR_OPTION,
        ms: int = MILESTONE_MS_OPTION,
    ) -> None:
        context = bootstrap_runtime()
        console = context.console

        resolved_root = (root or Path.cwd()).resolve()
        resolved_execplans_dir = resolve_cli_execplan_paths(
            context, root=resolved_root, execplans_dir=execplans_dir
        ).execplans_dir

        try:
            result = complete_execplan_milestone(
                root=resolved_root,
                execplan_id=execplan_id.strip(),
                sequence=ms,
                execplans_dir=resolved_execplans_dir,
            )
        except (ValueError, FileNotFoundError) as error:
            raise typer.BadParameter(str(error)) from error
        except FileExistsError as error:
            console.print(f"[red]{error}[/]")
            raise typer.Exit(2) from error
        except OSError as error:
            console.print(f"[red]Milestone completion failed due to filesystem error: {error}[/]")
            raise typer.Exit(2) from error

        console.print(f"[green]Completed milestone:[/] {result.milestone_id}")
        console.print(f"[green]From:[/] {result.source_path.as_posix()}")
        console.print(f"[green]To:[/] {result.completed_path.as_posix()}")
        raise typer.Exit(0)

    @milestone_app.command("complete")
    def complete_milestone(  # type: ignore[func-returns-value]
        execplan_id: str = EXECPLAN_ID_ARGUMENT,
        root: Path | None = ROOT_OPTION,
        execplans_dir: Path | None = EXECPLANS_DIR_OPTION,
        ms: int = MILESTONE_MS_OPTION,
    ) -> None:
        _complete_milestone(
            execplan_id=execplan_id,
            root=root,
            execplans_dir=execplans_dir,
            ms=ms,
        )

    @milestone_app.command("remaining")
    def list_remaining_milestones(  # type: ignore[func-returns-value]
        execplan_id: str = EXECPLAN_ID_ARGUMENT,
        root: Path | None = ROOT_OPTION,
        execplans_dir: Path | None = EXECPLANS_DIR_OPTION,
        include_path: bool = MILESTONE_REMAINING_INCLUDE_PATH_OPTION,
    ) -> None:
        context = bootstrap_runtime()
        console = context.console

        normalized_execplan_id = execplan_id.strip()
        resolved_root = (root or Path.cwd()).resolve()
        resolved_execplans_dir = resolve_cli_execplan_paths(
            context, root=resolved_root, execplans_dir=execplans_dir
        ).execplans_dir

        try:
            milestones = list_execplan_milestones(
                root=resolved_root,
                execplan_id=normalized_execplan_id,
                execplans_dir=resolved_execplans_dir,
                include_completed=False,
            )
        except (ValueError, FileNotFoundError) as error:
            raise typer.BadParameter(str(error)) from error

        if not milestones:
            console.print(f"[green]No active milestones remaining for {normalized_execplan_id}.[/]")
            raise typer.Exit(0)

        console.print(f"[green]Remaining milestones for {normalized_execplan_id}:[/] {len(milestones)}")
        for milestone in milestones:
            if include_path:
                console.print(f"{milestone.milestone_id} -> {milestone.path.as_posix()}")
            else:
                console.print(milestone.milestone_id)
        raise typer.Exit(0)
