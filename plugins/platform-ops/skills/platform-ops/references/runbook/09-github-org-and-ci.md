# 09 — GitHub org, CI/CD and SonarCloud

Once per org. **Inputs:** `org.*`, `sonar.organization`, `ci.*`.
Org-wide settings are outward-facing: list the changes, get a yes, then apply.

## Do

### 1. Org settings

- **Custom properties** (Org → Settings → Custom properties), both required:
  - `project`: single select; values: `platform` + one per project.
  - `repo-kind`: single select: `service`, `cd`, `library`, `platform`, `template`.
- **Rulesets** (org level, all repos):
  - `main`: require PR, require status checks `ci / pr` (+ `SonarCloud Code
    Analysis`), block force-push and deletion; bypass: org admins.
  - tags `v*`: only org admins/maintainers and the automation app may create;
    no deletion or update.
- **Actions** → General: allow GitHub-authored actions, verified creators and
  actions from `${org.name}/*`; require actions pinned by full SHA if the
  option is available; workflow permissions default **read**.
- **Packages (user, UI only):** Org → Settings → Packages → *Package
  creation*: tick **Public**. Without it, "Change visibility → Public" is
  greyed out on every package (ADR 0013: the cluster pulls anonymously).
- **Org variables:** `AUTOMATION_APP_ID`, `AUTOMATION_APP_CLIENT_ID` (not
  secret; `actions/create-github-app-token` v3 wants the client ID), `IMAGE_PLATFORMS` =
  `${ci.platforms}` joined by commas, `STAGING_TRIGGER` = `${ci.stagingTrigger}`,
  `SONAR_ORGANIZATION` = `${sonar.organization}`.
- **Org secrets:** `AUTOMATION_APP_PRIVATE_KEY`, `SONAR_TOKEN`.

### 2. `deployment-workflows` repo

Port the CityPulse workflows (inspiration: `mustapha-smail-org/deployment-workflows`)
and adapt:

| Workflow / action | Purpose |
|---|---|
| `ci-pr-<lang>.yml` (`typescript`, `python`, `go`, `java`) | lint, test, coverage, Sonar PR analysis, `docker build` (no push) |
| `ci-main-<lang>.yml` | tests + Sonar on main, then calls `build-image.yml` |
| `build-image.yml` | matrix over `IMAGE_PLATFORMS`: native runner per arch (`ubuntu-24.04-arm` / `ubuntu-24.04`), `docker/build-push-action` push-by-digest, then merge job → `docker buildx imagetools create` → outputs `image-digest` (index) and pushes tag `sha-<short>` |
| `ci-release.yml` | on tag: assert tag commit is on `main`, find the `sha-<short>` index digest, add tag `vX.Y.Z` (no rebuild), dispatch `promote.yml` in `<service>-cd` with `environment=staging` via the GitHub App token |
| `promote.yml` (reusable, called by each `-cd` repo) | see ADR 0010: staging writes the given digest; prod copies staging's digest; commit as the App |
| `actions/gitleaks` | secret scan on every PR (ADR 0013) |
| `actions/sonar` | SonarCloud scan with `sonar.organization=${{ vars.SONAR_ORGANIZATION }}`, project key `<org>_<repo>` |

Rules for these workflows: `permissions:` minimal per job, third-party actions
pinned by SHA, `concurrency` per service/env, no `set -x`, mask anything read
at runtime. Tag releases of `deployment-workflows` (`v1`, `v1.2.0`); callers
use `@v1`.

For a **mono-repo**, the callers pass `working-directory` and the service
name, and `on.push.paths` filters per service.

### 3. GitHub Environments in every `-cd` repo (via template, step 10)

- `staging`: no protection.
- `prod`: required reviewers `${org.prodReviewers}`, "prevent self-review" off
  (single maintainer), deployment branches: `main` only.

### 4. Renovate

- Install the Mend Renovate GitHub App on the org (user).
- Repo `renovate-config` with `default.json`: pin actions to SHA
  (`helpers:pinGitHubActionDigests`), group minor/patch, Docker digests,
  Helm chart versions in `clusters/*/profile.yaml` (custom regex manager),
  `chartVersion` in `gitops/projects/*/services/*.yaml`, schedule weekly,
  automerge patch updates of dev tooling only.
- Every repo's `renovate.json`: `{ "extends": ["local>${org.name}/renovate-config"] }`.

### 5. SonarCloud

Organisation `${sonar.organization}` bound to the GitHub org; "Automatic
analysis" **off** (CI-based analysis); default quality gate "Sonar way";
new projects public.

### As built on SM-Forge (Free plan, 2026-12-22)

- **No org rulesets on Free** (API: "Upgrade to GitHub Team"): every repo gets
  its own `main` ruleset (PR required, 0 approvals, no force-push/deletion,
  org admins bypass); templates (step 10) carry it for new repos. Custom
  properties work on Free.
- GitHub App created with the **manifest flow**: a localhost page posts the
  manifest, the user clicks *Create*, the callback exchanges the code and pipes
  the key into Infisical (`KEY=@file`, temp file deleted) and the org secret.
  The user then installs the App on all repos.
- `deployment-workflows`: Node + Java only (Python/Go when a service needs
  them); no Render/VPS deploy workflows (ArgoCD deploys). gitleaks runs the
  pinned container image (`gitleaks-action` needs a license for orgs).
  `selftest.yml` (on tag `v1`) proves the SHA-pinning policy accepts internal
  `@v1` refs and both native runners build.
- `renovate-config`: chart versions in profiles are bumped by hand for now.
- SonarCloud Free: projects are always public; nothing to configure.

## Verify

```bash
gh api orgs/${org.name}/properties/schema -q '.[].property_name'      # project, repo-kind
gh api orgs/${org.name}/rulesets -q '.[].name'
gh variable list --org ${org.name}
gh workflow list -R ${org.name}/deployment-workflows
```

A dry-run release happens in step 11.

## Undo

Org settings are reverted in the UI; delete repos only with the user's yes.
