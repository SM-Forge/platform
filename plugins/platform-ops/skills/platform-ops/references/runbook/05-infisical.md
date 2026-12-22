# 05 — Infisical operator

**Inputs:** `infisical.siteUrl`, `secrets.machineIdentityRef`,
`components.infisicalOperator`.

## Do

1. Enable the component in the root chart: Application `platform-infisical`,
   chart `secrets-operator` from `https://dl.cloudsmith.io/public/infisical/helm-charts/helm/charts/`,
   version `${components.infisicalOperator.chartVersion}`, namespace
   `infisical`, memory limit 128 Mi, `defaultResourcesHelmHooks: false`.
   The chart (v0.11.x) has no `priorityClassName` value: the operator runs at
   default priority. *Verify the chart repo URL and name against upstream docs.*

2. **The one hand-made secret** (the key to everything else). The **user**
   runs this, reading the values from `${secrets.machineIdentityRef}`:

   ```bash
   kubectl create namespace infisical --dry-run=client -o yaml | kubectl apply -f -
   # works in zsh and bash (zsh's `read -p` means coprocess)
   printf 'clientId: '; read -r ID; printf 'clientSecret: '; stty -echo; read -r SECRET; stty echo; echo
   kubectl -n infisical create secret generic universal-auth-credentials \
     --from-literal=clientId="$ID" --from-literal=clientSecret="$SECRET"
   unset ID SECRET
   ```

3. **Shared auth/connection resources** in `gitops/platform/infisical/`
   (a small chart, second source of `platform-infisical`; names `cluster`):
   one cluster-wide authentication resource using Universal Auth with
   `credentialsRef: infisical/universal-auth-credentials` and host
   `${infisical.siteUrl}`. Use the operator's current API (v1beta1
   `InfisicalAuth` / connection + `InfisicalStaticSecret`; the v1alpha1
   `InfisicalSecret` is deprecated). *Verify field names against upstream docs
   for the pinned version.*

   **Isolation (ADR 0016):** the root chart ships the ValidatingAdmissionPolicy
   `infisical-project-isolation`; app namespaces may only sync their own
   project/env into themselves.

4. **Platform secrets** synced from the Infisical project `platform`, each
   added by the step that uses it (06: `dns01-credentials`, `acme`;
   08: `grafana-cloud`, `telegram`):

   | Kubernetes Secret | Namespace | Infisical path |
   |---|---|---|
   | `dns01-credentials` | `cert-manager` | `${tls.dns01.credentialsRef}` |
   | `grafana-cloud` | `observability` | `${observability.grafanaCloud.credentialsRef}` |
   | `telegram` | `observability` | `${observability.alerting.telegramRef}` |
   | `acme` | `cert-manager` | `${tls.acmeEmailRef}` |

5. **App secrets** are rendered by the app chart (step 10): one sync resource
   per service and env, scope `project=<project>`, `env=<env>`,
   `path=/<service>`, target Secret `<service>-env`, auto-reload on change.

## Verify

```bash
kubectl -n infisical get pods                                   # Running
kubectl get validatingadmissionpolicy infisical-project-isolation -o jsonpath='{.status.typeChecking}'   # no warnings
```

- **Auth works:** a temporary `InfisicalStaticSecret` in `infisical` that syncs
  `/acme` from project `platform`, env `prod` into Secret `verify-acme`;
  `kubectl get secret -n infisical verify-acme -o jsonpath='{.data}' | jq 'keys'`
  shows `EMAIL` (key names only). Delete both afterwards.
- **Isolation works:** in a temporary namespace labelled
  `platform/project=verify`, `platform/env=prod`,
  `platform/infisical-project-id=<some id>`, `kubectl apply --dry-run=server`
  of an `InfisicalStaticSecret` is **denied** for: another projectId, another
  env, a `projectSlug`, another auth ref, a target in another namespace, and an
  `InfisicalAuth`; and **admitted** for the namespace's own project/env.

## Undo

Delete the Application; Kubernetes Secrets already created stay until deleted.
Revoke the machine identity's client secret in Infisical if it leaked.
