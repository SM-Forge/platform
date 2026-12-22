# 11 — Smoke test: first service, staging → prod

Proves the whole chain on a new cluster. **Inputs:** whole profile.

## Do

1. Create project `platform-demo` with `references/rulebook/add-a-project.md`
   (one Infisical project, `gitops/projects/platform-demo/project.yaml`).
2. Add service `hello` (template `typescript`, `database: true`) with
   `references/rulebook/add-a-service.md`.
3. Open a PR in `hello` → PR checks and Sonar pass → merge.
4. `main.yml` builds `sha-<short>` for every platform in `ci.platforms`;
   check the image index has both architectures:
   `docker buildx imagetools inspect ghcr.io/${org.name}/hello:sha-<short>`.
5. Tag `v0.1.0` → `release.yml` → `promote.yml` in `hello-cd` (staging) →
   commit on `values/staging.yaml`.
6. `kubectl -n platform-demo-staging scale deploy/hello --replicas=1`.
7. Promote to prod: run `promote.yml` in `hello-cd` with `environment=prod`;
   **the user approves** the `prod` environment deployment in GitHub.

## Verify

```bash
kubectl -n argocd get app hello-staging hello-prod          # Synced / Healthy
curl -s https://hello.platform-demo.stg.${dns.baseDomain}/health   # 200 (staging)
curl -s https://hello.platform-demo.${dns.baseDomain}/health       # 200 (prod)
kubectl -n platform-demo-prod get deploy hello -o jsonpath='{.spec.template.spec.containers[0].image}'
# == ghcr.io/<org>/hello@<same digest as values/staging.yaml>
```

- The app reads/writes its database (the template's `/health` checks the DB).
- Staging cannot reach `pg-prod` (step 07 isolation test).
- `kubectl -n platform-demo-staging scale deploy/hello --replicas=0` → after
  5 minutes ArgoCD has **not** scaled it back up.
- Rollback drill (needs **two** prod promotions; reverting the first one leaves
  an empty digest, which the chart refuses to render): `git revert` the last
  promote commit in `hello-cd` → prod returns to the previous digest.
- Metrics/logs for `hello` visible in Grafana Cloud.

## As built on SM-Forge (2026-12-22)

Passed: CI (gitleaks, lint/tests/Sonar, amd64+arm64 index), release → staging,
migration Job, DB health, Let's Encrypt on both hosts, prod approval, same digest
in prod, staging → `pg-prod` refused, manual scale kept, metrics + logs in Grafana.
What the first run fixed (now in the repos):

- Org policy `sha_pinning_required` also covers `SM-Forge/*`: callers pin
  `deployment-workflows` by full SHA (`# vX.Y.Z` for Renovate); internal refs too.
- Only GitHub, verified creators and `SM-Forge/*` actions run: the release
  retags through the registry API, not `setup-crane`.
- Sonar project key is `<Owner>_<repo>` (GitHub import); Automatic Analysis off
  for service repos (add-a-service step 2).
- App chart 0.1.1: migrations are a `Sync` hook at wave 0 (SA/secret -1,
  Deployment 1); a `PreSync` hook ran before its ServiceAccount existed.
- Images need a numeric `USER 65532` for `runAsNonRoot`.
- Migrations must retry the first connection (pod network starts late).
- Baseline NetworkPolicy `allow-from-monitoring` lets Alloy scrape project pods.

## Undo

Keep `platform-demo` as a permanent canary, or remove it with
`references/operations.md` → "Remove a project" (deletes its databases — ask first).
