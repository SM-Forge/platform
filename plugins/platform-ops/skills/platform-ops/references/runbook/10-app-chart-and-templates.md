# 10 — Shared app chart and repo templates

Once per org. **Inputs:** `org.name`, `components.appChart`.

## Do

### 1. `charts` repo → `oci://ghcr.io/${org.name}/charts/app`

`charts/app/values.yaml` — the contract every `-cd` repo fills in:

```yaml
global:                       # injected by ArgoCD from the cluster profile — never set in -cd repos
  env: ""                     # staging | prod
  project: ""
  baseDomain: ""
  stagingLabel: stg
  ingressClassName: ""
  clusterIssuer: letsencrypt
  priorityClassName: ""
  database: { host: "", port: 5432 }
  infisical: { hostAPI: "", authRef: "" }

nameOverride: ""              # default: the service name (= release name minus -<env>)
image:
  repository: ""              # ghcr.io/<org>/<service>
  digest: ""                  # sha256:…  (written by promote.yml)
  tag: ""                     # human-readable only
replicas: 1
containerPort: 8080
command: []
args: []
env: {}                       # plain, non-secret variables
secrets:
  enabled: true               # sync Infisical /<service> (project=global.project, env=global.env) → Secret <service>-env, envFrom
database:
  enabled: false              # adds DATABASE_* env + DATABASE_URL from Secret db-<project>-<service>
  name: ""                    # default <project>_<service>
migrations:
  enabled: false              # ArgoCD PreSync Job running migrations.command with the same image
  command: []
ingress:
  enabled: true
  host: ""                    # default <service>.<project>[.<stagingLabel>].<baseDomain>
  path: /
probes:
  path: /health
  initialDelaySeconds: 10
resources:
  requests: { cpu: 25m, memory: 128Mi }
  limits:   { memory: 256Mi } # no CPU limit (avoids throttling on a small node)
metrics:
  enabled: false              # adds prometheus.io/scrape annotations
  path: /metrics
podSecurityContext: { runAsNonRoot: true, seccompProfile: { type: RuntimeDefault } }
securityContext: { allowPrivilegeEscalation: false, readOnlyRootFilesystem: true, capabilities: { drop: [ALL] } }
tmpDirs: [/tmp]               # emptyDir mounts for writable paths
extraManifests: []
```

Templates: Deployment (image by digest: `repository@digest`), Service,
Ingress (TLS secret `<host>-tls`), Infisical sync resource, migration Job
(`argocd.argoproj.io/hook: PreSync`, `hook-delete-policy: BeforeHookCreation`),
ServiceAccount (`automountServiceAccountToken: false`), checksum annotations.
The chart **fails rendering** (`required`/`fail`) when `image.digest` is
empty, when `resources.limits.memory` is missing, or when `global.env` is not
`staging`/`prod`.

CI for `charts`: `helm lint`, `helm template` with test values per env,
`kubeconform -strict`, chart-testing; release on tag `app-vX.Y.Z` with
`helm push` to GHCR. Write the first version to
`components.appChart.chartVersion` in every profile.

### 2. Template repos (mark as *Template repository*)

- `template-service-typescript`, `-python`, `-go`, `-java`: minimal HTTP app
  with `/health` and `/metrics`, multi-stage Dockerfile on a distroless or
  slim **multi-arch** base image, non-root user, `.github/workflows/{pr,main,release}.yml`
  calling `deployment-workflows@v1`, `renovate.json`, `sonar-project.properties`
  placeholder, README with the "add-a-service" checklist link.
  Java template: `JAVA_TOOL_OPTIONS=-XX:MaxRAMPercentage=75`.
- `template-service-cd`: `values/common.yaml`, `values/staging.yaml`
  (`replicas: 0`, empty digest), `values/prod.yaml`,
  `.github/workflows/promote.yml` (calls `deployment-workflows/promote.yml@v1`),
  CODEOWNERS, `renovate.json`.

### As built on SM-Forge (2026-12-22)

- `global.infisicalProjectId` (not `global.infisical.*`): passed by the
  services ApplicationSet from the service file; the Infisical auth ref is
  fixed to `infisical/cluster` by the admission policy (ADR 0016).
- Secrets sync → Secret `<service>-env` (envFrom); Deployment annotated
  `secrets.infisical.com/auto-reload`. `DATABASE_PASSWORD` = key `DB_PASSWORD`
  of that Secret; `DATABASE_URL` is assembled with `$(VAR)` references.
- Pods behind an Ingress get `platform/ingress: "true"` (baseline NetworkPolicy);
  metrics use `k8s.grafana.com/*` annotations (Alloy), not `prometheus.io/*`.
- CI: lint + render every `ci/*.yaml` + `kubeconform -strict` (CRDs skipped) +
  a negative render without digest. No chart-testing (no cluster in CI).
- Templates: `template-service-typescript`, `template-service-java`,
  `template-service-cd` (Python/Go with their CI later). Service callers use
  `service-name: ${{ github.event.repository.name }}`, so nothing to fill in
  the workflows. Templates do not copy rulesets or Environments: add-a-service
  creates them.

## Verify

```bash
helm show chart oci://ghcr.io/${org.name}/charts/app --version ${components.appChart.chartVersion}
gh repo list ${org.name} --json name,isTemplate -q '.[] | select(.isTemplate) | .name'
```

## Undo

Delete the chart version from GHCR only if nothing references it.
