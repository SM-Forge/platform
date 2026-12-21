# Rules

Breaking one of these needs a new ADR, not an exception.

## Git and repos

1. Every repo has the custom properties `project` and `repo-kind` set.
2. Every deployable service has exactly one `<service>-cd` repo.
3. `main` is protected; changes go through PRs with green checks.
4. Nothing secret or personal is committed (ADR 0013): no secrets, IPs,
   e-mails, kubeconfigs, setup keys. Use references.
5. Third-party GitHub Actions are pinned by commit SHA; Helm charts and base
   images by exact version or digest.

## Deployments

6. The cluster is changed only through ArgoCD. Manual `kubectl` edits are
   for debugging and get reverted (exception: staging replicas).
7. Images are deployed **by digest**, never by mutable tag.
8. Prod only receives a digest that is currently in staging, through
   `promote.yml` with reviewer approval.
9. Every container sets memory requests and limits, readiness and liveness
   probes, runs as non-root.
10. Staging services stay at 0 replicas when not in use.

## Data and secrets

11. One database and one role per service, named `<project>_<service>`; a
    service never connects to another service's database.
12. Secrets live in Infisical at `<project>` / `<env>` / `/<service>/KEY`.
    Never in Git, GitHub secrets (except CI's own), chat or logs.
13. Apps log JSON to stdout and never log secrets, tokens or personal data.

## Network

14. Apps are private (Netbird) unless an ADR says otherwise.
15. NetworkPolicies are default-deny; open only what a service needs, in its
    `-cd` values (`extraManifests`) with a comment.

## Change management

16. New setting → intake question + schema + profile templates in one PR.
17. New decision → new ADR; superseded ADRs keep their text.
18. Destructive or outward-facing operations need an explicit yes from the
    owner, every time.
