# 02b — Provision: K3s on Linux (VPS / bare metal / Asahi)

**Inputs:** `cluster.kubernetesVersion`, `cluster.apiServerName`, `host.linux.distro`.

## Do

1. Write the K3s config **before** installing — `/etc/rancher/k3s/config.yaml`:

   ```yaml
   write-kubeconfig-mode: "0600"
   disable:
     - traefik
   tls-san:
     - ${cluster.apiServerName}
   # Optional: bind the API only to the Netbird interface after step 03
   # advertise-address / node-ip: leave default unless multi-NIC issues
   ```

2. Install the pinned version with the official script (review it first:
   `curl -sfL https://get.k3s.io -o /tmp/k3s-install.sh && less /tmp/k3s-install.sh`):

   ```bash
   sudo INSTALL_K3S_VERSION='${cluster.kubernetesVersion}' sh /tmp/k3s-install.sh
   ```

3. Firewall: allow 6443/443/80 **only** on the Netbird interface after step 03
   (`sudo ufw allow in on wt0 to any port 443,80,6443 proto tcp`).
4. Copy `/etc/rancher/k3s/k3s.yaml` to the admin laptop through SSH, replace
   `server: https://127.0.0.1:6443` with `https://${cluster.apiServerName}:6443`,
   rename the context to `${cluster.name}`. Do not commit it.

## Verify

```bash
sudo systemctl is-active k3s                 # active
kubectl get nodes -o wide                    # Ready, pinned version, containerd
kubectl get pods -A                          # no traefik
```

## Undo

`sudo /usr/local/bin/k3s-uninstall.sh` (**deletes all cluster data**, ask first).
