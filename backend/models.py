"""
SQLAlchemy ORM models.
"""
import time
from sqlalchemy import Column, String, Float, Integer, Text, Boolean
from database import Base


class Server(Base):
    """A registered host running the ServerGuard agent."""
    __tablename__ = "servers"

    host_id     = Column(String(16), primary_key=True, index=True)
    hostname    = Column(String(255), nullable=False)
    os          = Column(String(64))
    os_version  = Column(String(255))
    arch        = Column(String(32))
    token       = Column(String(64), unique=True, nullable=False, index=True)
    last_seen   = Column(Float, default=0.0)
    created_at  = Column(Float, default=lambda: time.time())
    is_active   = Column(Boolean, default=True)


class Metric(Base):
    """
    Point-in-time snapshot of system metrics for a server.
    JSON blobs keep the schema flexible during MVP iteration.
    """
    __tablename__ = "metrics"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    host_id     = Column(String(16), index=True, nullable=False)
    timestamp   = Column(Float, nullable=False, index=True)

    # System metrics – stored as JSON strings
    cpu_json     = Column(Text)
    memory_json  = Column(Text)
    disks_json   = Column(Text)
    network_json = Column(Text)
    uptime_json  = Column(Text)

    # Services & Docker – stored as JSON strings
    services_json = Column(Text)
    ports_json    = Column(Text)
    docker_json   = Column(Text)

    # Security audit findings
    audit_json    = Column(Text)


class Service(Base):
    """User-managed service bookmarks, optionally auto-discovered from Docker."""
    __tablename__ = "services"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    name        = Column(String(255), nullable=False)
    url         = Column(String(500), nullable=False)
    description = Column(String(500), default="")
    icon        = Column(String(50), default="default")
    color       = Column(String(20), default="#0ea5e9")
    host_id     = Column(String(16), default="")
    container   = Column(String(255), default="")
    visible     = Column(Boolean, default=True)
    sort_order  = Column(Integer, default=0)
    created_at  = Column(Float, default=lambda: time.time())


class Alert(Base):
    """Alert history — one row per fired alert."""
    __tablename__ = "alerts"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    host_id    = Column(String(16), index=True)
    hostname   = Column(String(255))
    timestamp  = Column(Float, nullable=False, index=True)
    alert_type = Column(String(64))
    message    = Column(Text)
    sent       = Column(Boolean, default=False)


class AgentToken(Base):
    """
    Tokens used by agents to authenticate against the backend.
    One token per server, generated on the dashboard.
    """
    __tablename__ = "agent_tokens"

    token       = Column(String(64), primary_key=True)
    host_id     = Column(String(16), index=True)
    label       = Column(String(255), default="")
    created_at  = Column(Float, default=lambda: time.time())
    is_active   = Column(Boolean, default=True)
