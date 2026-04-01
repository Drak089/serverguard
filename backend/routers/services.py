"""
Service bookmark endpoints (require JWT auth).

GET    /api/v1/services           – list all services
POST   /api/v1/services           – create service
PUT    /api/v1/services/{id}      – update service
DELETE /api/v1/services/{id}      – delete service
GET    /api/v1/services/discover  – auto-discover from Docker data
"""
import json
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth import verify_dashboard_token
from database import get_db
from models import Metric, Server, Service

router = APIRouter(
    prefix="/api/v1/services",
    tags=["services"],
    dependencies=[Depends(verify_dashboard_token)],
)

# ── Known service icons (matched against container name) ──────────────────────

ICON_MAP = {
    "nextcloud":       {"icon": "nextcloud",  "color": "#0082c9"},
    "gitea":           {"icon": "gitea",      "color": "#609926"},
    "pihole":          {"icon": "pihole",     "color": "#f60d1a"},
    "paperless":       {"icon": "paperless",  "color": "#17541f"},
    "frigate":         {"icon": "frigate",    "color": "#0ea5e9"},
    "jellyfin":        {"icon": "jellyfin",   "color": "#9b59b6"},
    "plex":            {"icon": "plex",       "color": "#e5a00d"},
    "grafana":         {"icon": "grafana",    "color": "#f46800"},
    "portainer":       {"icon": "portainer",  "color": "#13bef9"},
    "vaultwarden":     {"icon": "vaultwarden","color": "#175ddc"},
    "bitwarden":       {"icon": "vaultwarden","color": "#175ddc"},
    "homeassistant":   {"icon": "homeassistant","color": "#18bcf2"},
    "homepage":        {"icon": "homepage",   "color": "#6366f1"},
    "triliumnext":     {"icon": "trilium",    "color": "#7c3aed"},
    "trilium":         {"icon": "trilium",    "color": "#7c3aed"},
    "immich":          {"icon": "immich",     "color": "#4250af"},
    "prowlarr":        {"icon": "prowlarr",   "color": "#f97316"},
    "sonarr":          {"icon": "sonarr",     "color": "#35c5f4"},
    "radarr":          {"icon": "radarr",     "color": "#ffc230"},
    "overseerr":       {"icon": "overseerr",  "color": "#6366f1"},
    "uptime":          {"icon": "uptime-kuma","color": "#5cdd8b"},
    "dockhand":        {"icon": "docker",     "color": "#2496ed"},
    "newt":            {"icon": "pangolin",   "color": "#e11d48"},
    "pangolin":        {"icon": "pangolin",   "color": "#e11d48"},
}

def _icon_for(container_name: str) -> dict:
    name = container_name.lower()
    for key, meta in ICON_MAP.items():
        if key in name:
            return meta
    return {"icon": "default", "color": "#6b7280"}


def _first_host_port(ports_str: str) -> int | None:
    """Extract first publicly-bound host port from Docker ports string."""
    if not ports_str:
        return None
    m = re.search(r'0\.0\.0\.0:(\d+)->', ports_str)
    if m:
        return int(m.group(1))
    m = re.search(r':::(\d+)->', ports_str)
    if m:
        return int(m.group(1))
    return None


def _parse(json_str) -> dict | list | None:
    if not json_str:
        return None
    try:
        return json.loads(json_str)
    except (ValueError, TypeError):
        return None


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("")
def list_services(db: Session = Depends(get_db)):
    rows = db.query(Service).filter(Service.visible == True).order_by(Service.sort_order, Service.id).all()
    return [_serialize(s) for s in rows]


@router.get("/discover")
def discover_services(db: Session = Depends(get_db)):
    """Scan Docker data from all servers and suggest services."""
    suggestions = []
    servers = db.query(Server).filter(Server.is_active == True).all()

    for server in servers:
        latest = (
            db.query(Metric)
            .filter(Metric.host_id == server.host_id)
            .order_by(Metric.timestamp.desc())
            .first()
        )
        if not latest:
            continue
        docker = _parse(latest.docker_json) or {}
        containers = docker.get("containers") or []

        for c in containers:
            if c.get("state") != "running":
                continue
            port = _first_host_port(c.get("ports", ""))
            if not port:
                continue

            meta = _icon_for(c["name"])
            suggestions.append({
                "name":      c["name"].replace("-", " ").replace("_", " ").title(),
                "url":       f"http://{server.hostname}:{port}",
                "icon":      meta["icon"],
                "color":     meta["color"],
                "host_id":   server.host_id,
                "hostname":  server.hostname,
                "container": c["name"],
                "port":      port,
            })

    # Filter out already-saved containers
    saved_containers = {s.container for s in db.query(Service).all() if s.container}
    suggestions = [s for s in suggestions if s["container"] not in saved_containers]

    return suggestions


class ServiceCreate(BaseModel):
    name:        str
    url:         str
    description: str  = ""
    icon:        str  = "default"
    color:       str  = "#0ea5e9"
    host_id:     str  = ""
    container:   str  = ""
    sort_order:  int  = 0


@router.post("", status_code=201)
def create_service(body: ServiceCreate, db: Session = Depends(get_db)):
    svc = Service(**body.model_dump())
    db.add(svc)
    db.commit()
    db.refresh(svc)
    return _serialize(svc)


class ServiceUpdate(BaseModel):
    name:        str | None = None
    url:         str | None = None
    description: str | None = None
    icon:        str | None = None
    color:       str | None = None
    visible:     bool | None = None
    sort_order:  int | None = None


@router.put("/{service_id}")
def update_service(service_id: int, body: ServiceUpdate, db: Session = Depends(get_db)):
    svc = db.query(Service).filter(Service.id == service_id).first()
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(svc, field, value)
    db.commit()
    return _serialize(svc)


@router.delete("/{service_id}", status_code=204)
def delete_service(service_id: int, db: Session = Depends(get_db)):
    svc = db.query(Service).filter(Service.id == service_id).first()
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")
    db.delete(svc)
    db.commit()


def _serialize(s: Service) -> dict:
    return {
        "id":          s.id,
        "name":        s.name,
        "url":         s.url,
        "description": s.description,
        "icon":        s.icon,
        "color":       s.color,
        "host_id":     s.host_id,
        "container":   s.container,
        "visible":     s.visible,
        "sort_order":  s.sort_order,
    }
