# ADR 0014 — Agent-driven intake before implementation

- **Status:** Accepted — amended by [ADR 0015](0015-distribute-as-agent-skill.md) (rules now live in `SKILL.md`) (2026-12-21)

## Context

These docs are mainly executed by an AI agent. Agents tend to fill gaps with
plausible defaults, which is dangerous for infrastructure (wrong region,
public exposure, deleted VM).

## Decision

- `AGENTS.md` (and `CLAUDE.md` pointing to it) defines the order: intake →
  profile → validation → user confirmation → runbook.
- `assets/intake/questions.yaml` lists every configurable decision with type,
  options, default, phase, skip condition and affected docs.
- `assets/intake/profile.schema.json` validates `clusters/<cluster>/profile.yaml`;
  unresolved values are `null` and fail validation on purpose.
- Every runbook step declares its **Inputs** (profile keys), **Verify** and
  **Undo** blocks.
- Secrets are collected as references only.
- Destructive or outward-facing actions always need an explicit user "yes".

## Consequences

- Adding a new setting = question + schema + profile templates in `assets/profile-templates/` (+ ADR if it
  is a decision), in one PR.
- Humans can follow the same docs; they are just more explicit than usual.
