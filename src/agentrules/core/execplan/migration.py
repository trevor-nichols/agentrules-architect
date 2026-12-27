"""
Move a legacy ``.agent/`` ExecPlan workspace to the ``.exec_plans/`` layout.

Migration converges: every step inspects the current state, so rerunning after
an interruption finishes the remaining work and rerunning after success is a
no-op. Files are only moved, never deleted; only empty legacy directories are
removed. ExecPlan and milestone bodies are user-authored records and are never
rewritten.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agentrules.core.execplan.layout import CURRENT_LAYOUT, LEGACY_LAYOUT, MIGRATE_COMMAND, rewrite_guide_paths
from agentrules.core.execplan.registry import (
    RegistryBuildResult,
    build_execplan_registry,
    collect_execplan_registry,
)
from agentrules.core.utils.constants import DEFAULT_RULES_FILENAME
from agentrules.core.utils.file_creation.atomic_write import atomic_write_text
from agentrules.core.utils.formatters.clean_agentrules import execplans_section

_GUIDE_MOVES: tuple[tuple[Path, Path], ...] = (
    (LEGACY_LAYOUT.plans_guide_path, CURRENT_LAYOUT.plans_guide_path),
    (LEGACY_LAYOUT.milestone_guide_path, CURRENT_LAYOUT.milestone_guide_path),
)
_LEGACY_DIRECTORIES_DEEPEST_FIRST: tuple[Path, ...] = (
    LEGACY_LAYOUT.milestone_guide_path.parent,
    LEGACY_LAYOUT.execplans_dir,
    LEGACY_LAYOUT.workspace_dir,
)
_WORKSPACE_DIRECTORIES: tuple[Path, ...] = (
    LEGACY_LAYOUT.workspace_dir,
    CURRENT_LAYOUT.workspace_dir,
    LEGACY_LAYOUT.execplans_dir,
    LEGACY_LAYOUT.milestone_guide_path.parent,
    CURRENT_LAYOUT.milestone_guide_path.parent,
)


@dataclass(frozen=True, slots=True)
class WorkspaceMove:
    source: Path
    destination: Path


@dataclass(frozen=True, slots=True)
class ExecPlanMigrationResult:
    moves: tuple[WorkspaceMove, ...]
    rewritten_guides: tuple[Path, ...]
    removed_directories: tuple[Path, ...]
    rules_message: str | None
    registry_result: RegistryBuildResult | None
    dry_run: bool

    @property
    def is_noop(self) -> bool:
        return not (
            self.moves
            or self.rewritten_guides
            or self.removed_directories
            or self.rules_message
            or self.registry_result
        )


def _validate_workspace_paths(root: Path) -> None:
    """Check both layouts before scanning directories or moving any entries."""
    for directory in _WORKSPACE_DIRECTORIES:
        path = root / directory
        if path.is_symlink():
            raise ValueError(f"Cannot migrate: {directory.as_posix()} is a symlink.")
        if path.exists() and not path.is_dir():
            raise ValueError(f"Cannot migrate: {directory.as_posix()} is not a directory.")
    for layout in (LEGACY_LAYOUT, CURRENT_LAYOUT):
        for relative in (layout.plans_guide_path, layout.milestone_guide_path, layout.registry_path):
            path = root / relative
            if path.is_symlink():
                raise ValueError(f"Cannot migrate: {relative.as_posix()} is a symlink.")
            if path.exists() and not path.is_file():
                raise ValueError(f"Cannot migrate: {relative.as_posix()} is not a file.")


def _plan_moves(root: Path) -> tuple[WorkspaceMove, ...]:
    moves: list[WorkspaceMove] = []
    legacy_execplans_dir = root / LEGACY_LAYOUT.execplans_dir
    if legacy_execplans_dir.is_dir():
        current_execplans_dir = root / CURRENT_LAYOUT.execplans_dir
        for entry in sorted(legacy_execplans_dir.iterdir()):
            moves.append(WorkspaceMove(source=entry, destination=current_execplans_dir / entry.name))
    for legacy_guide, current_guide in _GUIDE_MOVES:
        source = root / legacy_guide
        if source.exists():
            moves.append(WorkspaceMove(source=source, destination=root / current_guide))
    return tuple(moves)


def _find_migration_conflicts(root: Path, moves: tuple[WorkspaceMove, ...]) -> list[str]:
    def relative(path: Path) -> str:
        return path.relative_to(root).as_posix()

    conflicts = [
        f"{relative(move.destination)} already exists"
        for move in moves
        if move.destination.exists() or move.destination.is_symlink()
    ]
    destinations = [move.destination for move in moves]
    for index, first in enumerate(destinations):
        for second in destinations[index + 1 :]:
            if first == second or first in second.parents or second in first.parents:
                conflicts.append(f"{relative(first)} and {relative(second)} overlap")
    return conflicts


def _update_workspace_references(path: Path, *, rules: bool = False) -> bool:
    """Preserve custom instructions, including text within the ExecPlans section."""
    if path.is_symlink() or not path.is_file():
        return False
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    section = execplans_section(lines) if rules else slice(None)
    if section is None:
        return False
    original = "".join(lines[section])
    updated = rewrite_guide_paths(original, source=LEGACY_LAYOUT, target=CURRENT_LAYOUT)
    if updated == original:
        return False
    lines[section] = [updated]
    atomic_write_text(path, "".join(lines))
    return True


def _remove_empty_legacy_directories(root: Path) -> tuple[Path, ...]:
    removed: list[Path] = []
    for relative_directory in _LEGACY_DIRECTORIES_DEEPEST_FIRST:
        directory = root / relative_directory
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()
            removed.append(directory)
    return tuple(removed)


def _stored_registry_matches(registry_path: Path, discovered_registry: dict[str, Any]) -> bool:
    try:
        stored_registry = json.loads(registry_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    if not isinstance(stored_registry, dict):
        return False
    stored_registry.pop("generated_at", None)
    return stored_registry == discovered_registry


def _rebuild_registry_if_stale(root: Path) -> RegistryBuildResult | None:
    registry_path = root / CURRENT_LAYOUT.registry_path
    if not registry_path.is_file():
        return None
    discovered = collect_execplan_registry(root=root, execplans_dir=root / CURRENT_LAYOUT.execplans_dir)
    if discovered.error_count == 0 and _stored_registry_matches(registry_path, discovered.registry):
        return None
    return build_execplan_registry(root=root, execplans_dir=CURRENT_LAYOUT.execplans_dir)


def migrate_execplan_workspace(
    root: Path,
    *,
    rules_filename: str | None,
    dry_run: bool = False,
) -> ExecPlanMigrationResult:
    """
    Move a legacy ``.agent/`` ExecPlan workspace under ``root`` to ``.exec_plans/``.

    Raises ``ValueError`` before changing anything when a destination already
    exists, two destinations overlap, or a workspace directory is a symlink.
    Dry-run plans and validates the moves without writing.
    """
    resolved_root = root.resolve()
    _validate_workspace_paths(resolved_root)
    moves = _plan_moves(resolved_root)
    conflicts = _find_migration_conflicts(resolved_root, moves)
    if conflicts:
        raise ValueError(
            f"Cannot migrate the legacy {LEGACY_LAYOUT.workspace_dir.as_posix()}/ ExecPlan workspace: "
            f"{'; '.join(conflicts)}. Resolve these paths manually, then rerun `{MIGRATE_COMMAND}`."
        )
    if dry_run:
        return ExecPlanMigrationResult(
            moves=moves,
            rewritten_guides=(),
            removed_directories=(),
            rules_message=None,
            registry_result=None,
            dry_run=True,
        )

    for move in moves:
        move.destination.parent.mkdir(parents=True, exist_ok=True)
        os.replace(move.source, move.destination)
    rewritten_guides = tuple(
        resolved_root / guide for _, guide in _GUIDE_MOVES if _update_workspace_references(resolved_root / guide)
    )
    removed_directories = _remove_empty_legacy_directories(resolved_root)
    rules_message = None
    if _update_workspace_references(resolved_root / (rules_filename or DEFAULT_RULES_FILENAME), rules=True):
        rules_message = "Updated ExecPlan paths."
    registry_result = _rebuild_registry_if_stale(resolved_root)

    return ExecPlanMigrationResult(
        moves=moves,
        rewritten_guides=rewritten_guides,
        removed_directories=removed_directories,
        rules_message=rules_message,
        registry_result=registry_result,
        dry_run=False,
    )
