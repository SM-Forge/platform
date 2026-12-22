# 03 — Netbird

**Inputs:** `access.netbird.*`, `cluster.apiServerName`, `cluster.target`,
`host.colima.profile`, `infisical.siteUrl`.

Skip when `access.netbird.enabled: false`.

## Do

### 1. Install the client on the cluster host

- **colima-macos:** inside the VM.
  ```bash
  colima ssh --profile ${host.colima.profile} -- bash -lc \
    'command -v netbird || (curl -fsSL https://pkgs.netbird.io/install.sh -o /tmp/nb.sh && sudo sh /tmp/nb.sh)'
  ```
  The VM keeps Netbird's state on its disk across `colima stop/start`; only
  `colima delete` loses it (then re-run this step).
- **linux-k3s:** same install script on the server.
- Optional on the M1's macOS too (for SSH to the Mac): install the Netbird
  macOS app and enroll it with the same setup key.

### 2. Enroll with the setup key (value never displayed)

```bash
# colima-macos (on the M1, logged in to the Infisical CLI).
# Key name and path come from ${access.netbird.setupKeyRef}, e.g. /netbird#SETUP_KEY_M1
infisical secrets get SETUP_KEY_M1 --projectId <platform-project-id> --env prod --path /netbird --plain --silent \
  | colima ssh --profile ${host.colima.profile} -- sudo sh -c 'netbird up --setup-key "$(cat)"'
```

(On linux-k3s,
pipe into `ssh <host> sudo sh -c 'netbird up --setup-key "$(cat)"'`.)

### 3. Name the peer (Netbird dashboard — user or API)

- Rename the peer to `k8s-${cluster.name}`; its DNS name becomes
  `k8s-${cluster.name}.<netbird-dns-domain>` = `${cluster.apiServerName}`.
- Check it is in group `${access.netbird.peerGroup}`.
- **Disable login expiration** for this peer (servers must not need re-login).

### 4. Access policies (Netbird dashboard — outward-facing, confirm with user)

| Name | Source | Destination | Protocol / ports |
|---|---|---|---|
| `admins-to-${cluster.name}` | `${access.netbird.allowedGroups}` | `${access.netbird.peerGroup}` | TCP 22, 80, 443, 6443 |

Make sure **no** policy allows `${access.netbird.peerGroup}` → homelab groups
(and that the default "All → All" policy is disabled or excludes this group).

### 5. Kubeconfig on the admin laptop

```bash
# colima-macos: export from the VM
colima ssh --profile ${host.colima.profile} -- sudo cat /etc/rancher/k3s/k3s.yaml > ~/.kube/${cluster.name}.yaml
yq -i '.clusters[0].cluster.server = "https://${cluster.apiServerName}:6443"
     | .contexts[0].name = "${cluster.name}" | .current-context = "${cluster.name}"' ~/.kube/${cluster.name}.yaml
chmod 600 ~/.kube/${cluster.name}.yaml
export KUBECONFIG=~/.kube/${cluster.name}.yaml
```

Never commit this file.

**colima-macos with `networkMode: shared` only** (fallback; ADR 0017 makes
bridged the default): Netbird cannot connect a peer on the Mac's LAN to the VM
(double NAT; forcing relay on one side only makes it worse). Use an SSH tunnel
through the Mac instead, with a
second context `${cluster.name}-lan` → `https://127.0.0.1:6443` (in the
default API cert SANs):

```text
Host ${cluster.name}-k8s                 # ~/.ssh/config on the laptop
  HostName <m1-local-name>.local
  LocalForward 127.0.0.1:6443 127.0.0.1:6443
  ExitOnForwardFailure yes
```

`ssh -fN ${cluster.name}-k8s`, then `kubectl --context ${cluster.name}-lan …`.
Off the LAN, the Netbird context works as is.

## Verify

From a device in `${access.netbird.allowedGroups}`, **not** on the same LAN
(e.g. phone hotspot):

```bash
netbird status | grep -i connected
ping -c 2 ${cluster.apiServerName}
kubectl --kubeconfig ~/.kube/${cluster.name}.yaml get nodes      # Ready, no TLS error
```

From a device **outside** the allowed groups: `nc -zv ${cluster.apiServerName} 6443` must fail.

**If the connection flaps** (`Last connection update: Now` over and over, the
two sides report different connection types): read the VM's
`/var/log/netbird/client.log` for offers from **two client versions with the
same peer key** — a cloned identity on another machine (runbook 01 §6).

## Undo

`sudo netbird down` on the host; delete the peer in the dashboard; revoke the
setup key if it leaked.
