# Naming

`<project>`: `^[a-z][a-z0-9-]{0,19}$` · `<service>`: `^[a-z][a-z0-9-]{0,29}$` ·
`<env>`: `staging` | `prod` · `<cluster>`: `^[a-z][a-z0-9-]{0,29}$`.
Service names are unique **across the org** (repo names are global).

| Thing | Pattern | Example |
|---|---|---|
| Source repo | `<service>` (mono-repo: `<project>`) | `notes-api` |
| Deployment repo | `<service>-cd` | `notes-api-cd` |
| Custom property | `project=<project>`, `repo-kind=service\|cd\|library\|platform\|template` | `project=notes` |
| Topic (mirror) | `project-<project>` | `project-notes` |
| Image | `ghcr.io/<org>/<service>` | `ghcr.io/<org>/notes-api` |
| Image tags | `sha-<7>` (main), `vX.Y.Z` (release) | `sha-1a2b3c4`, `v1.4.0` |
| Git tags | `vX.Y.Z` (SemVer); mono-repo: `<service>/vX.Y.Z` | `notes-api/v1.4.0` |
| Namespace | `<project>-<env>` | `notes-prod` |
| ArgoCD AppProject | `<project>` | `notes` |
| ArgoCD Application | `<service>-<env>` | `notes-api-staging` |
| Kubernetes objects | `<service>` (Deployment, Service, Ingress, SA) | `notes-api` |
| App secret (K8s) | `<service>-env` | `notes-api-env` |
| Database / role | `<project>_<service>` (dashes → `_`) | `notes_notes_api` |
| DB credentials secret | `db-<project>-<service>` | `db-notes-notes-api` |
| Hostname prod | `<service>.<project>.<baseDomain>` | `notes-api.notes.s.mustapha.fyi` |
| Hostname staging | `<service>.<project>.<stagingLabel>.<baseDomain>` | `notes-api.notes.stg.s.mustapha.fyi` |
| Frontend shortcut (optional) | `<project>.<baseDomain>` via `ingress.host` | `notes.s.mustapha.fyi` |
| Infisical project | `<project>` (envs `staging`, `prod`) | `notes` |
| Infisical path | `/<service>/<KEY>` | `/notes-api/DB_PASSWORD` |
| Secret reference | `infisical:/<project>/<env>/<service>#KEY` | `infisical:/notes/prod/notes-api#DB_PASSWORD` |
| GitHub Environments | `staging`, `prod` | |
| Sonar project key | `<org>_<repo>` | `<org>_notes-api` |
| Priority classes | `platform-critical`, `prod`, `staging` | |
| Service registration | `gitops/projects/<project>/services/<service>.yaml` | |
| Cluster profile | `clusters/<cluster>/profile.yaml` | `clusters/m1/profile.yaml` |
| Netbird peer / group | `k8s-<cluster>` / `platform-<cluster>` | `k8s-m1` / `platform-m1` |

Hostname labels are limited to 63 characters; with the limits above a
staging hostname stays well under it.
