#!/usr/bin/env python3
"""XRP-Portkey/Waystone exit-node installer — pre-release prototype.

For clean Raspberry Pi OS Lite Trixie systems only. No Docker or Portainer.
Requires a working NetworkManager Wi-Fi connection and SSH configured with
Raspberry Pi Imager before applying. Browser-based Tailscale login is separate.
"""
import argparse
import configparser
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import urllib.request
import uuid

SYSCTL_FILE = Path('/etc/sysctl.d/99-xrp-exit-node.conf')
SYSCTL_TEXT = ('net.ipv4.ip_forward = 1\n'
               'net.ipv6.conf.all.forwarding = 1\n'
               'kernel.panic = 10\n')
NM_DIR = Path('/etc/NetworkManager/system-connections')
TS_KEY = Path('/usr/share/keyrings/tailscale-archive-keyring.gpg')
TS_LIST = Path('/etc/apt/sources.list.d/tailscale.list')
TS_URL = 'https://pkgs.tailscale.com/stable/raspbian/trixie'


def run(*argv, check=True, capture=False):
    return subprocess.run(argv, check=check, text=True,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.PIPE if capture else None)


def fail(message):
    raise ValueError(message)


def read_config(path):
    if not path.is_file():
        fail(f'Configuration file not found: {path}')
    if path.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO):
        fail('Configuration must have mode 0600 (chmod 600); it contains Wi-Fi passwords')
    cfg = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=None)
    with path.open(encoding='utf-8') as inp:
        cfg.read_file(inp)
    if 'device' not in cfg:
        fail('Missing [device] section')
    hostname = cfg['device'].get('hostname', '').strip()
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,62}', hostname) or hostname.endswith('-'):
        fail('Invalid hostname; use lowercase letters, digits, hyphens')
    wifi = []
    for section in cfg.sections():
        if not section.startswith('wifi:'):
            if section != 'device':
                fail(f'Unknown section [{section}]')
            continue
        ssid = section[5:]
        # Initial supported subset; do not silently mangle unusual SSIDs.
        if not re.fullmatch(r'[A-Za-z0-9_. -]{1,32}', ssid):
            fail(f'Unsupported SSID characters in [{section}]')
        psk = cfg[section].get('password', '')
        if not (8 <= len(psk) <= 63 and psk.isascii() and psk.isprintable()):
            fail(f'Wi-Fi password for {ssid} must be 8–63 printable ASCII characters')
        if 'CHANGE_ME' in psk or 'REPLACE_ME' in psk:
            fail(f'Replace example password for {ssid}')
        try:
            priority = int(cfg[section].get('priority', '0'))
        except ValueError:
            fail(f'Invalid priority for {ssid}')
        if not -999 <= priority <= 999:
            fail(f'Out-of-range priority for {ssid}')
        wifi.append((ssid, psk, priority))
    if not wifi:
        fail('At least one [wifi:SSID] is required')
    return hostname, wifi


def inspect_host():
    env = {}
    os_path = Path('/etc/os-release')
    for line in os_path.read_text().splitlines() if os_path.exists() else []:
        if '=' in line:
            k, v = line.split('=', 1)
            env[k] = v.strip('"')
    model_path = Path('/proc/device-tree/model')
    model = model_path.read_bytes().replace(b'\0', b'').decode(errors='replace') if model_path.exists() else '(not Raspberry Pi)'
    return env, model


def check_preconditions():
    env, model = inspect_host()
    if env.get('VERSION_CODENAME') != 'trixie' or 'Raspberry Pi' not in model:
        fail(f'Apply requires Raspberry Pi OS Trixie on a Raspberry Pi; found {env.get("PRETTY_NAME")}, {model}')
    if run('systemctl', 'is-active', '--quiet', 'NetworkManager', check=False).returncode:
        fail('NetworkManager is not active')
    dev = run('nmcli', '-g', 'GENERAL.STATE', 'device', 'show', 'wlan0', capture=True)
    if not dev.stdout.strip().startswith('100'):
        fail('wlan0 must be connected before apply; configure first Wi-Fi in Raspberry Pi Imager')
    for unit in ('dhcpcd.service', 'wpa_supplicant@wlan0.service', 'portkey-boot.service'):
        if run('systemctl', 'is-active', '--quiet', unit, check=False).returncode == 0:
            fail(f'Legacy service {unit} is active. Inspect it before installing; no automatic disabling.')
    if SYSCTL_FILE.exists() and SYSCTL_FILE.read_text() != SYSCTL_TEXT:
        fail(f'{SYSCTL_FILE} already exists with different content; manual review needed')
    if os.geteuid() != 0:
        fail('Apply requires sudo/root')


def nm_wifi_profiles():
    result = run('nmcli', '-t', '-f', 'UUID,TYPE', 'connection', 'show', capture=True)
    existing = {}
    for item in result.stdout.splitlines():
        if ':' not in item:
            continue
        uid, typ = item.rsplit(':', 1)
        if typ != 'wifi':
            continue
        value = run('nmcli', '-g', '802-11-wireless.ssid', 'connection', 'show', uid,
                    capture=True, check=False)
        if value.returncode == 0 and value.stdout.strip():
            existing.setdefault(value.stdout.strip(), []).append(uid)
    return existing


def escape_keyfile(value):
    # Disallow ambiguous line breaks in config validation; escape literal slashes.
    return value.replace('\\', '\\\\')


def write_wifi(hostname, wifi):
    existing = nm_wifi_profiles()
    NM_DIR.mkdir(parents=True, exist_ok=True)
    for ssid, psk, priority in wifi:
        if len(existing.get(ssid, [])) > 1:
            fail(f'Multiple NetworkManager profiles for {ssid}; resolve duplicates manually')
        if ssid in existing:
            uid = existing[ssid][0]
            print(f'Keeping existing Wi-Fi credentials: {ssid}', flush=True)
        else:
            uid = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'xrp-exit-node:'+hostname+':'+ssid))
            target = NM_DIR / f'xrp-exit-{uid}.nmconnection'
            content = (f'[connection]\n'
                       f'id={escape_keyfile(ssid)}\n'
                       f'uuid={uid}\n'
                       'type=wifi\ninterface-name=wlan0\nautoconnect=false\n\n'
                       f'[wifi]\nssid={escape_keyfile(ssid)}\nmode=infrastructure\n\n'
                       f'[wifi-security]\nkey-mgmt=wpa-psk\npsk={escape_keyfile(psk)}\n\n'
                       '[ipv4]\nmethod=auto\n\n[ipv6]\nmethod=auto\n')
            if target.exists() and target.read_text() != content:
                fail(f'Existing managed profile differs: {target}; inspect manually')
            if not target.exists():
                fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                with os.fdopen(fd, 'w', encoding='utf-8') as output:
                    output.write(content)
            os.chmod(target, 0o600)
            run('nmcli', 'connection', 'load', str(target))
            print(f'Imported protected Wi-Fi profile: {ssid}', flush=True)
        run('nmcli', 'connection', 'modify', uid, 'connection.autoconnect', 'yes',
            'connection.autoconnect-priority', str(priority))
        print(f'Wi-Fi autoconnect configured: {ssid} (priority {priority})', flush=True)
        existing[ssid] = [uid]


def install_tailscale():
    # Official stable Raspbian Trixie repo, signed apt metadata.
    for destination, suffix in ((TS_KEY, '.noarmor.gpg'), (TS_LIST, '.tailscale-keyring.list')):
        if destination.exists():
            print(f'Preserving existing Tailscale repo file: {destination}', flush=True)
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        print(f'Downloading official Tailscale repository file: {suffix}', flush=True)
        with urllib.request.urlopen(TS_URL+suffix, timeout=30) as response:
            payload = response.read(128 * 1024)
        if not payload:
            fail('Empty Tailscale repository download')
        fd, tmp = tempfile.mkstemp(prefix='.xrp-ts-', dir=str(destination.parent))
        try:
            with os.fdopen(fd, 'wb') as dst:
                dst.write(payload)
            os.chmod(tmp, 0o644)
            os.replace(tmp, destination)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    run('apt-get', 'update')
    run('apt-get', 'install', '-y', 'tailscale')
    run('systemctl', 'enable', '--now', 'tailscaled')


def apply(hostname, wifi):
    check_preconditions()
    print('Pre-checks passed. Applying non-destructive exit-node configuration.', flush=True)
    write_wifi(hostname, wifi)
    if run('hostname', capture=True).stdout.strip() != hostname:
        run('hostnamectl', 'set-hostname', hostname)
    if not SYSCTL_FILE.exists():
        SYSCTL_FILE.write_text(SYSCTL_TEXT)
    run('sysctl', '-p', str(SYSCTL_FILE))
    run('systemctl', 'enable', '--now', 'ssh')
    install_tailscale()
    print('\nINSTALLER COMPLETE — Tailscale enrollment requires your action:', flush=True)
    print('  sudo tailscale up', flush=True)
    print('  (Authenticate using the displayed Tailscale URL, if needed.)', flush=True)
    print('  sudo tailscale set --advertise-exit-node', flush=True)
    print('  Approve the exit node in the Tailscale admin console.', flush=True)
    print('  Then verify actual exit traffic and reboot recovery.', flush=True)
    print('No passwords or Tailscale auth keys were printed.', flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=('check', 'apply'))
    ap.add_argument('--config', required=True, type=Path)
    args = ap.parse_args()
    try:
        hostname, wifi = read_config(args.config)
        env, model = inspect_host()
        print(f'Planned hostname: {hostname}')
        print(f'Detected host: {model}; {env.get("PRETTY_NAME", "unknown OS")}')
        for ssid, _psk, priority in wifi:
            print(f'Saved Wi-Fi: {ssid} (priority {priority}); password validated and hidden')
        if args.action == 'check':
            print('Configuration syntax/values: PASS (no system changes made)')
            print('Host/networking prerequisites and live deployment: NOT TESTED')
        else:
            apply(hostname, wifi)
    except (ValueError, OSError, subprocess.CalledProcessError, configparser.Error) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
