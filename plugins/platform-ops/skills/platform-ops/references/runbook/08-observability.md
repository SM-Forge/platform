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
   - Store rule definitions as code in `platform/observability/alerts/`.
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
