"""
ServerGuard Alerting Engine
Runs as a background task, checks server health every 60s,
sends Telegram notifications when thresholds are crossed.
"""
import asyncio
import json
import logging
import os
import time

import httpx
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Alert, Metric, Server

log = logging.getLogger("serverguard-alerts")

# ── Config from environment ───────────────────────────────────────────────────

TELEGRAM_TOKEN   = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

ALERT_CPU_THRESHOLD  = float(os.environ.get("ALERT_CPU_THRESHOLD",  "90"))
ALERT_MEM_THRESHOLD  = float(os.environ.get("ALERT_MEM_THRESHOLD",  "90"))
ALERT_DISK_THRESHOLD = float(os.environ.get("ALERT_DISK_THRESHOLD", "90"))
ALERT_COOLDOWN_SEC   = int(os.environ.get("ALERT_COOLDOWN_MINUTES", "60")) * 60

OFFLINE_THRESHOLD = 600  # seconds – matches servers router

CHECK_INTERVAL = 60  # seconds between alert checks

# ── In-memory cooldown tracker ────────────────────────────────────────────────
# key: (host_id, alert_type)  value: last_sent timestamp
_last_sent: dict[tuple, float] = {}


def _on_cooldown(host_id: str, alert_type: str) -> bool:
    key = (host_id, alert_type)
    last = _last_sent.get(key, 0)
    return (time.time() - last) < ALERT_COOLDOWN_SEC


def _mark_sent(host_id: str, alert_type: str) -> None:
    _last_sent[(host_id, alert_type)] = time.time()


def _clear_cooldown(host_id: str, alert_type: str) -> None:
    _last_sent.pop((host_id, alert_type), None)


# ── Telegram sender ───────────────────────────────────────────────────────────

async def send_telegram(message: str) -> bool:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return False
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(url, json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": message,
                "parse_mode": "HTML",
            })
            return resp.status_code == 200
    except Exception as e:
        log.warning("Telegram send failed: %s", e)
        return False


# ── Alert helpers ─────────────────────────────────────────────────────────────

def _save_alert(db: Session, host_id: str, hostname: str,
                alert_type: str, message: str, sent: bool) -> None:
    db.add(Alert(
        host_id    = host_id,
        hostname   = hostname,
        timestamp  = time.time(),
        alert_type = alert_type,
        message    = message,
        sent       = sent,
    ))
    db.commit()


async def _fire(db: Session, host_id: str, hostname: str,
                alert_type: str, message: str) -> None:
    if _on_cooldown(host_id, alert_type):
        return
    sent = await send_telegram(message)
    _mark_sent(host_id, alert_type)
    _save_alert(db, host_id, hostname, alert_type, message, sent)
    log.info("Alert [%s] %s – telegram sent: %s", alert_type, hostname, sent)


# ── Check logic ───────────────────────────────────────────────────────────────

def _parse(json_str) -> dict | list | None:
    if not json_str:
        return None
    try:
        return json.loads(json_str)
    except (ValueError, TypeError):
        return None


async def _check_servers() -> None:
    db: Session = SessionLocal()
    try:
        servers = db.query(Server).filter(Server.is_active == True).all()
        for server in servers:
            hid  = server.host_id
            name = server.hostname
            age  = time.time() - (server.last_seen or 0)
            is_offline = age > OFFLINE_THRESHOLD

            if is_offline:
                await _fire(db, hid, name, "offline",
                    f"🔴 <b>ServerGuard</b>\n"
                    f"<b>{name}</b> is <b>OFFLINE</b>\n"
                    f"Last seen {int(age // 60)} minutes ago")
                # Reset resource cooldowns so they re-fire when server comes back
                continue
            else:
                # Server is back online — fire recovery if we had an offline alert
                if _on_cooldown(hid, "offline"):
                    _clear_cooldown(hid, "offline")
                    await _fire(db, hid, name, "recovered",
                        f"✅ <b>ServerGuard</b>\n"
                        f"<b>{name}</b> is back <b>ONLINE</b>")

            # Resource checks — only when online
            latest = (
                db.query(Metric)
                .filter(Metric.host_id == hid)
                .order_by(Metric.timestamp.desc())
                .first()
            )
            if not latest:
                continue

            cpu = _parse(latest.cpu_json) or {}
            mem = _parse(latest.memory_json) or {}

            if (cpu_pct := cpu.get("percent")) is not None and cpu_pct >= ALERT_CPU_THRESHOLD:
                await _fire(db, hid, name, "cpu_high",
                    f"⚠️ <b>ServerGuard</b>\n"
                    f"<b>{name}</b> — CPU at <b>{cpu_pct}%</b>\n"
                    f"Threshold: {ALERT_CPU_THRESHOLD}%")
            else:
                _clear_cooldown(hid, "cpu_high")

            if (mem_pct := mem.get("percent")) is not None and mem_pct >= ALERT_MEM_THRESHOLD:
                await _fire(db, hid, name, "mem_high",
                    f"⚠️ <b>ServerGuard</b>\n"
                    f"<b>{name}</b> — Memory at <b>{mem_pct}%</b>\n"
                    f"Threshold: {ALERT_MEM_THRESHOLD}%")
            else:
                _clear_cooldown(hid, "mem_high")

            disks = _parse(latest.disks_json) or []
            for disk in disks:
                if disk.get("readonly"):
                    continue
                pct = disk.get("percent", 0)
                mp  = disk.get("mountpoint", "?")
                key = f"disk_high:{mp}"
                if pct >= ALERT_DISK_THRESHOLD:
                    await _fire(db, hid, name, key,
                        f"💾 <b>ServerGuard</b>\n"
                        f"<b>{name}</b> — Disk <code>{mp}</code> at <b>{pct}%</b>\n"
                        f"Threshold: {ALERT_DISK_THRESHOLD}%")
                else:
                    _clear_cooldown(hid, key)

    except Exception as e:
        log.error("Alert check error: %s", e)
    finally:
        db.close()


# ── Background task ───────────────────────────────────────────────────────────

async def alert_loop() -> None:
    log.info("Alert engine started (interval=%ss, telegram=%s)",
             CHECK_INTERVAL, "configured" if TELEGRAM_TOKEN else "not configured")
    while True:
        await asyncio.sleep(CHECK_INTERVAL)
        await _check_servers()
