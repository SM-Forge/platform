# 02a — Provision: Colima + K3s on macOS

**Inputs:** `host.colima.*` (incl. `networkMode`, `networkInterface`), `cluster.kubernetesVersion`, `cluster.arch`,
`cluster.apiServerName`.

## Do

### 1. Remove the old setup — destructive, ask first

The previous VM (profile `smforge-dev`, workloads `sm-forge-dev`,
`studio-dev`) is approved for deletion (2026-12-21). Still confirm with the
user right before running:

```bash
colima list                                   # show what exists
colima stop smforge-dev
colima delete smforge-dev                     # deletes the VM and ALL its data
kubectl config delete-context colima-smforge-dev 2>/dev/null || true
```

### 2. Pick the K3s version

Use the latest stable K3s release (https://github.com/k3s-io/k3s/releases,
"stable" channel), e.g. `v1.35.x+k3s1`. Write it to
`cluster.kubernetesVersion` in the profile and commit.

### 3. Create the VM from a config file

Create the profile's config (Colima reads `~/.colima/<profile>/colima.yaml`):

```bash
colima template --profile ${host.colima.profile}   # opens the template; or write the file below
```

`~/.colima/${host.colima.profile}/colima.yaml` (only the keys that differ from
the generated template are shown — keep the rest):

```yaml
cpu: ${host.colima.cpu}
memory: ${host.colima.memoryGiB}
disk: ${host.colima.diskGiB}
arch: aarch64            # cluster.arch arm64
vmType: vz
mountType: virtiofs
runtime: containerd
kubernetes:
  enabled: true
  version: ${cluster.kubernetesVersion}
  port: 6443             # Colima's default 0 = random port; Netbird policy and kubeconfig expect 6443
                         # Only read at VM creation: changing it later breaks K3s (recreate the VM).
  k3sArgs:
    - --disable=traefik
    - --tls-san=${cluster.apiServerName}
    # No --write-kubeconfig-mode=600: Colima reads k3s.yaml as the VM user to
    # copy it to the host, and a root-only file makes `colima start` fail.
network:                 # ADR 0017; omit the block for networkMode: shared
  address: true          # required, or mode is ignored
  mode: ${host.colima.networkMode}
  interface: ${host.colima.networkInterface}
  preferredRoute: true   # internet traffic (Netbird signal/relay) via the bridge too
```

**Bridged mode, first time on a Mac (user, sudo):** the first `colima start`
with this file installs `socket_vmnet` and `/etc/sudoers.d/colima`, asking for
the sudo password — the **user** runs that first start in a terminal on the
Mac. Then fix the ownership Colima leaves behind (ADR 0017):

```bash
sudo chown root:wheel /opt/colima/bin/socket_vmnet /opt/colima/bin/socket_vmnet_client
ls -ln /opt/colima/bin        # owner 0 0
```

Keep a copy of this file (without anything secret — it has none) in the
`platform` repo at `clusters/${cluster.name}/colima.yaml` so the VM can be
recreated identically.

```bash
colima start --profile ${host.colima.profile}
```

*Verify against upstream docs:* run `colima start --help` and
`colima template --help` for the installed Colima version; key names in
`colima.yaml` (`kubernetes.k3sArgs`, `vmType`, `mountType`) have been stable
but check them.

### 4. Start Colima at login

`~/Library/LaunchAgents/io.colima.${host.colima.profile}.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>io.colima.${host.colima.profile}</string>
  <key>ProgramArguments</key>
  <array>
    <string>/opt/homebrew/bin/colima</string>
    <string>start</string>
    <string>--profile</string><string>${host.colima.profile}</string>
    <string>--foreground</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict><key>PATH</key><string>/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin</string></dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>/tmp/colima-${host.colima.profile}.log</string>
  <key>StandardErrorPath</key><string>/tmp/colima-${host.colima.profile}.log</string>
</dict>
</plist>
```

```bash
colima stop --profile ${host.colima.profile}      # hand over to launchd
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/io.colima.${host.colima.profile}.plist
```

(Check `colima start --help` supports `--foreground`; if not, use
`RunAtLoad` without `KeepAlive` and no `--foreground`.)

To restart the VM under launchd, use `colima stop --profile ${host.colima.profile}`
then `launchctl kickstart -k gui/$(id -u)/io.colima.${host.colima.profile}`.
A bare `colima stop` leaves the foreground process alive (VM stays down), and
`kickstart` while the VM is running makes the new process exit "already
running" and restart every 10 s.

### 5. Image garbage collection and disk

K3s' kubelet garbage-collects images above 85 % disk usage by default; keep
the defaults, the disk alert (step 08) fires at 80 %.

## Verify

```bash
colima list                                     # profile RUNNING, 4 CPU, 6GiB, 50GiB, containerd+k3s
kubectl config use-context colima-${host.colima.profile}
kubectl get nodes -o wide                       # Ready, VERSION = cluster.kubernetesVersion, RUNTIME containerd://
kubectl get pods -A                             # only kube-system pods (coredns, local-path, metrics-server); no traefik
kubectl get storageclass                        # local-path (default)
colima ssh --profile ${host.colima.profile} -- ip -4 -o addr show col0   # bridged: a LAN address
launchctl print gui/$(id -u)/io.colima.${host.colima.profile} | grep state   # running
```

Reboot test (do it once, with the user): reboot the Mac, log in, wait 2 min,
`kubectl get nodes` → Ready.

## Undo

`launchctl bootout gui/$(id -u)/io.colima.${host.colima.profile}`;
`colima delete --profile ${host.colima.profile}` (**deletes all data**, ask first).
