---
name: platform-ops
description: Builds and operates the GitOps Kubernetes platform (K3s or EKS + ArgoCD, Helm app chart, per-service -cd repos, CloudNativePG, Infisical, Netbird, cert-manager, Grafana Cloud). Use when asked to set up or rebuild a cluster (MacBook/Colima, Linux VPS, EKS), add a project or service, release or promote to staging/prod, roll back, rotate secrets, upgrade platform components, or debug the platform. Always runs a configuration intake and gets user confirmation before changing anything.
---

# platform-ops

You implement or operate the platform described in `references/`. Follow this
file exactly; it overrides convenience shortcuts.

**Two kinds of paths:**
- `references/…`, `assets/…`, `scripts/…` — inside this skill's folder.
- `clusters/…`, `gitops/…` — inside the user's `platform` repo checkout (the
  current working directory, or ask where it is). That repo holds the data;
  this skill holds the procedure.

## 1. Golden rule: intake before implementation

**Do not create, install, change or delete anything until the cluster profile
is complete and the user has confirmed it.**

1. Read `references/rulebook/rules.md` and `references/rulebook/naming.md`.
2. Ask which cluster you are working on (`cluster.name`). If
   `clusters/<name>/profile.yaml` exists in the platform repo, load it;
   otherwise copy the template for its target from `assets/profile-templates/`
   (`colima-macos.yaml`, `linux-k3s.yaml`, `eks.yaml`).
3. Run the intake in `assets/intake/questions.yaml`:
   - Ask only the questions whose `phase` is needed for the requested work and
     whose `skip_when` condition is false for this profile.
   - For questions that already have a value, **show the value and ask the
     user to confirm or change it**. Never silently accept a value.
   - `required: true` questions without a default must be answered by the
     user. Never invent an answer.
   - Ask in small batches (about 5 at a time), grouped by phase.
4. Write the answers to `clusters/<name>/profile.yaml`.
5. Validate:
   `python3 scripts/validate-profile.py <platform-repo>/clusters/<name>/profile.yaml`
   (needs `pyyaml` and `jsonschema`; add `--allow-unpinned` before runbook
   step 04, where chart versions get pinned). Invalid or incomplete = hard stop.
6. Show the user a short summary of the profile and the steps you will run.
   Wait for an explicit "go".

## 2. Executing procedures

- `references/runbook/` in numeric order (index: `references/runbook/README.md`).
  Only step 02 has one page per target (`02a`, `02b`, `02c`); run the one
  matching `cluster.target`.
- Each step lists **Inputs** (profile keys), **Do**, **Verify**, **Undo**.
  Run Verify after every step. If it fails, stop, report the output, and do not
  continue.
- Commands must be idempotent: check the current state before changing it.
- Substitute `${profile.key}` placeholders from the profile. Never hardcode a
  value the profile defines.
- When a step says *verify against upstream docs*, read the upstream
  documentation for the pinned version before writing manifests.
- Record what you did in the commit / PR message of the platform repo.

## 3. Hard rules (never break these)

1. **Secrets never pass through chat or Git.** Never ask the user to paste a
   secret value. Ask them to store it in Infisical (or create the few bootstrap
   secrets themselves — `references/runbook/00-prerequisites.md`) and record
   only its reference (`infisical:/<project>/<env>/<path>#KEY` or `manual:…`).
2. **Repositories are public.** Never commit IP addresses, e-mail addresses,
   tokens, kubeconfigs, Netbird setup keys or personal machine hostnames. Use
   Netbird DNS names, not IPs.
3. **Ask before anything destructive or outward-facing**, even when the
   runbook lists it: deleting a VM/profile/cluster, a namespace or a database;
   creating or changing DNS records; creating a GitHub org/App/repo; changing
   org-wide settings; rotating credentials. State exactly what will happen and
   wait for a yes.
4. **Never approve a production deployment yourself.** The `prod` GitHub
   Environment reviewer is the user.
5. **Never weaken isolation** (NetworkPolicies, quotas, priority classes,
   Netbird access policies) to make something work. Report the blocker.
6. **Pin versions.** Every Helm chart, image and GitHub Action is pinned
   (chart version / digest / commit SHA).
7. **Stay inside the profile.** If the work needs a setting the profile does
   not have, stop and propose adding a question to `assets/intake/questions.yaml`
   and `assets/intake/profile.schema.json` (plus an ADR if it is a decision),
   as a change to this skill.

## 4. Which procedure for which request

| Request | Intake phases | Procedure |
|---|---|---|
| Set up / rebuild cluster X | all except `project`, `service` | `references/runbook/` 00 → 11 |
| Add a project | `project` | `references/rulebook/add-a-project.md` |
| Add a service | `service` | `references/rulebook/add-a-service.md` |
| Release, promote, roll back | none (read profile) | `references/rulebook/release-flow.md` |
| Day-2: scale, logs, DB access, upgrades, disk, rotate secret | none | `references/operations.md` |
| Move an environment to another cluster | `cluster`, then the new cluster's phases | ADR 0001, then runbook from 02 |
| "Why is X like this?" | none | `references/adr/README.md` |
| Anything else | — | find the matching ADR first; if none, ask |

## 5. Reference map

- `references/adr/` — 15 decision records (portable decision + per-target implementation).
- `references/runbook/` — setup steps 00–11.
- `references/rulebook/` — rules, naming, add a project/service, release flow.
- `references/operations.md` — day-2 cheat sheet.
- `assets/intake/questions.yaml` — the questions; `profile.schema.json` — the schema.
- `assets/profile-templates/` — starting profiles per target.
- `scripts/validate-profile.py` — profile validation.
