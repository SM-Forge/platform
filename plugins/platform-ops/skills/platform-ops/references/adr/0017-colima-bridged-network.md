# ADR 0017 — Colima VM on bridged networking

- **Status:** Accepted (2026-12-22). Amends ADR 0002.
- **Applies to:** `cluster.target: colima-macos`

## Context

With Colima's default shared network the VM sits behind two NATs (Colima's
and the LAN router). Netbird could not connect a peer on the **same LAN as the
Mac** to the VM: one side picked a one-way LAN path, and forcing the relay on
the VM only made it worse (runbook 03). Off the LAN it worked. Since every app
and ArgoCD are reached over Netbird (ADR 0008, 0009), "unreachable from home"
is not acceptable.

## Decision

- `host.colima.networkMode: bridged` (default for colima-macos), interface
  `host.colima.networkInterface` (`en0`, Wi-Fi on the M1): the VM gets its own
  address on the LAN (DHCP). Nothing depends on that address; everything
  uses the Netbird name.
- Colima implements bridged mode with **`socket_vmnet`** (runs as root). On
  the first start it installs `/opt/colima/bin/socket_vmnet*` and
  `/etc/sudoers.d/colima` (NOPASSWD for `%staff`, limited to those commands),
  which is also what lets the LaunchAgent start the VM unattended.
- The binaries must be owned by `root:wheel`: Colima installs them owned by
  the invoking user, which would let that account replace a file it can run
  as root.

## Per target

Only colima-macos. linux-k3s and eks have no nested NAT.

## Alternatives

- **SSH tunnel from home** (kept as fallback in runbook 03) — fine for
  kubectl, not for browsing apps.
- **Force Netbird relay on every LAN device** — slows all their Netbird traffic.

## Consequences

- One sudo prompt at VM creation; a root helper and a sudoers rule on the Mac.
- Bridging over Wi-Fi depends on the access point accepting the VM's MAC
  (tested OK on the M1's network, 2026-12-22).
- The network mode can only be set when the VM is created; `preferredRoute`
  (default route via the bridge) applies on restart.
- Lesson from the M1 (2026-12-22): the Mac's own macOS also ran a Netbird
  client whose `/etc/netbird` was copied from the admin laptop (machine set up
  from a backup). Two clients with one WireGuard key made every connection to
  the VM flap. A cloned Netbird identity must never run on the cluster host.
