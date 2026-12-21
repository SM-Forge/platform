# platform-ops plugin

One Agent Skill, `platform-ops`, that builds and operates the GitOps
Kubernetes platform: K3s (MacBook/Colima, Linux VPS) or EKS, ArgoCD, a shared
Helm app chart with one `-cd` repo per service, CloudNativePG, Infisical,
Netbird, cert-manager and Grafana Cloud.

The skill always runs a configuration intake, validates the cluster profile
and waits for your confirmation before changing anything. Cluster data
(`clusters/`, `gitops/`) lives in the `platform` repo; the procedure, decision
records, questions and schema live in `skills/platform-ops/`.

Install: see the repository README.
