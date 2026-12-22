# Add a service

**Intake:** phase `service` (`service.name`, `service.language`,
`service.sourcePath`, `service.exposed`, `service.port`,
`service.healthPath`, `service.database`, `service.memory`) for an existing
project.

## Steps

1. **Source repo** (skip for a mono-repo; add a folder instead):
   `gh repo create <org>/<service> --public --template <org>/template-service-<language>`,
   set properties `project=<project>`, `repo-kind=service`, topic
   `project-<project>`. Fill the service name in the callers
   (`pr.yml`/`main.yml`/`release.yml`) and `sonar-project.properties`.
   Mono-repo: add the three callers with `working-directory: <sourcePath>`
   and path filters; tags `<service>/vX.Y.Z`.
   The first `main` build creates `ghcr.io/<org>/<service>`; it is public
   because the org allows public packages (runbook 09). Check it:
   `gh api orgs/<org>/packages/container/<service> --jq .visibility`.
2. **SonarCloud:** the GitHub import creates project `<Owner>_<repo>` (case as
   on GitHub, e.g. `SM-Forge_hello`). Service repos analyse in CI (coverage), so
   switch **Automatic Analysis off** for it, with the token from Infisical
   `/github#SONAR_TOKEN` (never printed):
   `curl -fsS -u "$SONAR_TOKEN:" -X POST "https://sonarcloud.io/api/autoscan/activation?projectKey=<Owner>_<repo>&enable=false"`.
3. **Deployment repo:** `gh repo create <org>/<service>-cd --public --template <org>/template-service-cd`,
   properties `project=<project>`, `repo-kind=cd`. Create GitHub Environments
   `staging` and `prod` (prod: required reviewers `org.prodReviewers`).
   Fill `values/common.yaml`:

   ```yaml
   image: { repository: ghcr.io/<org>/<service> }
   containerPort: <service.port>
   probes: { path: <service.healthPath> }
   ingress: { enabled: <service.exposed> }
   database: { enabled: <service.database> }
   resources:
     requests: { memory: <request> }
     limits:   { memory: <limit> }
   env:
     LOG_FORMAT: json
   ```

   `values/staging.yaml`: `replicas: 0`, empty digest.
   `values/prod.yaml`: `replicas: 1`, empty digest.
4. **Secrets (user):** in Infisical project `<project>`, create folder
   `/<service>` in `staging` and `prod`; add app secrets there. If
   `service.database: true`, generate `DB_PASSWORD` per env without echoing:
   ```bash
   infisical secrets set DB_PASSWORD="$(openssl rand -hex 32)" \
     --projectId <id> --env staging --path /<service> --silent >/dev/null
   ```
   (repeat for `prod`). Hex, not base64: the chart builds `DATABASE_URL` from it
   and `+`/`/` would break the URL.
5. **Database** (`service.database: true`) — platform repo PR: add `<service>`
   to `databases:` in `gitops/projects/<project>/project.yaml`. The project
   baseline then creates, per env in `db-<env>`, the synced basic-auth secret
   `db-<project>-<service>` (from `/<service>#DB_PASSWORD`), a CNPG
   `DatabaseRole` and a `Database` `<project>_<service>` (reclaim: retain).
6. **DNS** (only if the Netbird zone has no wildcard): add A records for
   `<service>.<project>.<baseDomain>` and `<service>.<project>.<stagingLabel>.<baseDomain>`.
7. **Register the service** — platform repo PR:
   `gitops/projects/<project>/services/<service>.yaml`:

   ```yaml
   project: <project>
   service: <service>
   infisicalProjectId: <same as gitops/projects/<project>/project.yaml>   # app chart syncs /<service> with it
   chartVersion: <current components.appChart.chartVersion>
   environments: [staging, prod]
   ```

8. Merge; ArgoCD creates `<service>-staging` and `<service>-prod`
   (OutOfSync/Missing image until the first promotion — expected: the chart
   refuses to render without a digest, so the apps stay empty until then).
9. First release: follow `release-flow.md`.

## Verify

```bash
kubectl -n argocd get app <service>-staging <service>-prod
gh api repos/<org>/<service>/properties/values
gh api repos/<org>/<service>-cd/environments -q '.environments[].name'   # staging, prod
```
