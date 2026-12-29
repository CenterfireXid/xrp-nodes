# XRP Nodes

![Status](https://img.shields.io/badge/Status-Pre--Release_Prototype-orange)
![Platform](https://img.shields.io/badge/Platform-Raspberry_Pi_OS_Trixie-C51A4A?logo=raspberrypi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Tailscale](https://img.shields.io/badge/Networking-Tailscale-242424)

A Python-based provisioning project for distributed remote-access infrastructure using low-power Raspberry Pi devices.

XRP Nodes connects remote family locations to my private Tailscale network. The project is designed to provide secure access to Raspberry Pi nodes at my parents' and in-laws' homes, route internet traffic through those locations, and eventually enable remote access, management, and troubleshooting of devices on their local networks.

The installer has been successfully used during an XRP-Waystone rebuild. It remains a pre-release prototype while additional hardware compatibility, automated testing, and remote-network functionality are developed.

## Purpose

XRP Nodes provides a consistent, repeatable way to provision and recover Raspberry Pi devices deployed at separate locations.

The two existing deployments are:

- **XRP-Portkey:** Raspberry Pi 3B+ at my parents' home.
- **XRP-Waystone:** Raspberry Pi Zero 2 W at my in-laws' home.

The project focuses on:

- Secure remote administration of Raspberry Pi nodes.
- Distributed Tailscale exit nodes for remote internet connectivity.
- Reliable unattended operation across saved Wi-Fi networks.
- Consistent provisioning and clean-host recovery.
- Future remote LAN access through Tailscale subnet routing.

Remote access to devices beyond the Raspberry Pi itself requires additional subnet-routing configuration and is not automated by the current installer.

## Deployment

### Platform

| Component | Current implementation |
| --- | --- |
| Operating system | Raspberry Pi OS Lite Trixie |
| Installation method | Python script executed on the host |
| Networking manager | NetworkManager |
| Remote access | SSH and Tailscale |
| VPN functionality | Tailscale exit node |
| Container runtime | Not used |
| Configuration | Local INI file with restricted permissions |
| Authentication | Manual Tailscale enrollment |
| Deployment validation | Successfully tested on XRP-Waystone; broader testing pending |

### Target Hardware

| Raspberry Pi Model | Suitability | Validation |
| --- | --- | --- |
| Zero W / Zero WH | Not recommended due to limited single-core processing power; experimental use welcome | Not tested |
| Zero 2 W | Recommended for low-power Wi-Fi deployments | XRP-Waystone tested |
| 3 Model A+ | Possible compact Wi-Fi alternative | Not tested |
| 3 Model B / B+ | Recommended for existing hardware | XRP-Portkey uses 3B+; installer test not established |
| 4 Model B | Recommended where Ethernet or more performance is useful | Not tested |
| 5 | Suitable but generally unnecessary for a dedicated exit node | Not tested |

The Raspberry Pi Zero 2 W is the preferred low-power option for a dedicated wireless exit node. Raspberry Pi models with built-in Ethernet may be preferable for wired deployments, but the current installer requires an active `wlan0` connection even when Ethernet is available. Wired-only installation support has not yet been implemented.

Hardware compatibility depends on the installed operating system, architecture, networking configuration, and available Tailscale packages. Models listed as suitable are not automatically considered validated.

Unlike XRP Homelab, XRP Nodes does not use Docker Compose or Portainer. The installer directly configures the Raspberry Pi operating system and its services.


## Architecture

```text
      Remote Tailscale client (Me)
                  |
                  | Encrypted Tailscale connection
                  v
    Raspberry Pi exit node (XRP-Node)
                  |
                  | IP forwarding
                  v
Local network/router (parents/in-laws network)
                  |
                  v
               Internet
```

The remote Tailscale client can select an approved XRP-Node as its exit node and route internet traffic through that location.

The current installer establishes the host configuration needed for exit-node operation. Tailscale authentication, route advertisement, and administrative approval are completed separately.

Future subnet-routing support is intended to allow authorized access to devices on the parents' and in-laws' local networks without installing Tailscale on every device.

The Raspberry Pi connects to its local network using NetworkManager. The installer can configure multiple saved Wi-Fi networks with different automatic connection priorities.

## Deployment Validation

### XRP-Waystone — November 30, 2026

A Raspberry Pi Zero 2 W was rebuilt and configured using the XRP Nodes installer.

Verified during the deployment:

- Installer `apply` completed successfully.
- NetworkManager Wi-Fi profiles were configured.
- IPv4 and IPv6 forwarding were enabled.
- SSH and Tailscale were installed and enabled.
- Tailscale enrollment and exit-node advertisement succeeded.
- Remote SSH access worked.
- A remote client's public IP matched the exit node's internet connection.
- Wi-Fi, SSH, Tailscale, forwarding, and exit-node advertisement recovered after reboot.

A duplicate NetworkManager Wi-Fi profile was identified and removed during cleanup.

This demonstrated successful provisioning and reboot recovery on the tested hardware.

### Outstanding Validation

- Test clean installations on additional Raspberry Pi models.
- Add automated configuration and regression tests.
- Validate recovery from interrupted installation stages.
- Implement and test subnet routing for remote LAN administration.
- Validate an executable clean-host restore procedure from protected backups.

The installer remains pre-release until its behavior and compatibility have been tested more broadly.

## Repository Structure

```text
xrp-nodes/
├── README.md
└── scripts/
    └── install-exit-node.py
```

The repository currently contains one installer script. A separate example configuration file, automated tests, and additional recovery tools have not yet been added.

## Implemented Functionality

The current Python installer includes:

- Validation of hostname, Wi-Fi SSIDs, passwords, and connection priorities.
- A `check` action that reads and validates the configuration without making system changes.
- Host prerequisite checks performed when `apply` is selected.
- Creation of protected NetworkManager Wi-Fi profiles.
- Reuse of existing Wi-Fi connections when an SSID already has one matching profile.
- Configuration of Wi-Fi autoconnect priorities.
- Hostname configuration.
- Persistent IPv4 and IPv6 forwarding configuration.
- SSH service enablement.
- Installation of Tailscale from its official stable Raspberry Pi OS Trixie package repository.
- Instructions for completing Tailscale authentication, exit-node advertisement, and approval.

The installer does **not** currently provide unattended Tailscale authentication, a first-boot provisioning service, automatic rollback, or an automated remote recovery mechanism.

Reboot recovery has been demonstrated on XRP-Waystone. A complete clean-host restore using preserved configuration backups has not yet been validated.

## Configuration

The script accepts an INI file supplied using `--config`.

Example:

```ini
[device]
hostname = xrp-portkey

[wifi:HomeNetwork]
password = CHANGE_ME
priority = 100

[wifi:BackupNetwork]
password = CHANGE_ME
priority = 50
```

Replace the example SSIDs and passwords with the values for the intended device.

### Configuration Requirements

| Setting | Requirements |
| --- | --- |
| `hostname` | Lowercase letters, numbers, and hyphens; must start with a letter |
| Wi-Fi section | Format: `[wifi:SSID]` |
| SSID | 1–32 characters from the installer's supported ASCII subset |
| `password` | 8–63 printable ASCII characters |
| `priority` | Integer between -999 and 999 |
| Wi-Fi profiles | At least one required |
| File permissions | `0600` |

The script rejects unchanged example passwords containing `CHANGE_ME` or `REPLACE_ME`.

The supported SSID subset is currently limited to letters, digits, spaces, underscores, periods, and hyphens. Other valid real-world SSIDs may require future code changes.

New Wi-Fi profiles use WPA-Personal (`wpa-psk`) authentication. The installer does not currently provision open networks, WPA-Enterprise/802.1X, or WPA3-only networks, and it does not handle captive-portal authentication.

Higher autoconnect priority values are preferred by NetworkManager when suitable connections are available.

## Initial Deployment

Only use a clean or explicitly reviewed Raspberry Pi OS Trixie installation. Do not run the prototype against an existing production host without checking its network configuration and backing up important data.

### 1. Prepare Raspberry Pi OS

Install Raspberry Pi OS Lite Trixie using Raspberry Pi Imager.

Before first boot, configure:

- A user account and authentication credentials.
- An initial working Wi-Fi connection.
- SSH access, preferably using a public key.
- The correct wireless regulatory country.

The installer requires `wlan0` to be connected before `apply` can proceed. It does not establish the first network connection on an unconfigured device.

### 2. Inspect the Host

Connect to the Raspberry Pi through SSH and inspect its operating system and networking:

```bash
cat /etc/os-release
cat /proc/device-tree/model
systemctl is-active NetworkManager
nmcli -f DEVICE,TYPE,STATE device
hostnamectl
```

Confirm that:

- The OS codename is `trixie`.
- The device is identified as a Raspberry Pi.
- NetworkManager is active.
- `wlan0` is connected.
- SSH access works.

The installer also refuses to proceed if certain legacy networking or boot services are active. Resolve any conflicts manually rather than disabling unfamiliar services automatically.

### 3. Download the Repository

Install Git if necessary:

```bash
sudo apt-get update
sudo apt-get install -y git
```

Clone the repository:

```bash
git clone https://github.com/CenterfireXid/xrp-nodes.git
cd xrp-nodes
```

Review `scripts/install-exit-node.py` before using it with elevated privileges.

### 4. Create the Local Configuration

Create a protected configuration file outside the repository:

```bash
sudo touch /root/xrp-exit-node.ini
sudo chmod 600 /root/xrp-exit-node.ini
sudo nano /root/xrp-exit-node.ini
```

Enter the device and Wi-Fi settings using the INI format shown above.

Keep this file out of version control.

### 5. Validate Configuration

Run:

```bash
sudo python3 scripts/install-exit-node.py check \
  --config /root/xrp-exit-node.ini
```

The `check` action validates configuration syntax and supported values. It prints the planned hostname and saved SSIDs without displaying Wi-Fi passwords.

**Important:** This is not a full deployment preflight or dry run. It does not execute the live host checks performed by `apply`, verify external downloads, or test connectivity.

Resolve configuration errors before proceeding.

### 6. Review Before Applying

The `apply` action can change:

| Resource | Effect |
| --- | --- |
| NetworkManager profiles | Adds saved Wi-Fi profiles or adjusts existing connection priorities |
| System hostname | Changes the hostname to the configured value |
| `/etc/sysctl.d/99-xrp-exit-node.conf` | Configures IPv4 forwarding, IPv6 forwarding, and `kernel.panic = 10` |
| SSH service | Enables and starts SSH |
| Tailscale APT repository | Adds repository configuration when absent |
| Tailscale package | Installs Tailscale and enables `tailscaled` |

The `kernel.panic = 10` setting instructs Linux to reboot ten seconds after a kernel panic. This is intended to improve recovery on unattended nodes, but it does not recover the device from every type of system or network failure.

Existing Wi-Fi credentials are preserved when an SSID already has one matching NetworkManager profile. The installer does not replace those credentials with the configured password.

The installer has safeguards against some conflicting configurations, but it does not create backups or automatically undo changes after a partial failure.

### 7. Apply Configuration

Only after reviewing the target device and confirming that the changes are appropriate, run:

```bash
sudo python3 scripts/install-exit-node.py apply \
  --config /root/xrp-exit-node.ini
```

If an error occurs, inspect the reported stage and resulting system state before retrying.

Do not assume a failed run left the device unchanged.

### 8. Enroll in Tailscale

Tailscale enrollment is intentionally separate from the installer.

Run:

```bash
sudo tailscale up
```

Complete authentication using the URL provided by Tailscale, if prompted.

Then advertise the device as an exit node:

```bash
sudo tailscale set --advertise-exit-node
```

In the [Tailscale admin console](https://login.tailscale.com/admin/machines), locate the device and approve exit-node routing.

The required permissions and available exit-node options depend on the tailnet's access policy.

### 9. Verify Operation

Inspect the services:

```bash
systemctl is-active ssh
systemctl is-active tailscaled
tailscale status
```

Check that forwarding is enabled:

```bash
sysctl net.ipv4.ip_forward
sysctl net.ipv6.conf.all.forwarding
```

Both forwarding values should be `1`.

From another authorized Tailscale device:

1. Select the new Raspberry Pi as the exit node.
2. Confirm that ordinary internet access works.
3. Check that the client's observed public IP address matches the exit node's internet connection.
4. Disable the exit node and confirm normal client routing resumes.

A connected Tailscale device is not sufficient proof that exit-node routing works.

After confirming a safe recovery method, test a Raspberry Pi reboot and verify SSH, Wi-Fi, Tailscale, and exit-node functionality again.

Reboot recovery was successfully verified on XRP-Waystone on November 30, 2026, using the installer published on November 30, 2026. Equivalent testing remains outstanding for additional hardware and future installer revisions.

## Access and Operations

The node is administered using SSH and Tailscale.

Useful commands:

```bash
hostnamectl
nmcli -f DEVICE,TYPE,STATE device
tailscale status
tailscale version
systemctl status tailscaled --no-pager
journalctl -u tailscaled -n 50 --no-pager
```

The repository does not deploy a web interface or management dashboard.

Do not expose SSH publicly through router port forwarding solely to administer the node. Use an approved remote-access method and restrict administrative access.

## Backup

A rebuild requires preserving the information needed to recreate the device, not just the Python installer.

### Backup Scope

| Item | Location or source |
| --- | --- |
| Installer | This GitHub repository |
| Device-specific configuration | `/root/xrp-exit-node.ini` |
| NetworkManager Wi-Fi profiles | `/etc/NetworkManager/system-connections/` — optional reference backup; profiles are normally recreated by the installer |
| Forwarding configuration | `/etc/sysctl.d/99-xrp-exit-node.conf` |
| Hostname | Configured hostname and relevant OS settings |
| Tailscale enrollment | Existing tailnet device record and enrollment requirements |

Backups containing Wi-Fi credentials must be encrypted and access-controlled.

Tailscale maintains local authentication state. For a clean rebuild, the recommended initial procedure is to authenticate a new installation rather than blindly copying authentication state from an old device.

**Backup status:** Required backup scope identified. No automated backup or verified restore is included in this repository.

## Restore

The recovery approach is a clean-host rebuild using the repository and a protected copy of the device configuration.

### Prepared Recovery Procedure

1. Obtain a replacement or reimaged Raspberry Pi.
2. Install the supported Raspberry Pi OS release.
3. Configure initial Wi-Fi, SSH, and the administrative user using Raspberry Pi Imager.
4. Confirm that SSH and NetworkManager work.
5. Clone this repository.
6. Restore the protected device configuration to `/root/xrp-exit-node.ini`.
7. Apply file permissions of `0600`.
8. Run the installer in `check` mode.
9. Review existing host configuration and apply the installer only after verifying prerequisites.
10. Reauthenticate the node with Tailscale.
11. Enable and approve exit-node routing.
12. Verify internet routing from another Tailscale client.
13. Test reboot recovery when remote access is safely established.

The steps above are a **prepared procedure, not a tested disaster recovery result**.

If replacing an old device, review its Tailscale machine record and remove or revoke obsolete access when appropriate.

## Update Procedure

Before changing the installer, review the commit history and any changes to network or system configuration.

Update the local repository:

```bash
cd xrp-nodes
git pull --ff-only
```

Review the updated script before executing it again. Pulling a new version does not automatically reconfigure the device.

To update the installed Tailscale package through APT:

```bash
sudo apt-get update
sudo apt-get install --only-upgrade tailscale
```

Verify afterward:

```bash
tailscale version
tailscale status
```

Recheck connectivity and exit-node routing after material networking or Tailscale updates.

Do not rerun `apply` simply because the repository was updated. First review the changes and preserve a way to recover from lost network access.

## Security Considerations

### Configuration Secrets

Wi-Fi credentials are stored in the private configuration file and protected NetworkManager profiles. Do not publish these files or include their contents in issue reports.

The installer validates configuration file permissions and refuses files accessible to group or other users.

### Elevated Privileges

`apply` requires root privileges because it modifies networking, system configuration, services, and packages.

Inspect installer changes before running newly downloaded code with `sudo`.

### Exit-Node Access

An approved Tailscale exit node allows authorized clients to route internet traffic through the device's network connection.

Review tailnet membership, access policies, and device permissions. Traffic forwarded through an exit node uses that network's internet connectivity and public IP address.

### Network Exposure

The installer enables IPv4 and IPv6 forwarding. Those changes affect host networking beyond installing Tailscale.

Review local firewall policy before using the node on a network with sensitive devices or services. IP forwarding alone does not define an appropriate firewall policy.

### Remote Recovery

Headless network changes can disconnect the administrator. Maintain physical access or another known recovery method while testing the installer.

The initial prototype does not provide an automatic rescue access point, rollback mechanism, or guaranteed unattended reconnection.

## Troubleshooting

| Symptom | Investigation |
| --- | --- |
| Configuration rejected | Check INI sections, hostname, SSID characters, password length, and file mode |
| `wlan0` check fails | Confirm the initial Wi-Fi connection and NetworkManager state |
| Existing profile conflict | Inspect duplicate NetworkManager connections for the same SSID |
| Apply refuses sysctl changes | Review the existing `/etc/sysctl.d/99-xrp-exit-node.conf` |
| Tailscale does not authenticate | Run `sudo tailscale up` and complete enrollment |
| Exit node does not appear | Verify advertisement and approval in the Tailscale admin console |
| Client has no internet through exit node | Check forwarding, firewall rules, DNS, tailnet permissions, and upstream internet access |
| Device unreachable after restart | Inspect Wi-Fi autoconnect, SSH, Tailscale service state, and boot logs locally |

When sharing troubleshooting output publicly, remove credentials, authentication URLs, internal network details, and other sensitive information.

## Roadmap

The following features are planned or under consideration:

- Separate sanitized configuration template.
- Automated tests for configuration parsing and host prerequisites.
- Repeat clean-host deployment and reboot validation on additional Raspberry Pi models using the current installer revision.
- Reboot and reconnection testing across multiple saved Wi-Fi networks.
- Safer handling of partial installation failures.
- Backup and recovery automation.
- Better first-boot provisioning and unattended device setup.
- Versioned releases after successful end-to-end testing.
- Tailscale subnet-routing support for authorized remote LAN management and troubleshooting.
- Support wired-only installations without requiring an active Wi-Fi connection.

The initial development priority is validating the existing workflow before adding additional automation.

## References

- [Raspberry Pi Imager Documentation](https://www.raspberrypi.com/documentation/computers/imager.html)
- [Tailscale Linux Installation](https://tailscale.com/docs/install/linux)
- [Tailscale Stable Packages](https://pkgs.tailscale.com/stable/)
- [Configure a Tailscale Exit Node](https://tailscale.com/docs/features/exit-nodes/configure)
- [Use a Tailscale Exit Node](https://tailscale.com/docs/features/exit-nodes/use)
- [Troubleshoot Tailscale Exit Nodes](https://tailscale.com/docs/features/exit-nodes/troubleshooting)
