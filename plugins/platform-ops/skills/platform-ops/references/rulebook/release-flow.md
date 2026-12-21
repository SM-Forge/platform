# Release flow

```text
feature branch ──PR──► main ──tag vX.Y.Z──► staging ──approve──► prod
   pr.yml            main.yml          release.yml            promote.yml (prod)
   test + Sonar      build multi-arch  re-tag digest,         copies staging digest,
   build (no push)   push sha-<7>      dispatch promote.yml   needs reviewer approval
```

With `ci.stagingTrigger: main`, every merge to main goes to staging and tags
are only used for prod-worthy versions.

## Day to day

1. Branch, commit (Conventional Commits recommended), open a PR. Checks:
   lint, tests, coverage, SonarCloud quality gate, gitleaks, image build.
2. Merge → `main.yml` pushes `ghcr.io/<org>/<service>:sha-<7>` (multi-arch).
3. Release to staging:
   ```bash
   git tag v1.4.0 && git push origin v1.4.0        # mono-repo: <service>/v1.4.0
   ```
   `release.yml` re-tags the same digest `v1.4.0` and dispatches
   `<service>-cd/promote.yml` (`environment=staging`). ArgoCD syncs within
   ~2 minutes.
4. Test on staging:
   ```bash
   kubectl -n <project>-staging scale deploy/<service> --replicas=1
   # https://<service>.<project>.stg.s.mustapha.fyi
   kubectl -n <project>-staging scale deploy/<service> --replicas=0   # when done
   ```
5. Promote to prod: `gh workflow run promote.yml -R <org>/<service>-cd -f environment=prod`,
   then approve in GitHub (Actions → the run → *Review deployments*). The
   workflow copies the digest from `values/staging.yaml` to `values/prod.yaml`.

## Rollback

- **Prod:** revert the promotion commit in `<service>-cd`:
  `git revert <sha> && git push` (goes through a PR if `main` requires it).
  ArgoCD deploys the previous digest.
- **Staging:** re-run promote with an older digest (from the GHCR tag list).
- Database migrations must be backward compatible for one release
  (expand → migrate → contract), otherwise a rollback breaks.

## Hotfix

Branch from the tag, fix, PR to `main`, tag `vX.Y.Z+1`. Same path; there is no
staging bypass.
