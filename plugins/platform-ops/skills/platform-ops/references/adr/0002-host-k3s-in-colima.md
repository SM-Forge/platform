# ADR 0002 — M1 host: K3s in a Colima VM

- **Status:** Accepted (2026-12-21), amended by ADR 0017 (bridged network)
- **Applies to:** `cluster.target: colima-macos`

## Context

K3s needs a Linux kernel; it does not run natively on macOS. The M1 (8 GB RAM,
~70 GB free SSD) already ran K3s v1.35 inside Colima (Docker runtime, 2 CPU,
3 GiB, 30 GiB) with throw-away experiments (`sm-forge-dev`, `studio-dev`).

## Decision

- Keep macOS; run K3s inside a **new** Colima VM created from a documented
  config: `cpu: 4`, `memory: 6` GiB, `disk: 50` GiB, `vmType: vz`,
  **runtime: containerd**, Kubernetes enabled with a pinned K3s version.
- K3s' bundled Traefik stays **disabled**; the ingress is installed by ArgoCD
  like on every other target (ADR 0001).
- The old Colima profile and its workloads are deleted (user-approved).
- Colima starts at user login through a LaunchAgent; the Mac never sleeps
  (also with the lid closed); macOS automatic updates are off.
- `host.macos.unattendedBoot: manual-login`: FileVault stays on, so after a
  power loss someone logs in once. Switching to `auto-login` requires turning
  FileVault off — a conscious trade-off asked at intake.

## Alternatives

- **Asahi Linux on bare metal** — all 8 GB for the cluster, real Linux. Rejected
  for now: dual-boot setup risk, less familiar maintenance. Revisit if RAM is
  the bottleneck; the runbook `02b` (linux-k3s) would then apply.
- **Keep the existing VM** — undersized (3 GiB), Docker runtime wastes RAM,
  not reproducible.
- **OrbStack / Rancher Desktop** — fine, but Colima is already installed and
  scriptable (profile config file).

## Consequences

- ~2 GiB stays with macOS; the cluster budget is 6 GiB (ADR 0012).
- Netbird runs inside the VM (ADR 0008); recreating the VM requires re-running
  runbook 03 (it is idempotent).
- Laptop battery is permanently plugged: use Optimized Battery Charging;
  watch for battery swelling.
