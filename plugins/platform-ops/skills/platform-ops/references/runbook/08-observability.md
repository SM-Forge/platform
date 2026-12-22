# 08 — Observability and alerting

**Inputs:** `observability.*`, `cluster.name`, `components.observability`,
`resources.size`.

## Do

1. Application `platform-observability`: Grafana's **k8s-monitoring** chart
   (`https://grafana.github.io/helm-charts`, chart `k8s-monitoring`), namespace
   `observability`. Enable: cluster metrics (kubelet, cAdvisor,
   kube-state-metrics, node-exporter), pod logs, cluster events, annotation-based
   scraping (for apps with `metrics.enabled` and CNPG port 9187). Destinations:
   Grafana Cloud Prometheus + Loki, credentials from Secret `grafana-cloud`.
   Set `cluster.name: ${cluster.name}`. Keep total memory ≤ ~300 Mi
   (`resources.size: small`): single Alloy instance where the chart allows,
   drop high-cardinality metrics, scrape interval 60 s.
   *The chart's value structure changes between major versions — follow the
   pinned version's docs.*
   As built on m1 (chart 4.x): `gitops/platform/observability/values.yaml`;
   destinations are a **map** and read URL/user/token from Secret
   `grafana-cloud` (`secret.create: false`, `urlFrom: remote.kubernetes.secret…`);
   one collector `alloy` with presets `clustered, daemonset,
   filesystem-log-reader` (annotation autodiscovery requires `clustered`);
   the `InfisicalStaticSecret` is rendered via the chart's `extraObjects` in
   the root Application. Namespace `observability` stays without PSS
   `restricted` (node-exporter needs host access).
2. **Grafana Cloud (user, or agent via Grafana API with a scoped token):**
   - Contact point **Telegram** (bot token + chat id from
     `${observability.alerting.telegramRef}`).
   - Notification policy: `env=prod` and `severity=critical` → Telegram;
     `env=staging` → muted by default.
   - Alert rules from ADR 0011 (heartbeat lost, node memory, disk > 80 %,
     prod crash-loop, ArgoCD app degraded, cert expiry < 14 d, pg-prod down).
   - Store rule definitions as code in `observability/alerts/platform.yaml`
     and apply them with `scripts/apply-grafana-alerting.py` (folder, mute
     timing `always`, contact point, routes under the existing root policy
     matched on `cluster`, rule group). Needs a Grafana service account
     token (Editor) at `infisical:/platform/prod/grafana-api` (`URL`, `TOKEN`):
     ```bash
     SSL_CERT_FILE=/etc/ssl/cert.pem \
     infisical run --projectId <platform> --env prod --path /telegram -- \
     infisical run --projectId <platform> --env prod --path /grafana-api -- \
     python3 scripts/apply-grafana-alerting.py --cluster ${cluster.name} observability/alerts/platform.yaml
     ```
     Load `/grafana-api` **last**: its `TOKEN` variable otherwise confuses the
     inner `infisical run`. `SSL_CERT_FILE` only matters for python.org Python
     on macOS (no CA bundle).
   - Telegram test: `POST /apis/notifications.alerting.grafana.app/v1beta1/namespaces/<ns>/receivers/<name>/test`
     (the old `/api/alertmanager/.../receivers/test` returns 410).
   - k8s-monitoring v4: node-exporter needs `hostMetrics.linuxHosts`; ArgoCD
     and CNPG are scraped via `k8s.grafana.com/scrape` annotations,
     cert-manager via the `cert-manager` integration.
3. Import the Kubernetes and CloudNativePG dashboards.

## Verify

```bash
kubectl -n observability get pods                          # Running, memory within limits
kubectl top pods -n observability
```

- In Grafana Cloud Explore: `up{cluster="${cluster.name}"}` returns series;
  logs query `{cluster="${cluster.name}"}` returns lines.
- Send a **test notification** from the Telegram contact point → message received.
- Heartbeat test (with the user): `colima stop --profile ${host.colima.profile}`
  for 15 min → "heartbeat lost" arrives in Telegram; start it again.

## Undo

Delete the Application; remove the contact point / rules in Grafana Cloud.
