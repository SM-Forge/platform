# Architecture Decision Records

One file per decision. Each ADR separates the **decision** (portable) from its
**implementation per target** (driven by `clusters/<cluster>/profile.yaml`).

Format: Status · Context · Decision · Per target · Alternatives · Consequences.
To change a decision, add a new ADR that supersedes the old one; set the old
one's status to `Superseded by NNNN`. Never rewrite history.

| # | Decision | Status |
|---|---|---|
| [0001](0001-portable-core-and-cluster-profiles.md) | Portable core + one profile per cluster | Accepted |
| [0002](0002-host-k3s-in-colima.md) | M1 host: K3s in a Colima VM (containerd) | Accepted |
| [0003](0003-gitops-with-argocd.md) | GitOps with ArgoCD, app-of-apps, ApplicationSets | Accepted |
| [0004](0004-projects-environments-namespaces.md) | Projects, environments and namespaces | Accepted |
| [0005](0005-cd-repos-and-shared-helm-chart.md) | One `-cd` repo per service + shared Helm chart | Accepted |
| [0006](0006-shared-postgresql.md) | Shared PostgreSQL per environment (CloudNativePG) | Accepted |
| [0007](0007-secrets-with-infisical.md) | Secrets in Infisical, synced by its operator | Accepted |
| [0008](0008-private-access-with-netbird.md) | Private access through Netbird | Accepted |
| [0009](0009-dns-and-tls.md) | DNS names and TLS certificates | Accepted (DNS-01 provider open) |
| [0010](0010-ci-cd-pipeline.md) | CI/CD: reusable workflows, multi-arch, digest promotion | Accepted |
| [0011](0011-observability-and-alerting.md) | Observability: Alloy → Grafana Cloud → Telegram | Accepted |
| [0012](0012-resource-budget-and-isolation.md) | Resource budget and isolation | Accepted |
| [0013](0013-public-repositories.md) | Public repositories and what may be committed | Accepted |
| [0014](0014-agent-driven-intake.md) | Agent-driven intake before implementation | Accepted (amended by 0015) |
| [0015](0015-distribute-as-agent-skill.md) | Distribute the procedure as an Agent Skill | Accepted |
| [0016](0016-infisical-isolation-admission-policy.md) | Infisical isolation with an admission policy | Accepted (amends 0007) |
| [0017](0017-colima-bridged-network.md) | Colima VM on bridged networking | Accepted (amends 0002) |
