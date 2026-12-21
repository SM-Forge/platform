# Operations cheat sheet

Context: `export KUBECONFIG=~/.kube/<cluster>.yaml` (over Netbird).

## Health

```bash
kubectl get nodes; kubectl top nodes
kubectl top pods -A --sort-by=memory | head -20
kubectl -n argocd get applications            # anything not Synced/Healthy?
kubectl get certificate -A                    # READY True
kubectl get cluster -A                        # CNPG: healthy
colima list                                   # M1: VM running (on the Mac)
df -h ; colima ssh --profile platform -- df -h /    # host and VM disk
```

## Staging on/off

```bash
kubectl -n <project>-staging scale deploy --all --replicas=1     # whole project
kubectl -n <project>-staging scale deploy/<service> --replicas=0
```

ArgoCD ignores staging replicas, so this sticks.

## Logs and debugging

```bash
kubectl -n <ns> logs deploy/<service> -f --since=10m
kubectl -n <ns> describe pod <pod>                  # OOMKilled? probe failures?
kubectl get events -A --sort-by=.lastTimestamp | tail -30
kubectl -n argocd get app <service>-<env> -o yaml | yq '.status.conditions'
```

Long-term logs and metrics: Grafana Cloud (`{cluster="<cluster>", namespace="<ns>"}`).

## Force a sync / refresh

```bash
kubectl -n argocd annotate app <name> argocd.argoproj.io/refresh=hard --overwrite
```

## Rollback

`git revert` the digest commit in `<service>-cd` (see `rulebook/release-flow.md`).

## Database access

```bash
kubectl -n db-<env> exec -it pg-<env>-1 -c postgres -- psql -U postgres -d <project>_<service>
kubectl -n db-<env> port-forward svc/pg-<env>-rw 5432:5432    # then a local client
```

## Rotate a secret

Change it in Infisical → the operator resyncs (≤ its resync interval) → the
pod restarts (auto-reload). DB password: change in Infisical; the synced
secret in `db-<env>` updates and CNPG applies it to the role.

## Restart after a power loss (M1)

1. Log in on the Mac (`manual-login`) — Colima starts via launchd.
2. Wait ~3 min; check `kubectl get nodes` and the ArgoCD apps.
3. Heartbeat alert resolves in Telegram.

## Upgrades (monthly, one at a time, read release notes first)

| What | How |
|---|---|
| Platform charts | Renovate PR on `clusters/*/profile.yaml` → merge → ArgoCD |
| App chart | publish `app-vX.Y.Z`, Renovate bumps `chartVersion` per service |
| K3s (colima) | change `cluster.kubernetesVersion` + `colima.yaml`, `colima stop`, `colima start --profile platform --kubernetes-version <v>` (check `colima start --help`) — one minor version at a time |
| K3s (linux) | re-run the install script with the new `INSTALL_K3S_VERSION` |
| Colima | `brew upgrade colima`, then stop/start the profile |
| macOS | manual, planned; staging down first, then reboot and verify |
| Postgres minor | bump the image tag in the Cluster spec (CNPG restarts it) |
| Postgres major | new ADR + plan (CNPG import); data loss risk without backups |

## Rebuild the cluster from zero

**Destroys all databases** (no backups, ADR 0006). Ask the owner first.

```bash
colima delete --profile platform        # M1
```

Then runbook 02a → 08 (03 re-enrolls Netbird; 04 re-bootstraps ArgoCD and
everything else comes back from Git; 05 needs the machine identity secret
again).

## Remove a project (destructive)

1. Delete `gitops/projects/<project>/` in a PR (services + project file).
2. ArgoCD prunes the Applications and namespaces.
3. Remove the databases/roles from the Postgres definitions (data deleted).
4. Archive the repos; remove the property value; delete the Infisical project.

## Disk full (M1)

```bash
colima ssh --profile platform -- sudo k3s crictl rmi --prune     # unused images
kubectl -n db-<env> exec pg-<env>-1 -c postgres -- du -sh /var/lib/postgresql/data
```

Grow the VM disk: raise `host.colima.diskGiB` and `disk:` in `colima.yaml`,
`colima stop` / `colima start` (Colima can grow, not shrink, disks).
