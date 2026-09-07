"""Database module for Phantom."""

from .models import (
    Base,
    Alert,
    AlertFix,
    AlertRelationship,
    AlertStatus,
    AlertSeverity,
    RelationshipType,
    FixStatus
)
from .database import (
    init_database,
    get_session,
    get_db_session,
    close_database,
    get_database_url
)

__all__ = [
    "Base",
    "Alert",
    "AlertFix",
    "AlertRelationship",
    "AlertStatus",
    "AlertSeverity",
    "RelationshipType",
    "FixStatus",
    "init_database",
    "get_session",
    "get_db_session",
    "close_database",
    "get_database_url"
]

