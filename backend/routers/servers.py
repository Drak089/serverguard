"""
Dashboard-facing endpoints (require JWT auth).

GET  /api/v1/servers              – list all servers
GET  /api/v1/servers/{host_id}    – server detail + latest metrics
GET  /api/v1/servers/{host_id}/history?minutes=60  – metric history
POST /api/v1/servers/tokens       – create a new agent token
"""
import json
import time

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth import generate_agent_token, verify_dashboard_token
from database import get_db
from models import AgentToken, Metric, Server

router = APIRouter(
    prefix="/api/v1/servers",
    tags=["servers"],
    dependencies=[Depends(verify_dashboard_token)],
)

ONLINE_THRESHOLD = 90  # seconds – server is "online" if seen within this window


def _status(last_seen: float) -> str:
    age = time.time() - last_seen
    if age < ONLINE_THRESHOLD:
        return "online"
    if age < 600:
        return "warning"
    return "offline"


def _parse(json_str) -> dict | list | None:
    if json_str is None:
        return None
    try:
        return json.loads(json_str)
    except (ValueError, TypeError):
        return None


# ── List servers ──────────────────────────────────────────────────────────────

@router.get("")
def list_servers(db: Session = Depends(get_db)):
    servers = db.query(Server).filter(Server.is_active == True).all()
    result = []
    for s in servers:
        latest = (
            db.query(Metric)
            .filter(Metric.host_id == s.host_id)
            .order_by(Metric.timestamp.desc())
            .first()
        )
        result.append({
            "host_id":   s.host_id,
            "hostname":  s.hostname,
            "os":        s.os,
            "arch":      s.arch,
            "last_seen": s.last_seen,
            "status":    _status(s.last_seen),
            "cpu_percent":    _parse(latest.cpu_json).get("percent") if latest and latest.cpu_json else None,
            "memory_percent": _parse(latest.memory_json).get("percent") if latest and latest.memory_json else None,
        })
    return result


# ── Server detail ─────────────────────────────────────────────────────────────

@router.get("/{host_id}")
def get_server(host_id: str, db: Session = Depends(get_db)):
    server = db.query(Server).filter(Server.host_id == host_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")

    latest = (
        db.query(Metric)
        .filter(Metric.host_id == host_id)
        .order_by(Metric.timestamp.desc())
        .first()
    )

    return {
        "host_id":    server.host_id,
        "hostname":   server.hostname,
        "os":         server.os,
        "os_version": server.os_version,
        "arch":       server.arch,
        "last_seen":  server.last_seen,
        "status":     _status(server.last_seen),
        "metrics": {
            "cpu":      _parse(latest.cpu_json)     if latest else None,
            "memory":   _parse(latest.memory_json)  if latest else None,
            "disks":    _parse(latest.disks_json)   if latest else None,
            "network":  _parse(latest.network_json) if latest else None,
            "uptime":   _parse(latest.uptime_json)  if latest else None,
            "services": _parse(latest.services_json) if latest else None,
            "ports":    _parse(latest.ports_json)   if latest else None,
            "docker":   _parse(latest.docker_json)  if latest else None,
            "audit":    _parse(latest.audit_json)   if latest else None,
        } if latest else None,
    }


# ── Metric history ────────────────────────────────────────────────────────────

@router.get("/{host_id}/history")
def get_history(host_id: str, minutes: int = 60, db: Session = Depends(get_db)):
    since = time.time() - minutes * 60
    rows = (
        db.query(Metric)
        .filter(Metric.host_id == host_id, Metric.timestamp >= since)
        .order_by(Metric.timestamp.asc())
        .all()
    )
    return [
        {
            "timestamp":      r.timestamp,
            "cpu_percent":    _parse(r.cpu_json).get("percent") if r.cpu_json else None,
            "memory_percent": _parse(r.memory_json).get("percent") if r.memory_json else None,
        }
        for r in rows
    ]


# ── Delete server ─────────────────────────────────────────────────────────────

@router.delete("/{host_id}", status_code=204)
def delete_server(host_id: str, db: Session = Depends(get_db)):
    server = db.query(Server).filter(Server.host_id == host_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found")
    # Delete metrics history and the server record
    db.query(Metric).filter(Metric.host_id == host_id).delete()
    db.delete(server)
    db.commit()


# ── Token management ──────────────────────────────────────────────────────────

class TokenCreate(BaseModel):
    label: str = ""


@router.post("/tokens", status_code=201)
def create_token(body: TokenCreate, db: Session = Depends(get_db)):
    token = AgentToken(
        token=generate_agent_token(),
        label=body.label,
    )
    db.add(token)
    db.commit()
    return {"token": token.token, "label": token.label}
