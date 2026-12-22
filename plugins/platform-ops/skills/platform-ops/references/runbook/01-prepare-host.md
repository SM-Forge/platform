# 01 — Prepare the host machine

**Inputs:** `cluster.target`, `host.macos.unattendedBoot`, `host.linux.distro`.

## On target colima-macos (MacBook Air M1)

Run on the M1 itself, in Terminal, as the admin user. Several commands need
`sudo`: **the user types them** (the agent never enters passwords).

### Do

1. **macOS up to date first**, then turn off automatic installs of macOS
   updates (they reboot the machine):
   System Settings → General → Software Update → Automatic updates →
   *Install macOS updates*: **off** (security responses may stay on).
   CLI equivalent:
   `sudo defaults write /Library/Preferences/com.apple.SoftwareUpdate AutomaticallyInstallMacOSUpdates -bool false`
2. **Never sleep**, including with the lid closed, on charger:
   ```bash
   sudo pmset -a sleep 0 disksleep 0 displaysleep 5 powernap 0
   sudo pmset -a disablesleep 1
   ```
3. **Battery:** System Settings → Battery → Battery Health → *Optimized
   Battery Charging* **on**. Keep the machine on its charger, lid open a crack
   or on a stand for airflow.
4. **Unattended boot** (`host.macos.unattendedBoot`):
   - `manual-login` (default): nothing to change. After a power loss, log in
     once on the Mac; Colima then starts (step 02a).
   - `auto-login`: turn FileVault **off** (System Settings → Privacy &
     Security → FileVault), then Users & Groups → *Automatically log in as*.
     Confirm with the user first — this removes disk encryption.
5. **Remote Login (SSH)**, key-only:
   - System Settings → General → Sharing → **Remote Login: on**, allowed
     for your user only.
   - On the **admin laptop**, create a dedicated key for this machine (and,
     if an AI agent will operate it, a separate one for the agent so it can be
     revoked independently):
     ```bash
     ssh-keygen -t ed25519 -f ~/.ssh/m1_admin -C "m1-admin"
     ```
   - Copy the public key into `~/.ssh/authorized_keys` on the M1
     (`ssh-copy-id -i ~/.ssh/m1_admin.pub <user>@<m1-local-name>.local`).
   - Disable password logins on the M1:
     ```bash
     printf 'PasswordAuthentication no\nKbdInteractiveAuthentication no\n' | sudo tee /etc/ssh/sshd_config.d/100-keys-only.conf
     ```
     then turn Remote Login off and on again.
   - Optional: to reach the Mac itself over Netbird (not only the VM),
     enroll the Mac as **its own** peer (never a copied `/etc/netbird`, §6)
     and use its Netbird name in `~/.ssh/config`:
     ```text
     Host m1
       HostName <netbird DNS name of the Mac peer>
       User <user>
       IdentityFile ~/.ssh/m1_admin
       IdentitiesOnly yes
     ```
6. **No cloned Netbird identity.** If the Mac was set up from another Mac's
   backup, `/etc/netbird` may hold that Mac's key. Check `pgrep -fl netbird`;
   if a client runs, stop it (`sudo /usr/local/bin/netbird service stop` and
   `… service uninstall`) and remove `/etc/netbird` — or enroll the host as
   its own peer. Two clients with one key make connections flap (ADR 0017).
7. **Tools:** install Homebrew if missing, then `brew install colima kubectl helm yq`.
8. **Free disk:** `df -h /` must show ≥ `${host.colima.diskGiB}` + 15 GiB free.

### Verify

```bash
pmset -g | grep -E 'sleep|disablesleep'     # sleep 0, SleepDisabled 1
defaults read /Library/Preferences/com.apple.SoftwareUpdate AutomaticallyInstallMacOSUpdates   # 0
ssh -o PasswordAuthentication=no -i ~/.ssh/m1_admin <user>@<m1-local-name>.local true && echo ssh-ok
colima version && kubectl version --client
```

### Undo

`sudo pmset -a disablesleep 0; sudo pmset restoredefaults`; remove the sshd
drop-in; turn Remote Login off.

## On target linux-k3s

1. Fresh `${host.linux.distro}`, fully updated; unattended security upgrades
   on (`unattended-upgrades`), automatic reboots **off**.
2. Non-root admin user with sudo, SSH key-only, root login disabled.
3. Firewall: `ufw default deny incoming`; allow SSH from the provider's console
   network only until Netbird is up (step 03), then only on `wt0`.
4. Swap off (K3s works with swap, but memory limits are clearer without it).

**Verify:** `sudo ufw status verbose`, `swapon --show` (empty),
`sshd -T | grep -E 'passwordauthentication|permitrootlogin'` → `no`.

## On target eks

Nothing on a host. Skip to 02c.
