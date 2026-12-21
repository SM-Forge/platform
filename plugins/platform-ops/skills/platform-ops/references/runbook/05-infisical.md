# 05 — Infisical operator

**Inputs:** `infisical.siteUrl`, `secrets.machineIdentityRef`,
`components.infisicalOperator`.

## Do

1. Enable the component in the root chart: Application `platform-infisical`,
   chart `secrets-operator` from `https://dl.cloudsmith.io/public/infisical/helm-charts/helm/charts/`,
   version `${components.infisicalOperator.chartVersion}`, namespace
   `infisical`, `priorityClassName: platform-critical`, memory limit 128 Mi.
   *Verify the chart repo URL and name against upstream docs.*

2. **The one hand-made secret** (the key to everything else). The **user**
   runs this, reading the values from `${secrets.machineIdentityRef}`:

   ```bash
   kubectl create namespace infisical --dry-run=client -o yaml | kubectl apply -f -
   read -r -p 'clientId: ' ID; read -r -s -p 'clientSecret: ' SECRET; echo
   kubectl -n infisical create secret generic universal-auth-credentials \
     --from-literal=clientId="$ID" --from-literal=clientSecret="$SECRET"
   unset ID SECRET
   ```

3. **Shared auth/connection resources** in `gitops/platform/infisical/`:
   one cluster-wide authentication resource using Universal Auth with
   `credentialsRef: infisical/universal-auth-credentials` and host
   `${infisical.siteUrl}`. Use the operator's current API (v1beta1
   `InfisicalAuth` / connection + `InfisicalStaticSecret`; the v1alpha1
   `InfisicalSecret` is deprecated). *Verify field names against upstream docs
   for the pinned version.*

4. **Platform secrets** synced from the Infisical project `platform`:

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
kubectl get secret -n cert-manager dns01-credentials -o jsonpath='{.data}' | jq 'keys'   # key NAMES only
kubectl get secret -n observability grafana-cloud -o jsonpath='{.data}' | jq 'keys'
```

Check the sync resources' status conditions report success
(`kubectl get <kind> -A` then `kubectl describe`).

## Undo

Delete the Application; Kubernetes Secrets already created stay until deleted.
Revoke the machine identity's client secret in Infisical if it leaked.
