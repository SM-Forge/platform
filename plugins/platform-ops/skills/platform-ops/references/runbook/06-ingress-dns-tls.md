# 06 — Ingress, DNS and TLS

**Inputs:** `ingress.*`, `dns.*`, `tls.*`, `access.*`, `components.ingress`,
`components.certManager`, `components.dns01Webhook`.

## Do

### 1. Ingress controller (`ingress.controller`)

- **traefik** (`ingress.exposure: hostPort`): Application `platform-ingress`,
  chart `traefik` from `https://traefik.github.io/charts`, namespace
  `ingress`. Values:
  ```yaml
  deployment: { kind: DaemonSet }
  ports:
    web:       { hostPort: 80, http: { redirections: { entryPoint: { to: websecure, scheme: https, permanent: true } } } }
    websecure: { hostPort: 443 }
  service: { enabled: false }          # reached via hostPort on the node's Netbird address
  ingressClass: { enabled: true, isDefaultClass: true, name: traefik }
  priorityClassName: platform-critical
  resources: { requests: { memory: 48Mi }, limits: { memory: 128Mi } }
  ```
  *Verify value keys against the pinned chart's `values.yaml`.*
- **ingress-nginx:** same idea (`controller.hostPort.enabled: true`, `kind: DaemonSet`).
- **aws-load-balancer** (eks): the AWS Load Balancer Controller chart, class `alb`.

### 2. cert-manager + issuers

- Application `platform-cert-manager` (pattern in step 04), `crds.enabled: true`.
- `tls.dns01.provider`:
  - **route53:** `ClusterIssuer` with `solvers[].dns01.route53` (region,
    hosted zone id, access key id + secret from `dns01-credentials`;
    IRSA on EKS instead of keys).
  - **porkbun-webhook:** chosen 2026-12-22: `octabits-io/cert-manager-webhook-porkbun`
    (Helm repo `https://porkbun.octabits.io`; maintained fork of Talinx; image
    cosign-signed by its release workflow — verify with `cosign verify` and
    `gh attestation verify` before bumping the digest). Install it as component
    `dns01Webhook` (pin image **digest**, read its code once, check it was
    updated recently). `ClusterIssuer` with `solvers[].dns01.webhook`
    (`groupName` + `solverName` as documented by the webhook, credentials
    from `dns01-credentials`). Run cert-manager's DNS-01 conformance test
    or at least the staging-issuer test below.
  - **cloudflare / acme-dns:** native cert-manager solvers.
- Two issuers: `letsencrypt-staging` (testing) and `letsencrypt` (real), in
  `gitops/platform/issuers` (with the `dns01-credentials` sync from
  `${tls.dns01.credentialsRef}`, project `${infisical.platformProjectId}`).
  **No ACME e-mail:** `ClusterIssuer` only takes it as plain text, it must not
  be in Git, and Let's Encrypt stopped expiry e-mails in 2025.
  `tls.acmeEmailRef` stays unused.
- cert-manager checks propagation with public resolvers only
  (`--dns01-recursive-nameservers-only`); the cluster never sees the Netbird zone.

### 3. DNS records (`dns.records.provider`)

- **netbird-zone (M1 default)** — outward-facing, confirm with the user:
  Netbird dashboard → Networking → DNS → Zones → add zone
  `${dns.baseDomain}`, distributed to `${access.netbird.allowedGroups}`.
  Add records pointing to the cluster peer's Netbird address:
  - `*.${dns.baseDomain}` (if wildcard records are accepted) → otherwise one
    A record per hostname, created by the `add-a-service` procedure or a Job
    using the Netbird API;
  - `argocd.${dns.baseDomain}`.
  The zone name must not collide with the Netbird peer DNS domain.
- **porkbun / route53:** A record `*.${dns.baseDomain}` → the peer's Netbird
  address (public record, private address).
- **manual:** the user creates records; the agent lists them.

### 4. ArgoCD ingress

`argocd.${dns.baseDomain}`, class `traefik`, annotation
`cert-manager.io/cluster-issuer: letsencrypt`.

## Verify

```bash
kubectl -n ingress get pods -o wide                         # Running on the node
kubectl get clusterissuer                                   # READY True for both
# test certificate with the staging issuer first
kubectl -n cert-manager get certificate,challenge -A
dig +short argocd.${dns.baseDomain}                          # Netbird address (from a Netbird device)
curl -sSI https://argocd.${dns.baseDomain} | head -1         # HTTP/2 200, no TLS error
```

From a device not in Netbird: the name does not resolve (netbird-zone) or the
connection times out (public record).

## Undo

Delete the Applications/issuers; remove the DNS zone or records (ask first).
