# 02c — Provision: AWS EKS

> **Status: NOT YET TESTED — design level.** An agent must tell the user this
> page has never been executed and agree on an approach (eksctl or Terraform)
> before running anything. Everything here costs money: confirm budgets.

**Inputs:** `host.eks.*`, `cluster.*`, `storage.class`, `ingress.*`, `postgres.mode`.

## What must exist after this step

- An EKS cluster in `${host.eks.region}`, one managed node group of
  `${host.eks.nodeInstanceType}` (arm64/Graviton is fine: images are multi-arch).
- **EBS CSI driver** add-on and a default StorageClass `${storage.class}` (gp3).
- **IRSA / Pod Identity** roles for: cert-manager (Route 53 DNS-01),
  AWS Load Balancer Controller, optionally External DNS.
- **AWS Load Balancer Controller** installed by ArgoCD as the `ingress`
  component (step 06), not by hand.
- If `postgres.mode: external`: an RDS PostgreSQL instance per environment (or one
  instance holding both environments' databases), reachable only from the cluster's
  security group; master credentials in Infisical; host at
  `${postgres.external.hostRef}`.
- API endpoint: private + public restricted to your IPs, or private only with
  Netbird routing peer — decide at intake.
- Kubeconfig on the admin laptop via `aws eks update-kubeconfig`.

## Differences in later steps

- 03 Netbird: optional (routing peer pod) or skipped when `access.mode: public`.
- 06: ingress class `alb`; DNS records in Route 53; certificates may come from
  cert-manager (Route 53 DNS-01) or ACM on the ALB.
- 07: with `external`, skip CNPG; create roles/databases with a Job.
- Quotas and limits (ADR 0012): use the `resources.size: large` preset.

## Verify

`kubectl get nodes`, `kubectl get sc` (gp3 default), `kubectl -n kube-system get deploy`.

## Undo

Delete the cluster with the same tool that created it (**destructive, costs stop**).
