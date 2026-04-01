"""
Alert endpoints (require JWT auth).

GET  /api/v1/alerts          – recent alert history
GET  /api/v1/alerts/config   – Telegram config status
POST /api/v1/alerts/test     – send a test Telegram message
"""
import asyncio
import os

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from auth import verify_dashboard_token
from database import get_db
from models import Alert

router = APIRouter(
    prefix="/api/v1/alerts",
    tags=["alerts"],
    dependencies=[Depends(verify_dashboard_token)],
)


@router.get("")
def list_alerts(limit: int = 100, db: Session = Depends(get_db)):
    rows = (
        db.query(Alert)
        .order_by(Alert.timestamp.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id":         r.id,
            "host_id":    r.host_id,
            "hostname":   r.hostname,
            "timestamp":  r.timestamp,
            "alert_type": r.alert_type,
            "message":    r.message,
            "sent":       r.sent,
        }
        for r in rows
    ]


@router.get("/config")
def get_config():
    token   = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
    return {
        "telegram_configured": bool(token and chat_id),
        "cpu_threshold":  float(os.environ.get("ALERT_CPU_THRESHOLD",  "90")),
        "mem_threshold":  float(os.environ.get("ALERT_MEM_THRESHOLD",  "90")),
        "disk_threshold": float(os.environ.get("ALERT_DISK_THRESHOLD", "90")),
        "cooldown_minutes": int(os.environ.get("ALERT_COOLDOWN_MINUTES", "60")),
    }


@router.post("/test")
async def send_test(db: Session = Depends(get_db)):
    from alerting import send_telegram, _save_alert
    msg = "✅ <b>ServerGuard</b>\nTest message — Telegram alerting is working!"
    sent = await send_telegram(msg)
    if sent:
        _save_alert(db, "test", "test", "test", msg, True)
    return {"sent": sent}
