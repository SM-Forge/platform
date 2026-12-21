# ADR 0006 — Shared PostgreSQL per environment

- **Status:** Accepted (2026-12-21)

## Context

Apps need Postgres. Running one instance per app per environment does not fit
in 8 GB. The user wants two shared instances: one for staging, one for prod.

## Decision

- `postgres.mode: cnpg` (M1, VPS): **CloudNativePG** operator in
  `cnpg-system`; one `Cluster` per environment: `pg-staging` in `db-staging`,
  `pg-prod` in `db-prod`, single instance, PostgreSQL `postgres.version`,
  sizes from `postgres.instances`, storage class from `storage.class`.
- **One database and one role per service**, both named
  `<project>_<service>` (dashes → underscores). The role owns its database
  and has no other privileges. Declared in the `platform` repo next to the
  cluster (CNPG `Database` resource + the role mechanism of the pinned CNPG
  version: managed roles with `passwordSecret`, or the `DatabaseRole` CRD on
  ≥ 1.30 — *verify against upstream docs at install time*).
- **Passwords** are generated once and stored in Infisical at
  `/<project>/<env>/<service>#DB_PASSWORD`; synced into the app namespace and
  into `db-<env>` (Kubernetes secrets cannot be read across namespaces).
- **Connection** for apps: `pg-<env>-rw.db-<env>.svc:5432`, provided by the
  chart as `DATABASE_HOST/PORT/NAME/USER/PASSWORD` (+ `DATABASE_URL`).
- **Isolation:** NetworkPolicy allows `<project>-staging → db-staging:5432`
  and `<project>-prod → db-prod:5432` only (ADR 0012).
- **Migrations** run as a PreSync Job of the app chart, using the service's
  own role.
- `postgres.mode: external` (e.g. RDS on EKS): no operator; the platform repo
  only creates databases/roles through a one-shot Job, the host comes from
  `postgres.external.hostRef`.
- **Backups: none** (`postgres.backups.enabled: false`) — a deliberate choice
  for the M1. Data loss on disk failure or VM deletion is accepted.

## Alternatives

- **Bitnami/plain StatefulSet Postgres** — no declarative roles/databases,
  more manual work.
- **One Postgres per app** — too much RAM.

## Consequences

- Deleting the Colima VM deletes all databases. `references/operations.md` says so
  next to the rebuild command.
- Turning backups on later = CNPG `barmanObjectStore`/plugin to S3-compatible
  storage; add a new ADR when doing it.
- A noisy staging query cannot affect prod (separate instances).
