# Platform

A small, GitOps-driven Kubernetes platform for personal projects.
It runs today on a **MacBook Air M1 (8 GB)** and is designed to move, unchanged
in its core, to a **Linux VPS** or **AWS EKS** later.

> **AI agents:** use the `platform-ops` skill (see *Install the skill* below),
> or read [SKILL.md](plugins/platform-ops/skills/platform-ops/SKILL.md) directly. Do not implement anything before
> the intake is done.

## What it gives you

- One GitHub org holds every project. A **project** is a group of repos
  (mono-repo or many repos) tagged with the org custom property `project`,
  like a GitLab group.
- Each project gets two namespaces: `<project>-staging` and `<project>-prod`.
- Each **service** has a source repo (`<service>`) and a deployment-state repo
  (`<service>-cd`). CI builds a multi-arch image to GHCR; the `-cd` repo pins
  its digest; **ArgoCD** deploys it.
- Shared **PostgreSQL**: one instance for staging, one for prod; one database
  and one role per service.
- Secrets live in **Infisical** and are synced into the cluster by the
  Infisical operator. Nothing secret is in Git.
- Access is **private** through **Netbird**: `https://<service>.<project>.s.mustapha.fyi`
  (prod) and `https://<service>.<project>.stg.s.mustapha.fyi` (staging), with
  real Let's Encrypt certificates.
- Metrics and logs go to **Grafana Cloud** (free tier); alerts go to **Telegram**.
- Code quality on **SonarCloud** (free tier, public repos).

## Architecture (M1 target)

```text
 GitHub org  ──────────────────────────────────────────────────────────────
  <service> repo ── PR/main/tag ──► reusable workflows (deployment-workflows)
        │   build linux/arm64 + linux/amd64 natively ─► GHCR (one digest)
        │   SonarCloud analysis
        └── release tag ──► GitHub App dispatch ──► <service>-cd repo
                                   values/<env>.yaml: image.digest = sha256:…
                                   prod: GitHub Environment approval (you)
 ─────────────────────────────────────────────────────────────────────────
                │ ArgoCD pulls (Git + OCI Helm chart from GHCR)
                ▼
 MacBook Air M1 (macOS, never sleeps)
 └── Colima VM (Ubuntu, containerd, K3s)        ◄── Netbird peer (private)
     ├── argocd                (app-of-apps from the platform repo)
     ├── traefik               (ingress, Netbird-only)
     ├── cert-manager          (Let's Encrypt DNS-01)
     ├── infisical-operator    (secrets from Infisical Cloud)
     ├── cnpg-system           (CloudNativePG operator)
     ├── db-staging / db-prod  (pg-staging, pg-prod)
     ├── observability         (Grafana Alloy ─► Grafana Cloud ─► Telegram)
     ├── <project>-staging     (services, scaled to 0 by default)
     └── <project>-prod
```

On other targets only the bottom box changes (see [ADR 0001](plugins/platform-ops/skills/platform-ops/references/adr/0001-portable-core-and-cluster-profiles.md)).

## Repositories in the org

| Repo | Purpose |
|---|---|
| `platform` | **This repo.** The `platform-ops` skill (plugin marketplace), cluster profiles, GitOps definitions of platform components, project and service registrations. |
| `deployment-workflows` | Reusable GitHub workflows and composite actions (CI per language, release, promote). |
| `charts` | The shared `app` Helm chart, published to `oci://ghcr.io/<org>/charts/app`. |
| `renovate-config` | Shared Renovate preset. |
| `template-service-<lang>` | Template repos for a new service (ts, python, go, java). |
| `template-service-cd` | Template repo for a new `-cd` repo. |
| `<service>` / `<service>-cd` | One pair per deployable service. |
| `.github` | Org profile README. |

### Layout of this repo

```text
.claude-plugin/marketplace.json     Claude Code plugin marketplace "platform"
plugins/platform-ops/               the plugin
  .claude-plugin/plugin.json
  skills/platform-ops/              THE SKILL (procedure, reusable on any cluster)
    SKILL.md                        entry point: rules, intake, routing
    references/adr/                 architecture decision records
    references/runbook/             step-by-step setup (00 → 11)
    references/rulebook/            conventions and how-tos
    references/operations.md        day-2 cheat sheet
    assets/intake/                  questions.yaml + profile.schema.json
    assets/profile-templates/       colima-macos, linux-k3s, eks
    scripts/validate-profile.py     profile validation
AGENTS.md, CLAUDE.md                pointers to the skill
clusters/<cluster>/profile.yaml     DATA: every target-specific setting of one cluster
clusters/<cluster>/values/          DATA: optional per-cluster Helm overrides
gitops/bootstrap/root-<cluster>.yaml  the root Application (app-of-apps), one per cluster
gitops/root/                        Helm chart: profile.yaml in → platform Applications + ApplicationSets out
gitops/platform/<component>/        base values (and extra manifests) for each platform component
gitops/project-baseline/            Helm chart: namespaces, quotas, limits, network policies per project
gitops/projects/<project>/project.yaml            AppProject, namespaces, quotas
gitops/projects/<project>/services/<service>.yaml  service registration
```

`gitops/` is created during the runbook (steps 04–11); the docs describe it.

## Documentation map

- **Agent entry point** — [SKILL.md](plugins/platform-ops/skills/platform-ops/SKILL.md)
- **Decisions** — [references/adr/](plugins/platform-ops/skills/platform-ops/references/adr/README.md)
- **Setup** — [references/runbook/](plugins/platform-ops/skills/platform-ops/references/runbook/README.md)
- **Conventions** — [references/rulebook/](plugins/platform-ops/skills/platform-ops/references/rulebook/README.md)
- **Operations** — [references/operations.md](plugins/platform-ops/skills/platform-ops/references/operations.md)
- **Intake** — [assets/intake/questions.yaml](plugins/platform-ops/skills/platform-ops/assets/intake/questions.yaml)

## Install the skill

The skill contains no secrets; this repo can stay public.

| Agent | How |
|---|---|
| Claude Code (any machine) | `/plugin marketplace add <org>/platform` then `/plugin install platform-ops@platform`; update with `/plugin marketplace update platform` |
| Claude Code, before the repo is on GitHub | `/plugin marketplace add /path/to/this/folder` then `/plugin install platform-ops@platform` |
| claude.ai / Claude desktop | zip `plugins/platform-ops/skills/platform-ops` (the folder containing SKILL.md) and upload it in Settings → Capabilities → Skills; re-upload after changes |
| Other agents (Codex, Cursor, Gemini CLI, …) | copy or symlink the same folder into the agent's skills directory (check each agent's docs), or let the agent read `AGENTS.md` |

Check the plugin after changes: `claude plugin validate .`

## Non-goals (for now)

Per-PR preview environments, autoscaling, high availability (single node),
Postgres backups, image signing / SBOM. Each is a deliberate omission and can
be added later; see the relevant ADR.
