"""
Agent-facing endpoints.
POST /api/v1/agents/report  – receives metrics from running agents.
"""
import json
import time

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth import verify_agent_token
from database import get_db
from models import AgentToken, Metric, Server

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])

# ── Pydantic input schema ─────────────────────────────────────────────────────

class AgentReport(BaseModel):
    host_id:    str
    hostname:   str
    os:         str
    os_version: str
    arch:       str
    timestamp:  float
    system:     dict
    services:   dict
    docker:     dict
    security:   dict = {}


# ── Endpoint ──────────────────────────────────────────────────────────────────

@router.post("/report", status_code=204)
def receive_report(
    report: AgentReport,
    token_record: AgentToken = Depends(verify_agent_token),
    db: Session = Depends(get_db),
):
    # Upsert server record
    server = db.query(Server).filter(Server.host_id == report.host_id).first()
    if server:
        server.hostname   = report.hostname
        server.os         = report.os
        server.os_version = report.os_version
        server.arch       = report.arch
        server.last_seen  = report.timestamp
    else:
        server = Server(
            host_id    = report.host_id,
            hostname   = report.hostname,
            os         = report.os,
            os_version = report.os_version,
            arch       = report.arch,
            token      = token_record.token,
            last_seen  = report.timestamp,
        )
        db.add(server)
        # Bind token to this host_id
        token_record.host_id = report.host_id

    # Store metric snapshot
    sys = report.system
    svc = report.services
    metric = Metric(
        host_id      = report.host_id,
        timestamp    = report.timestamp,
        cpu_json     = json.dumps(sys.get("cpu")),
        memory_json  = json.dumps(sys.get("memory")),
        disks_json   = json.dumps(sys.get("disks")),
        network_json = json.dumps(sys.get("network")),
        uptime_json  = json.dumps(sys.get("uptime")),
        services_json = json.dumps(svc.get("systemd_services")),
        ports_json    = json.dumps(svc.get("open_ports")),
        docker_json   = json.dumps(report.docker),
        audit_json    = json.dumps(report.security),
    )
    db.add(metric)
    db.commit()
