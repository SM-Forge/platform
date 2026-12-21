# ADR 0011 — Observability: Alloy → Grafana Cloud → Telegram

- **Status:** Accepted (2026-12-21)

## Context

A self-hosted Prometheus + Loki + Grafana stack needs ~1.5 GB RAM, which the
M1 cannot spare. The user wants monitoring "if the infra allows it" and uses
Telegram for notifications.

## Decision

- **Grafana Cloud free tier** stores metrics and logs; dashboards and alerting
  run there. (Check the current free-tier limits at setup; keep label
  cardinality low.)
- **In the cluster:** only **Grafana Alloy**, installed with Grafana's
  Kubernetes monitoring Helm chart (namespace `observability`), collecting:
  node and kubelet/cAdvisor metrics, kube-state-metrics, pod logs, Kubernetes
  events, and Postgres metrics exposed by CNPG. Memory limit ~256 Mi.
- **Apps** expose Prometheus metrics on `/metrics` (opt-in via chart value
  `metrics.enabled`) and log JSON to stdout.
- **Alerting** (Grafana Cloud alert rules, contact point **Telegram** bot,
  credentials at `observability.alerting.telegramRef`):

  | Alert | Condition |
  |---|---|
  | Heartbeat lost | no data from the cluster for 10 min (catches a dead M1) |
  | Node memory | > 90 % for 10 min |
  | Disk | VM disk > 80 % |
  | Prod pod crash-looping | restarts > 3 in 15 min in `*-prod` |
  | ArgoCD app degraded / out of sync | > 15 min |
  | Certificate expiry | < 14 days |
  | Postgres down | `pg-prod` not ready for 5 min |

- Alerts are labelled `env=prod|staging`; staging alerts are silenced
  by default (staging is usually scaled to 0).

## Alternatives

- **kube-prometheus-stack in-cluster** — too much RAM on 8 GB; fine on a
  larger target (`resources.size: large`) if ever needed.
- **No monitoring** — a dead M1 would go unnoticed.

## Consequences

- Monitoring data leaves the machine (Grafana Cloud); no secrets are in logs
  (rule in `references/rulebook/rules.md`).
- Dashboards and alert rules should be kept as code in the `platform` repo
  (`observability/`) and applied with the Grafana API/Terraform later.
