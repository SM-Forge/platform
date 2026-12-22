# 04 — ArgoCD bootstrap and project baseline

**Inputs:** `cluster.name`, `cluster.environments`, `components.argocd`,
`resources.*`, `dns.baseDomain`, `org.name`.

After this step, ArgoCD manages everything — including itself.

## Do

### 1. Create the GitOps skeleton in the `platform` repo

```text
gitops/
  bootstrap/root-${cluster.name}.yaml
  root/                       # Helm chart, values = clusters/<cluster>/profile.yaml
    Chart.yaml
    templates/
      _helpers.tpl
      platform-apps.yaml      # one Application per enabled component
      applicationset-projects.yaml
      applicationset-services.yaml
      priorityclasses.yaml
  platform/<component>/values.yaml     # argocd, ingress, cert-manager, …
  project-baseline/           # Helm chart: Namespace×env, LimitRange, ResourceQuota, NetworkPolicies, AppProject
  projects/                   # empty for now (rulebook/add-a-project.md)
```

Pin each upstream chart when its Application is added: write the version
chosen that day into `components.<x>.chartVersion` (replace `PIN_AT_INSTALL`).
`platform-apps.yaml` gets only the `argocd` block in this step; steps 05–08 each
add their component's block, so nothing installs before its own step.

**`gitops/bootstrap/root-${cluster.name}.yaml`**

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: root
  namespace: argocd
  finalizers: [resources-finalizer.argocd.argoproj.io]
spec:
  project: default
  source:
    repoURL: https://github.com/${org.name}/platform
    targetRevision: main
    path: gitops/root
    helm:
      valueFiles:
        - ../../clusters/${cluster.name}/profile.yaml
  destination: { server: https://kubernetes.default.svc, namespace: argocd }
  syncPolicy:
    automated: { prune: true, selfHeal: true }
```

**`gitops/root/templates/platform-apps.yaml`** (pattern — one block per component):

```yaml
{{- $c := .Values.components }}
{{- if $c.certManager.enabled }}
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: platform-cert-manager
  namespace: argocd
  annotations: { argocd.argoproj.io/sync-wave: "-20" }
spec:
  project: default
  sources:
    - repoURL: https://charts.jetstack.io
      chart: cert-manager
      targetRevision: {{ $c.certManager.chartVersion | quote }}
      helm:
        valueFiles: [$platform/gitops/platform/cert-manager/values.yaml]
        valuesObject:
          crds: { enabled: true }
          global: { priorityClassName: platform-critical }
    - repoURL: https://github.com/{{ .Values.org.name }}/platform
      targetRevision: main
      ref: platform
  destination: { server: https://kubernetes.default.svc, namespace: cert-manager }
  syncPolicy:
    automated: { prune: true, selfHeal: true }
    syncOptions: [CreateNamespace=true, ServerSideApply=true]
{{- end }}
```

Sync waves: priority classes `-30`, cert-manager / infisical / cnpg `-20`,
ingress `-10`, issuers and Postgres clusters `0`, observability `5`,
ApplicationSets `10`.

**`gitops/root/templates/priorityclasses.yaml`**: `platform-critical` (100000),
`prod` (1000), `staging` (100, `preemptionPolicy: Never`) — ADR 0012.

**`gitops/root/templates/applicationset-services.yaml`** (shape):

```yaml
apiVersion: argoproj.io/v1alpha1
kind: ApplicationSet
metadata: { name: services, namespace: argocd }
spec:
  goTemplate: true
  goTemplateOptions: ["missingkey=error"]
  generators:
    - matrix:
        generators:
          - git:
              repoURL: https://github.com/{{ .Values.org.name }}/platform
              revision: main
              files: [{ path: "gitops/projects/*/services/*.yaml" }]
          - list:
              elements:
              {{- range .Values.cluster.environments }}
                - env: {{ . }}
              {{- end }}
  template:
    metadata:
      name: '{{`{{.service}}-{{.env}}`}}'
    spec:
      project: '{{`{{.project}}`}}'
      sources:
        - repoURL: ghcr.io/{{ .Values.org.name }}/charts
          chart: app
          targetRevision: '{{`{{.chartVersion}}`}}'
          helm:
            valueFiles:
              - '$values/values/common.yaml'
              - '$values/values/{{`{{.env}}`}}.yaml'
            valuesObject: { }   # cluster-derived values injected here: see below
        - repoURL: 'https://github.com/{{ .Values.org.name }}/{{`{{.service}}`}}-cd'
          targetRevision: main
          ref: values
      destination:
        server: https://kubernetes.default.svc
        namespace: '{{`{{.project}}-{{.env}}`}}'
      syncPolicy:
        automated: { prune: true, selfHeal: true }
        syncOptions: [RespectIgnoreDifferences=true]
      ignoreDifferences:
        - group: apps
          kind: Deployment
          jsonPointers: [/spec/replicas]     # applied to staging only: use templatePatch
```

Cluster-derived values passed to the app chart (`valuesObject`, rendered by
the root chart from the profile): `global.env`, `global.project`,
`global.baseDomain`, `global.stagingLabel`, `global.ingressClassName`,
`global.storageClass`, `global.clusterIssuer: letsencrypt`,
`global.priorityClassName: <env>`, `global.database.host:
pg-<env>-rw.db-<env>.svc`, `global.infisical.*`. Use `templatePatch` to add
`ignoreDifferences` only when `env == staging` and to skip environments a
service file excludes (`environments:` list in the service file).

*Verify against upstream docs:* ApplicationSet matrix + git files generator,
`templatePatch`, and multi-source with an OCI Helm repo (`repoURL` without
`oci://`, repository registered with `enableOCI: "true"`) for the pinned
ArgoCD version.

**`gitops/project-baseline`** renders, for one project and each env in
`project.yaml`: Namespace `<project>-<env>` (labels `platform/project`,
`platform/env`, `pod-security.kubernetes.io/enforce: restricted`),
LimitRange, ResourceQuota (`resources.namespaceQuota.<env>`), NetworkPolicies
(ADR 0012), and the AppProject `<project>`.

### 2. Install ArgoCD once by hand (bootstrap)

`gitops/platform/argocd/values.yaml` (slim, `resources.size: small`):

```yaml
dex: { enabled: false }
notifications: { enabled: false }
configs:
  params:
    server.insecure: true          # TLS terminates at the ingress
  cm:
    timeout.reconciliation: 120s   # Git poll interval (no webhooks: private cluster)
global:
  priorityClassName: platform-critical
controller: { resources: { requests: { memory: 256Mi }, limits: { memory: 512Mi } } }
repoServer: { resources: { requests: { memory: 128Mi }, limits: { memory: 384Mi } } }
server: { resources: { requests: { memory: 64Mi }, limits: { memory: 192Mi } } }
applicationSet: { resources: { requests: { memory: 64Mi }, limits: { memory: 128Mi } } }
redis: { resources: { requests: { memory: 32Mi }, limits: { memory: 128Mi } } }
```

```bash
# ArgoCD pods use priorityClassName platform-critical: create the classes first
# (the root app adopts them afterwards).
helm template root gitops/root -f clusters/${cluster.name}/profile.yaml \
  -s templates/priorityclasses.yaml | kubectl apply -f -
helm repo add argo https://argoproj.github.io/argo-helm
helm upgrade --install argocd argo/argo-cd -n argocd --create-namespace \
  --version ${components.argocd.chartVersion} -f gitops/platform/argocd/values.yaml
kubectl apply -f gitops/bootstrap/root-${cluster.name}.yaml
```

The root chart also renders an `argocd` Application with the same chart,
version and values, so ArgoCD now manages its own upgrades.

### 3. Admin password

```bash
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d | pbcopy
```

The **user** logs in (after step 06, at `https://argocd.${dns.baseDomain}`;
before that with `kubectl -n argocd port-forward svc/argocd-server 8080:80`),
changes the password, stores it in their password manager; then
`kubectl -n argocd delete secret argocd-initial-admin-secret`.

## Verify

```bash
kubectl -n argocd get pods                               # all Running
kubectl -n argocd get applications                       # root + platform-* Synced/Healthy (some wait for later steps)
kubectl get priorityclass platform-critical prod staging
# Network policies are enforced by K3s (embedded controller):
kubectl create ns np-test && kubectl -n np-test run a --image=busybox:1.36 --restart=Never -- sleep 3600
kubectl -n np-test apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: { name: deny-all }
spec: { podSelector: {}, policyTypes: [Egress] }
EOF
kubectl -n np-test exec a -- wget -T 3 -qO- https://example.com && echo "NOT ENFORCED" || echo "enforced"
kubectl delete ns np-test
grep -c PIN_AT_INSTALL clusters/${cluster.name}/profile.yaml   # 0 once step 10 pins appChart (platform components: after step 08)
```

## Undo

`kubectl delete -f gitops/bootstrap/root-${cluster.name}.yaml` (cascades and
**removes all platform components** — ask first), `helm uninstall argocd -n argocd`.
