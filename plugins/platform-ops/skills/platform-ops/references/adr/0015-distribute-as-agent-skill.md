# ADR 0015 — Distribute the procedure as an Agent Skill

- **Status:** Accepted (2026-12-21) — amends ADR 0014 (the intake rules move
  from `AGENTS.md` to `SKILL.md`; the rules themselves are unchanged)

## Context

The documentation is mainly executed by AI agents, on several machines and
possibly with several agent products. Copying `AGENTS.md` and the docs into
each place drifts.

## Decision

- The procedure (rules, intake, runbook, rulebook, ADRs, schema, profile
  templates, validation script) is one Agent Skill, `platform-ops`, at
  `plugins/platform-ops/skills/platform-ops/` in the `platform` repo.
- Cluster **data** stays outside the skill, at the repo root: `clusters/`,
  `gitops/`.
- The `platform` repo is also a **Claude Code plugin marketplace**
  (`.claude-plugin/marketplace.json`, marketplace name `platform`, plugin
  `platform-ops`). Versions follow `plugin.json` `version` + Git tags
  (`platform-ops-vX.Y.Z`).
- `AGENTS.md` and `CLAUDE.md` only point to the skill, for agents that read
  those files but not skills.
- Install paths: Claude Code plugin install (any machine); zip upload for
  claude.ai / desktop; the same `SKILL.md` folder for other agents that read
  the Agent Skills format.

## Consequences

- Changing a rule or question = a PR to the skill + version bump; installed
  copies update with `/plugin marketplace update` (zip uploads must be
  re-uploaded).
- A skill version and a cluster profile can drift: SKILL.md tells the agent
  to validate the profile with the skill's own schema before any work.
