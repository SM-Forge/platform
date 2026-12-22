# Add a project

A project groups repos (like a GitLab group) and gets `<project>-staging` and
`<project>-prod`.

**Intake:** phase `project` in `assets/intake/questions.yaml`
(`project.name`, `project.description`, `project.environments`,
`project.repoLayout`).

## Steps

1. **GitHub (outward-facing — confirm):** add `<project>` to the allowed
   values of the org custom property `project`.
2. **Infisical (user):** create project `<project>` with environments
   `staging` and `prod`; grant the cluster machine identity read access.
3. **Platform repo PR:** `gitops/projects/<project>/project.yaml`:

   ```yaml
   name: <project>
   description: <one line>
   environments: [staging, prod]      # subset of cluster.environments
   infisicalProjectId: <id>           # not secret
   quota:                             # optional overrides of resources.namespaceQuota
     staging: 1Gi
     prod: 1536Mi
   ```

   ArgoCD's `projects` ApplicationSet creates the AppProject, namespaces,
   LimitRange, ResourceQuota and NetworkPolicies.
4. If `project.repoLayout: mono`, create the mono-repo `<project>` from the
   matching template now (properties `project=<project>`, `repo-kind=service`).
5. **DNS (`dns.records.provider: netbird-zone`; user, outward-facing):** in
   the Netbird zone `${dns.baseDomain}`, add A records `*.<project>` and
   `*.<project>.${dns.stagingLabel}` → the cluster peer's Netbird address.
   Netbird's `*` matches one label only, so the zone-level wildcard does not
   cover `<service>.<project>.…`.

## Verify

```bash
kubectl get ns <project>-staging <project>-prod --show-labels
kubectl -n <project>-prod get resourcequota,limitrange,networkpolicy
kubectl -n argocd get appproject <project>
```

## Remove a project

See `references/operations.md` → "Remove a project" (destructive).
