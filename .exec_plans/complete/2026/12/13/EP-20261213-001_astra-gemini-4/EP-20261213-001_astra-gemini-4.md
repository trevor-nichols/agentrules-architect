---
id: EP-20261213-001
title: Add GPT-6.3 Astra and preserve Gemini 4 Argon selections
status: done
kind: feature
domain: cross-cutting
owner: '@codex'
created: 2026-12-13
updated: '2026-12-13'
tags:
- openai
- gemini
touches:
- agents
- cli
- tests
- docs
risk: low
breaking: false
migration: false
links:
  issue: ''
  pr: ''
  docs: docs/provider-model-lifecycle.md
depends_on: []
supersedes: []
---

# EP-20261213-001 - Add GPT-6.3 Astra and preserve Gemini 4 Argon selections

Maintain this plan in accordance with `.agent/PLANS.md`.

## Purpose / Big Picture

Operators can select GPT-6.3 Astra per phase in `agentrules configure --models` and keep existing defaults. Users who saved a Gemini 4 Argon selection retain their thinking level when Google routes Argon to Carbon at Carbon rates on December 15, 2026.

## Progress

- [x] (2026-12-13 14:40Z) Compared both official model catalogs and checked installed SDK versions against the lockfile.
- [x] (2026-12-13 14:42Z) Verified the five direct Astra choices and rejection of unsupported efforts.
- [x] (2026-12-13 14:44Z) Verified Argon selection, disclosure and routing for each effort on December 14, 15 and 16.
- [x] (2026-12-13 14:46Z) Compared the locked SDKs with the latest releases in an isolated Python 3.11 environment.
- [x] (2026-12-13 14:49Z) Refreshed the SDK lock and checked serialized requests for all four affected adapters.
- [x] (2026-12-13 14:51Z) Updated tracked and local references. Verified both the locked and minimum development SDK versions offline.

## Surprises & Discoveries

The registry already contains Carbon, Hydrogen and Neon with the documented levels. The newer Live and transcription models serve other workloads. The local references in `internal-docs/integrations/` are ignored by Git. The tracked structured output guide previously described a Gemini 3 restriction.

The original lock and an isolated install with OpenAI 3.68.0 and Google Gen AI 3.9.0 each passed 1,270 tests. With the new SDK, Pyright caught four test clients using the old HTTPX type. HTTPX2 is the HTTP library OpenAI 3 uses for requests.

## Decision Log

On 2026-12-13 @codex chose the existing Responses API with fixed effort. OpenAI's persistent reasoning beta uses a different request without fixed effort. GPT-5.6 Sol remains the phase default. Codex discovers models through the local app-server, so its catalog remains independent of API presets.

On 2026-12-13 @codex chose the existing UTC retirement mechanism for Argon. Argon and Carbon accept the same three levels and share the same token limits. Users can keep their saved keys without modifying settings files.

On 2026-12-13 @codex chose to refresh the locked SDKs after comparing versions. OpenAI 3.67 introduced named Astra support. Keep the working runtime minimums and test the current HTTPX2 transport for OpenAI and the providers that share its client.

## Context and Orientation

A preset is a saved key for a model and its reasoning settings. `src/agentrules/config/agents.py` builds presets from `src/agentrules/core/types/models.py`. The actual identifier sent to a provider is the model name. `src/agentrules/core/configuration/model_presets.py` maps saved keys to active presets for defaults and overrides.

## Plan of Work

Register `gpt-6.3-astra` in `src/agentrules/core/agents/openai/capabilities.py` with 1,050,000 total tokens and 128,000 reserved for output. Add a medium base configuration and use `_gpt6_presets` to build the five `gpt63-astra-*` entries. Verify actual serialized requests with the OpenAI Python client and a mock HTTP transport.

Use `DEPRECATED_PRESETS` to redirect the three Argon keys to Carbon on December 15. Keep the base key for medium and the `-reasoning-low` and `-reasoning-high` suffixes. Show the date and replacement in the picker. Update README, lifecycle, runtime and structured output guidance.

Pin the reviewed SDK versions via `uv.lock`. In `pyproject.toml`, require OpenAI 3.67.0 for development to type-check the model IDs. Use HTTPX2 mock transports in `tests/unit/agents/test_openai_gpt6_contract.py`, `tests/phase_1_test/test_phase1_researcher_guards.py` and `tests/unit/agents/test_xai_helpers.py`. Verify the three current Gemini 4 models in `tests/unit/agents/test_gemini_agent_parsing.py`. Extend the vendor log levels in `src/agentrules/core/logging/config.py` to the newer HTTP client.

## Concrete Steps

From the repository root, run the following with uv installed.

    uv sync --python 3.11 --locked --extra dev
    .venv/bin/pytest -q tests/unit/agents/test_openai_gpt6_contract.py tests/unit/test_model_overrides.py tests/unit/test_cli_model_picker_ui.py
    .venv/bin/python -c 'import agentrules'
    .venv/bin/ruff check .
    .venv/bin/pyright
    .venv/bin/pytest -q tests --ignore=tests/live
    uv lock --check

## Validation and Acceptance

Expect all commands to succeed. Astra should send low, medium, high, xhigh and max through `/v1/responses` with tools and a JSON schema. Disabled and minimal reasoning should fail before dispatch. On December 14 the runtime should use Argon, and on December 15 and 16 it should use Carbon at the same effort. New selections should omit Argon. Tests simulate these dates and require no API key.

## Idempotence and Recovery

Re-run the offline checks freely. To roll back, select an existing preset before reverting the changes. Google controls the upstream redirection and billing independently of the local mapping.

## Artifacts and Notes

The original locked SDKs were OpenAI 2.45.0 and Google Gen AI 3.6.1. The new lock selects 3.68.0 and 3.9.0 respectively. Find API details and source links in `docs/provider-model-lifecycle.md`.

## Interfaces and Dependencies

Reuse `OpenAIModelCapabilities`, `ModelConfig` and `PresetDeprecationInfo.runtime_replacement_key(as_of=...)`. No new provider dependency or configuration format is necessary.

## Outcomes & Retrospective

The three new Astra request cases failed before registration. All 197 targeted request, compatibility and token packing tests passed after registration. The targeted Gemini and picker run passed 168 tests and 45 subtests.

The picker offers five Astra variants, three Carbon variants and four each for Neon and Hydrogen. The lockfile and the development minimums (OpenAI 3.67.0 and Google Gen AI 3.3.0) each passed 1,273 tests and 81 subtests with zero Pyright errors. Import, Ruff and the uv 0.9.17 lock check passed. Four pathspec warnings came from the existing file retriever test. All ten optional live smoke cases skipped. Account access and live billing were outside the offline checks.

Revision on 2026-12-13 by @codex scoped the work to the missing direct model and upcoming Argon redirect.

Revision on 2026-12-13 by @codex added the SDK comparison and HTTP client checks following the version review.

Revision on 2026-12-13 by @codex recorded the final SDK checks, documentation and acceptance results.
