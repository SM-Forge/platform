# ADR 0004 — Projects, environments and namespaces

- **Status:** Accepted (2026-12-21)

## Context

GitHub has no project/sub-project hierarchy like GitLab groups. A project may
be a mono-repo or several repos. Each project needs staging and prod.

## Decision

- **Project = a GitHub org custom property.** Define two org-level custom
  properties (required on every repo):
  - `project` (single select, values added per project, plus `platform`)
  - `repo-kind` (single select: `service`, `cd`, `library`, `platform`, `template`)
  Mirror the project as a topic `project-<name>` for search in the GitHub UI.
- **Environments:** `staging` and `prod` (exact spelling everywhere: namespaces,
  Infisical environments, GitHub Environments, values files).
- **Namespaces:** `<project>-staging` and `<project>-prod`. Platform namespaces:
  `argocd`, `ingress`, `cert-manager`, `infisical`, `cnpg-system`, `db-staging`,
  `db-prod`, `observability`.
- **Registration:** a project exists in the cluster when
  `gitops/projects/<project>/project.yaml` exists in the `platform` repo
  (see `references/rulebook/add-a-project.md`).
- **Mono-repo:** one source repo, several services; each service still has its
  own `-cd` repo and registration file (ADR 0005); CI uses path filters.

## Alternatives

- **Topics only** — not enforceable; any repo can miss it.
- **One namespace per project with both envs** — rejected by the user; worse
  isolation and quota control.
- **Repo name prefixes** — brittle and long names; we keep plain names.

## Consequences

- Org owners must maintain the `project` property's allowed values.
- `<project>` is limited to 20 chars so `<project>-staging` stays short and
  hostnames stay readable (see `references/rulebook/naming.md`).
