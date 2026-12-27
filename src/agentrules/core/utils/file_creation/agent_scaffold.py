"""Helpers for creating the optional ExecPlan planning scaffold.

This scaffold materializes human-facing planning guides (for example
``.exec_plans/templates/MILESTONE_TEMPLATE.md``). It is intentionally separate
from internal runtime templates used by ExecPlan command handlers.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from importlib import resources
from pathlib import Path

from agentrules.core.execplan.layout import (
    CURRENT_LAYOUT,
    LEGACY_LAYOUT,
    LEGACY_WORKSPACE_HINT,
    MIGRATE_COMMAND,
    MILESTONE_GUIDE_FILENAME,
    PLANS_GUIDE_FILENAME,
    ExecPlanLayout,
    detect_execplan_layout,
    rewrite_guide_paths,
)
from agentrules.core.execplan.registry import collect_execplan_registry, render_registry
from agentrules.core.utils.file_creation.atomic_write import atomic_write_text


@dataclass(frozen=True, slots=True)
class AgentScaffoldSyncResult:
    ok: bool
    changed: bool
    messages: tuple[str, ...]


def _iter_scaffold_files(target_directory: Path, layout: ExecPlanLayout) -> tuple[tuple[Path, str], ...]:
    return (
        (target_directory / layout.plans_guide_path, PLANS_GUIDE_FILENAME),
        (target_directory / layout.milestone_guide_path, MILESTONE_GUIDE_FILENAME),
    )


def _scaffold_layout(target_directory: Path, *, allow_legacy: bool = False) -> ExecPlanLayout:
    layout = detect_execplan_layout(target_directory)
    if layout.is_legacy and not allow_legacy:
        raise ValueError(
            f"Legacy {LEGACY_LAYOUT.workspace_dir.as_posix()}/ ExecPlan workspace found. "
            f"Run `{MIGRATE_COMMAND}` to move it to {CURRENT_LAYOUT.workspace_dir.as_posix()}/ "
            "before generating the scaffold."
        )
    return layout


def _load_template_text(template_name: str, layout: ExecPlanLayout) -> str:
    resource_root = resources.files("agentrules.core.utils.file_creation")
    template_path = resource_root.joinpath("templates").joinpath(template_name)
    if not template_path.is_file():
        raise FileNotFoundError(f"Template not found: {template_name}")
    text = template_path.read_text(encoding="utf-8")
    if layout.is_legacy:
        return rewrite_guide_paths(text, source=CURRENT_LAYOUT, target=layout)
    return text


def _assert_scaffold_path_safe(destination: Path, *, target_directory: Path) -> None:
    resolved_target_directory = target_directory.resolve()
    try:
        relative_parts = destination.relative_to(target_directory).parts
    except ValueError as error:
        raise ValueError(f"Scaffold path must stay inside target directory: {destination}") from error

    current = target_directory
    for part in relative_parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Symlinked scaffold path is not allowed: {current}")
        if current != destination and current.exists() and not current.is_dir():
            raise NotADirectoryError(f"Expected a directory at {current}")

    if destination.exists():
        if not destination.is_file():
            raise IsADirectoryError(f"Destination exists but is not a file: {destination}")
        resolved_destination = destination.resolve()
    else:
        resolved_destination = destination.parent.resolve() / destination.name
    try:
        resolved_destination.relative_to(resolved_target_directory)
    except ValueError as error:
        raise ValueError(
            f"Scaffold path escapes target directory: {destination} -> {resolved_destination}"
        ) from error


def _backup_destination_file(destination: Path) -> Path:
    if destination.is_symlink():
        raise ValueError(f"Symlinked scaffold path is not allowed: {destination}")
    timestamp = datetime.now(UTC).strftime("%Y%m%d%H%M%SZ")
    backup_path = destination.with_name(f"{destination.name}.bak.{timestamp}")
    suffix = 1
    while backup_path.exists():
        backup_path = destination.with_name(f"{destination.name}.bak.{timestamp}.{suffix}")
        suffix += 1
    atomic_write_text(backup_path, destination.read_text(encoding="utf-8"))
    return backup_path


def sync_agent_scaffold(
    target_directory: Path,
    *,
    check: bool = False,
    force: bool = False,
) -> AgentScaffoldSyncResult:
    """Sync ExecPlan scaffold templates with optional drift-check and forced updates."""

    if check and force:
        raise ValueError("Cannot combine check and force modes.")
    if not target_directory.exists():
        raise FileNotFoundError(f"Target directory does not exist: {target_directory}")
    if not target_directory.is_dir():
        raise NotADirectoryError(f"Target path is not a directory: {target_directory}")
    layout = _scaffold_layout(target_directory)
    files_to_sync = _iter_scaffold_files(target_directory, layout)
    for destination, _ in files_to_sync:
        _assert_scaffold_path_safe(destination, target_directory=target_directory)
        if not check:
            destination.parent.mkdir(parents=True, exist_ok=True)

    messages: list[str] = []
    changed = False
    drift_detected = False

    for destination, template_name in files_to_sync:
        _assert_scaffold_path_safe(destination, target_directory=target_directory)
        expected_content = _load_template_text(template_name, layout)
        relative_path = destination.relative_to(target_directory).as_posix()

        if not destination.exists():
            if check:
                drift_detected = True
                messages.append(f"Missing {relative_path}")
                continue

            atomic_write_text(destination, expected_content)
            changed = True
            messages.append(f"Created {relative_path}")
            continue

        current_content = destination.read_text(encoding="utf-8")
        if current_content == expected_content:
            messages.append(f"Up-to-date {relative_path}")
            continue

        if check:
            drift_detected = True
            messages.append(f"Outdated {relative_path}")
            continue

        if not force:
            messages.append(f"Outdated {relative_path} (kept existing file; run with --force to update)")
            continue

        backup_path = _backup_destination_file(destination)
        atomic_write_text(destination, expected_content)
        changed = True
        backup_relative = backup_path.relative_to(target_directory).as_posix()
        messages.append(f"Updated {relative_path} (backup: {backup_relative})")

    return AgentScaffoldSyncResult(ok=not drift_detected, changed=changed, messages=tuple(messages))


def _create_scaffold_file(destination: Path, content: str, *, target_directory: Path) -> bool:
    _assert_scaffold_path_safe(destination, target_directory=target_directory)
    try:
        atomic_write_text(destination, content, overwrite=False)
    except FileExistsError:
        # Another initializer may have published this file since the initial check.
        _assert_scaffold_path_safe(destination, target_directory=target_directory)
        if not destination.is_file():
            raise
        return False
    return True


def create_agent_scaffold(target_directory: Path, *, include_registry: bool = False) -> tuple[bool, list[str]]:
    """Create missing planning guides and optionally index existing ExecPlans."""
    messages: list[str] = []
    try:
        # Only explicit initialization fills gaps in an existing legacy workspace.
        layout = _scaffold_layout(target_directory, allow_legacy=include_registry)
        if layout.is_legacy:
            messages.append(LEGACY_WORKSPACE_HINT)
        templates = _iter_scaffold_files(target_directory, layout)
        destinations = [path for path, _ in templates]
        registry_path = target_directory / layout.registry_path
        if include_registry:
            destinations.append(registry_path)

        for destination in destinations:
            _assert_scaffold_path_safe(destination, target_directory=target_directory)

        # Validate existing plans before publishing any files. Never rebuild an existing registry.
        pending = {path: _load_template_text(name, layout) for path, name in templates if not path.exists()}
        if include_registry and not registry_path.exists():
            registry_path.parent.mkdir(parents=True, exist_ok=True)
            result = collect_execplan_registry(root=target_directory, execplans_dir=layout.execplans_dir)
            for issue in result.issues:
                location = f"{issue.path}: " if issue.path else ""
                messages.append(f"{issue.severity.upper()} {location}{issue.message}")
            if result.error_count:
                return False, messages
            pending[registry_path] = render_registry(result.registry)

        for destination in destinations:
            relative_path = destination.relative_to(target_directory).as_posix()
            created = destination in pending and _create_scaffold_file(
                destination, pending[destination], target_directory=target_directory
            )
            if created:
                messages.append(f"Created {relative_path}")
            else:
                messages.append(f"Skipped {relative_path} (already exists)")

        return True, messages
    except (OSError, ValueError) as error:
        return False, [*messages, f"Failed to create ExecPlan scaffold: {error}"]
