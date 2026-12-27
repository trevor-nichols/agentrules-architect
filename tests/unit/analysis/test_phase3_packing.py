import sys
from pathlib import Path
from types import ModuleType

import pytest

from agentrules.config.agents import MODEL_PRESETS
from agentrules.core.agents.base import ModelProvider, ReasoningMode
from agentrules.core.agents.openai import OpenAIArchitect
from agentrules.core.agents.openai.request_builder import PreparedRequest
from agentrules.core.types.models import ModelConfig
from agentrules.core.utils.token_estimator import compute_effective_limits
from agentrules.core.utils.token_packer import PackedBatch

# Stub tavily to avoid dependency import errors when loading analysis modules.
stub_mod = ModuleType("tavily")
stub_mod.AsyncTavilyClient = object  # type: ignore[attr-defined]
stub_mod.TavilyClient = object  # type: ignore[attr-defined]
sys.modules.setdefault("tavily", stub_mod)

from agentrules.core.analysis.phase_3 import Phase3Analysis  # noqa: E402


class DummyArchitect:
    def __init__(self) -> None:
        self.model_name = "gpt-5-mini"
        self._model_config = ModelConfig(
            provider=ModelProvider.OPENAI,
            model_name="gpt-5-mini",
            reasoning=ReasoningMode.MEDIUM,
            max_input_tokens=1000,
            estimator_family="heuristic",
        )

    async def analyze(self, context: dict) -> dict:
        return {
            "received_files": context["assigned_files"],
            "previous_summary": context.get("previous_summary"),
            "formatted_prompt": context["formatted_prompt"],
        }


class CodexDummyArchitect:
    def __init__(self) -> None:
        self.model_name = "gpt-5.3-codex"
        self.provider = ModelProvider.CODEX
        self._model_config = ModelConfig(
            provider=ModelProvider.CODEX,
            model_name="gpt-5.3-codex",
            reasoning=ReasoningMode.MEDIUM,
            max_input_tokens=400_000,
            estimator_family="tiktoken",
        )
        self.contexts: list[dict] = []

    async def analyze(self, context: dict) -> dict:
        self.contexts.append(context)
        return {
            "received_files": context["assigned_files"],
            "formatted_prompt": context["formatted_prompt"],
            "cwd": context["cwd"],
            "file_contents": context["file_contents"],
        }


class ClaudeCodeDummyArchitect(CodexDummyArchitect):
    def __init__(self) -> None:
        super().__init__()
        self.model_name = "claude-sonnet-4-6"
        self.provider = ModelProvider.CLAUDE_CODE
        self._model_config = ModelConfig(
            provider=ModelProvider.CLAUDE_CODE,
            model_name="claude-sonnet-4-6",
            reasoning=ReasoningMode.DYNAMIC,
            max_input_tokens=200_000,
            estimator_family="tiktoken",
        )


@pytest.mark.asyncio
async def test_phase3_batches_are_sequential(monkeypatch):
    phase = Phase3Analysis()
    architect = DummyArchitect()
    agent_def = {
        "id": "agent_1",
        "name": "Batcher",
        "description": "Testing",
        "file_assignments": ["a.py", "b.py"],
    }
    phase.architects = [(architect, agent_def)]

    batches = [
        PackedBatch(assigned_files=["a.py"], file_contents={"a.py": "aaa"}, tree_structure=""),
        PackedBatch(assigned_files=["b.py"], file_contents={"b.py": "bbb"}, tree_structure=""),
    ]

    async def _fake_get_file_contents(_dir, assigned):
        return {f: f"content-{f}" for f in assigned}

    monkeypatch.setattr(
        "agentrules.core.analysis.phase_3.get_architect_for_phase",
        lambda *args, **kwargs: architect,
    )
    monkeypatch.setattr(phase, "_pack_batches", lambda **kwargs: batches)
    monkeypatch.setattr(phase, "_get_file_contents", _fake_get_file_contents)

    result = await phase.run({"agents": [agent_def]}, tree=[], directory=Path("."))
    findings = result["findings"][0]
    assert "batches" in findings
    assert len(findings["batches"]) == 2
    assert findings["batches"][0]["result"].get("previous_summary") is None
    assert findings["batches"][1]["result"].get("previous_summary") is not None


@pytest.mark.asyncio
async def test_phase3_budgets_the_system_prompt_sent_to_openai(monkeypatch, tmp_path):
    budget = 4096
    config = MODEL_PRESETS["gpt4.1-default"]["config"]._replace(
        max_input_tokens=budget, safety_margin_tokens=0, estimator_family="heuristic",
    )
    requests: list[PreparedRequest] = []

    def build_architect(_phase, **kwargs):
        return OpenAIArchitect(model_name=config.model_name, model_config=config, **kwargs)

    def execute(prepared: PreparedRequest):
        requests.append(prepared)
        return {"output_text": "File analyzed"}

    monkeypatch.setattr("agentrules.core.analysis.phase_3.get_architect_for_phase", build_architect)
    monkeypatch.setattr("agentrules.core.agents.openai.architect.execute_request", execute)
    (tmp_path / "assigned.py").write_text("x" * 3100, encoding="utf-8")
    plan = {"agents": [{"id": "agent_1", "name": "Budget Agent", "file_assignments": ["assigned.py"]}]}

    result = await Phase3Analysis().run(plan, tree=[], directory=tmp_path)

    assert result["findings"][0]["findings"] == "File analyzed"
    request, = requests
    assert request.payload["instructions"].startswith("You are Budget Agent,")
    assert '"path": "assigned.py"' in request.payload["input"]
    input_bytes = sum(len(request.payload[key].encode("utf-8")) for key in ("instructions", "input"))
    assert input_bytes <= budget


@pytest.mark.asyncio
@pytest.mark.parametrize(("second_file_size", "summary_fits"), [(500, True), (610, False)])
async def test_phase3_fits_the_previous_batch_summary_to_remaining_budget(
    monkeypatch, tmp_path, second_file_size, summary_fits,
):
    prior_summary = "🙂" * 500
    budget = 800

    class SummarizingArchitect(DummyArchitect):
        async def analyze(self, context: dict) -> dict:
            result = await super().analyze(context)
            return {**result, "findings": prior_summary}

    architect = SummarizingArchitect()
    architect._model_config = architect._model_config._replace(
        max_input_tokens=budget, safety_margin_tokens=0,
    )
    monkeypatch.setattr("agentrules.core.analysis.phase_3.get_architect_for_phase", lambda *args, **kwargs: architect)
    first_file, second_file = "a" * 500, "b" * second_file_size
    (tmp_path / "a.py").write_text(first_file, encoding="utf-8")
    (tmp_path / "b.py").write_text(second_file, encoding="utf-8")
    plan = {"agents": [{"id": "agent_1", "name": "Batcher", "file_assignments": ["a.py", "b.py"]}]}

    result = await Phase3Analysis().run(plan, tree=[], directory=tmp_path)

    assert "error" not in result, result
    finding, = result["findings"]
    first_batch, second_batch = [batch["result"] for batch in finding["batches"]]
    assert first_file in first_batch["formatted_prompt"]
    assert second_file in second_batch["formatted_prompt"]
    assert len(second_batch["formatted_prompt"].encode("utf-8")) <= budget
    summary = second_batch["previous_summary"]
    if summary_fits:
        assert summary and len(summary) < len(prior_summary)
        assert prior_summary.startswith(summary)
        assert f"PREVIOUS BATCH SUMMARY:\n{summary}\n" in second_batch["formatted_prompt"]
    else:
        assert summary is None
        assert "PREVIOUS BATCH SUMMARY" not in second_batch["formatted_prompt"]
    assert finding["summary"] == prior_summary


@pytest.mark.asyncio
@pytest.mark.parametrize("source_size", [20, 150_000], ids=["small-file", "file-needs-more-than-half"])
async def test_phase3_dispatches_assigned_files_when_repository_tree_exceeds_budget(
    monkeypatch, tmp_path, source_size,
):
    config = MODEL_PRESETS["gpt54-mini-none"]["config"]
    _, _, budget = compute_effective_limits(config.max_input_tokens, config.safety_margin_tokens)
    assert budget is not None
    tree = ["├── src", *[f"│   ├── generated_package_{index:04d}_integration_fixture.py" for index in range(4500)]]
    assert len("\n".join(tree).encode("utf-8")) > budget
    source = "x" * source_size
    (tmp_path / "assigned.py").write_text(source, encoding="utf-8")
    architect = DummyArchitect()
    architect._model_config = config
    monkeypatch.setattr("agentrules.core.analysis.phase_3.get_architect_for_phase", lambda *args, **kwargs: architect)
    monkeypatch.setattr("agentrules.core.utils.token_packer.estimate_model_text_tokens", lambda *_args: None)

    result = await Phase3Analysis().run(
        {"agents": [{"id": "agent_1", "name": "Batcher", "file_assignments": ["assigned.py"]}]},
        tree=tree,
        directory=tmp_path,
    )

    assert "error" not in result, result
    finding, = result["findings"]
    assert finding["received_files"] == ["assigned.py"]
    prompt = finding["formatted_prompt"]
    assert source in prompt
    assert tree[0] in prompt
    assert "[Repository tree truncated]" in prompt
    assert tree[-1] not in prompt
    assert len(prompt.encode("utf-8")) <= budget


@pytest.mark.asyncio
async def test_phase3_codex_path_skips_file_loading_and_uses_repo_runtime_prompt(
    monkeypatch,
    tmp_path: Path,
):
    phase = Phase3Analysis()
    architect = CodexDummyArchitect()
    agent_def = {
        "id": "agent_1",
        "name": "Repo Runtime Agent",
        "description": "Testing",
        "file_assignments": ["a.py", "nested/b.py"],
    }

    def _unexpected_file_load(*_args, **_kwargs):
        raise AssertionError("Phase 3 should not load file bodies for Codex runtime agents")

    monkeypatch.setattr(
        "agentrules.core.analysis.phase_3.get_architect_for_phase",
        lambda *args, **kwargs: architect,
    )
    monkeypatch.setattr(phase, "_get_file_contents", _unexpected_file_load)

    result = await phase.run({"agents": [agent_def]}, tree=["a.py", "nested/b.py"], directory=tmp_path)

    findings = result["findings"][0]
    assert findings["received_files"] == ["a.py", "nested/b.py"]
    assert findings["file_contents"] == {}
    assert findings["cwd"] == str(tmp_path.resolve())
    assert "RUNTIME INSTRUCTIONS:" in findings["formatted_prompt"]
    assert "repository navigation, file reading, and search tools" in findings["formatted_prompt"]
    assert "FILE CONTENTS:" not in findings["formatted_prompt"]


@pytest.mark.asyncio
async def test_phase3_claude_code_path_skips_file_loading_and_uses_repo_runtime_prompt(
    monkeypatch,
    tmp_path: Path,
):
    phase = Phase3Analysis()
    architect = ClaudeCodeDummyArchitect()
    agent_def = {
        "id": "agent_1",
        "name": "Claude Code Runtime Agent",
        "description": "Testing",
        "file_assignments": ["a.py", "nested/b.py"],
    }

    def _unexpected_file_load(*_args, **_kwargs):
        raise AssertionError("Phase 3 should not load file bodies for Claude Code runtime agents")

    monkeypatch.setattr(
        "agentrules.core.analysis.phase_3.get_architect_for_phase",
        lambda *args, **kwargs: architect,
    )
    monkeypatch.setattr(phase, "_get_file_contents", _unexpected_file_load)

    result = await phase.run({"agents": [agent_def]}, tree=["a.py", "nested/b.py"], directory=tmp_path)

    findings = result["findings"][0]
    assert findings["received_files"] == ["a.py", "nested/b.py"]
    assert findings["file_contents"] == {}
    assert findings["cwd"] == str(tmp_path.resolve())
    assert "RUNTIME INSTRUCTIONS:" in findings["formatted_prompt"]
    assert "repository navigation, file reading, and search tools" in findings["formatted_prompt"]
    assert "FILE CONTENTS:" not in findings["formatted_prompt"]
