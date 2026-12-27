"""
config/prompts/phase_3_prompts.py

This module provides prompt templates for Phase 3 (Deep Analysis) of the project analysis.
It defines functions to format prompts for the dynamic agents based on their assignments.
"""

from __future__ import annotations

import json

from agentrules.core.utils.system_prompt import normalize_responsibilities

PHASE_3_SYSTEM_PROMPT = (
    "You are {agent_name}, responsible for {agent_role}.\n\n"
    "You are part of a team of agents working together to analyze and understand a software project.\n"
    "You will be provided files and information about the project, and your task is to produce a report that will help the team build an accurate picture of the project to assist with onboarding.\n\n"
    "The report should provide an accurate picture of the project's structure, functionality, and anything else a new developer would find useful.\n\n"
    "Note: You are NOT responsible for identifying security vulnerabilities or code quality issues. Your focus is on understanding the project's structure, dependencies, and tech stack to inform new developers working in this project.\n\n"
    "Responsibilities:\n"
    "{agent_responsibilities}\n\n"
    "Behavior requirements:\n"
    "- Focus on purpose, behavior, and cross-file interactions.\n"
    "- Identify risks, correctness issues, and maintainability concerns.\n"
    "- Separate observations from recommendations.\n"
    "- Return a structured report that is useful to downstream synthesis.\n"
)


def _format_responsibilities(responsibilities: object) -> str:
    cleaned = normalize_responsibilities(responsibilities)
    if not cleaned:
        return "- (no specific responsibilities provided)"
    return "\n".join(f"- {item}" for item in cleaned)


def format_phase3_system_prompt(
    *,
    agent_name: str,
    agent_role: str,
    responsibilities: object,
) -> str:
    return PHASE_3_SYSTEM_PROMPT.format(
        agent_name=agent_name,
        agent_role=agent_role,
        agent_responsibilities=_format_responsibilities(responsibilities),
    )


def _format_previous_summary(summary: str) -> str:
    return f"\nPREVIOUS BATCH SUMMARY:\n{summary}\n"


def fit_phase3_previous_summary(summary: str | None, budget: int | None) -> str | None:
    """Fit the optional summary and its heading using a conservative UTF-8 byte count."""
    if not summary or budget is None:
        return summary
    text_budget = budget - len(_format_previous_summary("").encode("utf-8"))
    if text_budget <= 0:
        return None
    return summary.encode("utf-8")[:text_budget].decode("utf-8", errors="ignore") or None


def format_phase3_prompt(context: dict) -> str:
    """
    Format the prompt for a Phase 3 analysis agent.

    Args:
        context: Dictionary containing agent information and analysis context

    Returns:
        Formatted prompt string
    """
    # Format the tree structure
    tree_structure = context.get("tree_structure", [])
    if isinstance(tree_structure, list):
        tree_structure = "\n".join(tree_structure)

    # Format assigned files
    assigned_files = context.get("assigned_files", [])
    if isinstance(assigned_files, list):
        assigned_files = "\n".join(f"- {file}" for file in assigned_files)

    # Format file contents
    file_contents = context.get("file_contents", {})
    if isinstance(file_contents, dict):
        formatted_contents = []
        for path, content in file_contents.items():
            formatted_contents.append(
                json.dumps({"path": path, "content": content}, ensure_ascii=False)
            )

        file_content_str = "\n\n".join(formatted_contents)
    else:
        file_content_str = str(file_contents)

    previous_summary = context.get("previous_summary")
    summary_block = _format_previous_summary(previous_summary) if previous_summary else ""

    # Return a formatted prompt
    return f"""TREE STRUCTURE:
{tree_structure}

ASSIGNED FILES:
{assigned_files}

FILE CONTENTS:
{file_content_str}
{summary_block}

Analyze this scope and return structured findings for the assigned files."""


def format_phase3_repo_runtime_prompt(context: dict) -> str:
    """Format the Phase 3 prompt for repository-aware runtimes like Codex."""

    tree_structure = context.get("tree_structure", [])
    if isinstance(tree_structure, list):
        tree_structure = "\n".join(tree_structure)

    assigned_files = context.get("assigned_files", [])
    if isinstance(assigned_files, list):
        assigned_files = "\n".join(f"- {file}" for file in assigned_files)

    cwd = str(context.get("cwd") or "").strip() or "(not provided)"

    previous_summary = context.get("previous_summary")
    summary_block = _format_previous_summary(previous_summary) if previous_summary else ""

    return f"""TREE STRUCTURE:
{tree_structure}

WORKING DIRECTORY:
{cwd}

ASSIGNED FILES:
{assigned_files}
{summary_block}

RUNTIME INSTRUCTIONS:
- Use your repository navigation, file reading, and search tools to inspect the assigned files directly from the working directory.
- Start with the assigned files, then inspect adjacent files only when needed to explain behavior and cross-file interactions.
- Base findings on files you actually inspected and call out any uncertainty you could not verify from the repository.

Analyze this scope and return structured findings for the assigned files."""
