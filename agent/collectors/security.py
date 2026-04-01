"""
Security audit collector.
Reads config files and system state to produce a list of findings.
Each finding: { id, severity, title, detail, status }
  severity : "critical" | "warning" | "info"
  status   : "pass" | "fail" | "warn" | "unknown"
"""
import os
import re
import subprocess


def _read_file(path: str) -> str | None:
    try:
        with open(path) as f:
            return f.read()
    except (OSError, PermissionError):
        return None


def _run(cmd: list[str], timeout: int = 5) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout + r.stderr
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return -1, ""


# ── SSH ───────────────────────────────────────────────────────────────────────

def _sshd_option(content: str, key: str) -> str | None:
    """Return the effective value of an sshd_config keyword (case-insensitive)."""
    for line in content.splitlines():
        line = line.strip()
        if line.startswith("#") or not line:
            continue
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[0].lower() == key.lower():
            return parts[1].strip()
    return None


def check_ssh() -> list[dict]:
    findings = []
    content = _read_file("/etc/ssh/sshd_config")
    if content is None:
        findings.append({
            "id": "ssh_config_unreadable",
            "severity": "info",
            "title": "SSH config not readable",
            "detail": "/etc/ssh/sshd_config could not be read (SSH may not be installed).",
            "status": "unknown",
        })
        return findings

    # PermitRootLogin
    val = (_sshd_option(content, "PermitRootLogin") or "prohibit-password").lower()
    if val in ("yes",):
        findings.append({
            "id": "ssh_root_login",
            "severity": "critical",
            "title": "SSH root login enabled",
            "detail": f"PermitRootLogin is set to '{val}'. Set it to 'no' or 'prohibit-password'.",
            "status": "fail",
        })
    else:
        findings.append({
            "id": "ssh_root_login",
            "severity": "critical",
            "title": "SSH root login disabled",
            "detail": f"PermitRootLogin = {val}",
            "status": "pass",
        })

    # PasswordAuthentication
    val = (_sshd_option(content, "PasswordAuthentication") or "yes").lower()
    if val == "yes":
        findings.append({
            "id": "ssh_password_auth",
            "severity": "warning",
            "title": "SSH password authentication enabled",
            "detail": "PasswordAuthentication is 'yes'. Consider switching to key-only auth.",
            "status": "warn",
        })
    else:
        findings.append({
            "id": "ssh_password_auth",
            "severity": "warning",
            "title": "SSH password authentication disabled",
            "detail": "Only public-key authentication is allowed.",
            "status": "pass",
        })

    # Non-standard SSH port
    port_val = _sshd_option(content, "Port") or "22"
    if port_val == "22":
        findings.append({
            "id": "ssh_default_port",
            "severity": "info",
            "title": "SSH running on default port 22",
            "detail": "Changing the SSH port reduces automated scanning noise.",
            "status": "warn",
        })
    else:
        findings.append({
            "id": "ssh_default_port",
            "severity": "info",
            "title": f"SSH running on non-default port {port_val}",
            "detail": "Non-default port reduces automated scanning.",
            "status": "pass",
        })

    return findings


# ── Firewall ──────────────────────────────────────────────────────────────────

def check_firewall() -> list[dict]:
    # ufw
    rc, out = _run(["ufw", "status"])
    if rc == 0:
        active = "inactive" not in out.lower()
        return [{
            "id": "firewall_enabled",
            "severity": "critical",
            "title": "Firewall active (ufw)" if active else "Firewall inactive (ufw)",
            "detail": out.strip().splitlines()[0] if out.strip() else "ufw status unknown",
            "status": "pass" if active else "fail",
        }]

    # firewalld
    rc, out = _run(["firewall-cmd", "--state"])
    if rc != -1:
        active = "running" in out.lower()
        return [{
            "id": "firewall_enabled",
            "severity": "critical",
            "title": "Firewall active (firewalld)" if active else "Firewall inactive (firewalld)",
            "detail": out.strip() or "firewalld state unknown",
            "status": "pass" if active else "fail",
        }]

    # iptables fallback — check if any rules beyond defaults exist
    rc, out = _run(["iptables", "-L", "-n", "--line-numbers"])
    if rc == 0:
        rules = [l for l in out.splitlines() if l and not l.startswith("Chain") and not l.startswith("target")]
        has_rules = len(rules) > 3
        return [{
            "id": "firewall_enabled",
            "severity": "critical",
            "title": "iptables rules present" if has_rules else "No iptables rules detected",
            "detail": "No ufw/firewalld found; checked iptables directly.",
            "status": "pass" if has_rules else "warn",
        }]

    return [{
        "id": "firewall_enabled",
        "severity": "critical",
        "title": "Firewall status unknown",
        "detail": "Neither ufw, firewalld, nor iptables could be queried.",
        "status": "unknown",
    }]


# ── Users & sudo ──────────────────────────────────────────────────────────────

def check_users() -> list[dict]:
    findings = []

    # Users with UID 0 other than root
    passwd = _read_file("/etc/passwd")
    if passwd:
        uid0 = [line.split(":")[0] for line in passwd.splitlines()
                if len(line.split(":")) >= 4 and line.split(":")[2] == "0"
                and line.split(":")[0] != "root"]
        if uid0:
            findings.append({
                "id": "extra_uid0_users",
                "severity": "critical",
                "title": f"Extra UID-0 users: {', '.join(uid0)}",
                "detail": "Users other than root have UID 0 (full root equivalent).",
                "status": "fail",
            })
        else:
            findings.append({
                "id": "extra_uid0_users",
                "severity": "critical",
                "title": "No extra UID-0 users",
                "detail": "Only root has UID 0.",
                "status": "pass",
            })

    # NOPASSWD sudoers
    sudoers_content = ""
    for path in ["/etc/sudoers"]:
        c = _read_file(path)
        if c:
            sudoers_content += c + "\n"
    # Also read /etc/sudoers.d/ files
    sudoers_d = "/etc/sudoers.d"
    if os.path.isdir(sudoers_d):
        try:
            for fname in os.listdir(sudoers_d):
                c = _read_file(os.path.join(sudoers_d, fname))
                if c:
                    sudoers_content += c + "\n"
        except PermissionError:
            pass

    nopasswd_lines = [
        line.strip() for line in sudoers_content.splitlines()
        if "NOPASSWD" in line and not line.strip().startswith("#")
    ]
    if nopasswd_lines:
        findings.append({
            "id": "sudo_nopasswd",
            "severity": "warning",
            "title": f"NOPASSWD sudo entries found ({len(nopasswd_lines)})",
            "detail": "Some users/groups can run sudo without a password: " + "; ".join(nopasswd_lines[:3]),
            "status": "warn",
        })
    else:
        findings.append({
            "id": "sudo_nopasswd",
            "severity": "warning",
            "title": "No NOPASSWD sudo entries",
            "detail": "All sudo usage requires a password.",
            "status": "pass",
        })

    return findings


# ── Failed login attempts ─────────────────────────────────────────────────────

def check_failed_logins() -> list[dict]:
    # Try journalctl first
    rc, out = _run(["journalctl", "_SYSTEMD_UNIT=sshd.service", "--since=24h ago",
                    "--no-pager", "-q"], timeout=8)
    if rc == 0:
        failed = sum(1 for l in out.splitlines() if "Failed password" in l or "Invalid user" in l)
        severity = "critical" if failed > 50 else "warning" if failed > 10 else "info"
        status = "fail" if failed > 50 else "warn" if failed > 10 else "pass"
        return [{
            "id": "failed_logins",
            "severity": severity,
            "title": f"{failed} failed SSH login attempt(s) in last 24h",
            "detail": "Source: journalctl sshd.service",
            "status": status,
        }]

    # Fallback: /var/log/auth.log
    auth_log = _read_file("/var/log/auth.log")
    if auth_log:
        failed = sum(1 for l in auth_log.splitlines() if "Failed password" in l or "Invalid user" in l)
        severity = "critical" if failed > 50 else "warning" if failed > 10 else "info"
        status = "fail" if failed > 50 else "warn" if failed > 10 else "pass"
        return [{
            "id": "failed_logins",
            "severity": severity,
            "title": f"{failed} failed SSH login attempt(s) in auth.log",
            "detail": "Source: /var/log/auth.log (not filtered by 24h)",
            "status": status,
        }]

    return [{
        "id": "failed_logins",
        "severity": "info",
        "title": "Failed login data unavailable",
        "detail": "Neither journalctl nor /var/log/auth.log could be read.",
        "status": "unknown",
    }]


# ── Automatic security updates ────────────────────────────────────────────────

def check_auto_updates() -> list[dict]:
    # Debian/Ubuntu: unattended-upgrades
    unattended = _read_file("/etc/apt/apt.conf.d/20auto-upgrades")
    if unattended:
        enabled = 'APT::Periodic::Unattended-Upgrade "1"' in unattended
        return [{
            "id": "auto_updates",
            "severity": "warning",
            "title": "Automatic security updates enabled" if enabled else "Automatic security updates disabled",
            "detail": "Debian/Ubuntu unattended-upgrades configuration.",
            "status": "pass" if enabled else "warn",
        }]

    # RHEL/CentOS: dnf-automatic
    rc, _ = _run(["systemctl", "is-active", "dnf-automatic.timer"])
    if rc != -1:
        active = rc == 0
        return [{
            "id": "auto_updates",
            "severity": "warning",
            "title": "dnf-automatic " + ("active" if active else "inactive"),
            "detail": "RHEL/CentOS automatic update timer.",
            "status": "pass" if active else "warn",
        }]

    return [{
        "id": "auto_updates",
        "severity": "warning",
        "title": "Auto-update status unknown",
        "detail": "Could not determine automatic security update configuration.",
        "status": "unknown",
    }]


# ── Main ──────────────────────────────────────────────────────────────────────

def collect() -> dict:
    findings: list[dict] = []
    findings.extend(check_ssh())
    findings.extend(check_firewall())
    findings.extend(check_users())
    findings.extend(check_failed_logins())
    findings.extend(check_auto_updates())

    critical = sum(1 for f in findings if f["severity"] == "critical" and f["status"] == "fail")
    warnings = sum(1 for f in findings if f["status"] == "warn")

    return {
        "findings": findings,
        "summary": {
            "critical": critical,
            "warnings": warnings,
            "total": len(findings),
        },
    }
