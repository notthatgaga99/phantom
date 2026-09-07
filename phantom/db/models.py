"""Database models for Phantom alerts system."""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
import json

Base = declarative_base()


class AlertStatus(enum.Enum):
    """Alert status enumeration."""
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"
    FIXED = "fixed"


class AlertSeverity(enum.Enum):
    """Alert severity enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RelationshipType(enum.Enum):
    """Alert relationship type enumeration."""
    CONFLICTS = "conflicts"
    RELATED = "related"
    DEPENDS_ON = "depends_on"
    BLOCKS = "blocks"


class FixStatus(enum.Enum):
    """Fix status enumeration."""
    PROPOSED = "proposed"
    IMPLEMENTED = "implemented"
    REJECTED = "rejected"


class Alert(Base):
    """Alert model for security alerts."""
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    alert_type = Column(String(255), nullable=False)
    severity = Column(SQLEnum(AlertSeverity), nullable=False)
    status = Column(SQLEnum(AlertStatus), default=AlertStatus.OPEN, nullable=False)
    timestamp = Column(DateTime, nullable=False)
    src_ip = Column(String(45))
    dst_ip = Column(String(45))
    src_port = Column(Integer)
    dst_port = Column(Integer)
    protocol = Column(String(10))
    bytes_transferred = Column(Integer)
    description = Column(Text)
    codebase_context = Column(Text)  # JSON string with file paths, line numbers, functions
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    fixes = relationship("AlertFix", back_populates="alert", cascade="all, delete-orphan")
    relationships_as_1 = relationship(
        "AlertRelationship",
        foreign_keys="AlertRelationship.alert_id_1",
        back_populates="alert_1",
        cascade="all, delete-orphan"
    )
    relationships_as_2 = relationship(
        "AlertRelationship",
        foreign_keys="AlertRelationship.alert_id_2",
        back_populates="alert_2",
        cascade="all, delete-orphan"
    )
    
    def to_dict(self):
        """Convert alert to dictionary."""
        return {
            "id": self.id,
            "alert_type": self.alert_type,
            "severity": self.severity.value if self.severity else None,
            "status": self.status.value if self.status else None,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "src_ip": self.src_ip,
            "dst_ip": self.dst_ip,
            "src_port": self.src_port,
            "dst_port": self.dst_port,
            "protocol": self.protocol,
            "bytes_transferred": self.bytes_transferred,
            "description": self.description,
            "codebase_context": json.loads(self.codebase_context) if self.codebase_context else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
    
    def get_codebase_context_dict(self):
        """Get codebase context as dictionary."""
        if self.codebase_context:
            try:
                return json.loads(self.codebase_context)
            except json.JSONDecodeError:
                return {}
        return {}


class AlertFix(Base):
    """Alert fix model for tracking fixes and solutions."""
    __tablename__ = "alert_fixes"
    
    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(Integer, ForeignKey("alerts.id"), nullable=False)
    fix_description = Column(Text, nullable=False)
    code_changes = Column(Text)  # Code snippets, file paths, or diff
    status = Column(SQLEnum(FixStatus), default=FixStatus.PROPOSED, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String(255))
    
    # Relationships
    alert = relationship("Alert", back_populates="fixes")
    
    def to_dict(self):
        """Convert fix to dictionary."""
        return {
            "id": self.id,
            "alert_id": self.alert_id,
            "fix_description": self.fix_description,
            "code_changes": self.code_changes,
            "status": self.status.value if self.status else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "created_by": self.created_by
        }


class AlertRelationship(Base):
    """Alert relationship model for tracking conflicts and dependencies."""
    __tablename__ = "alert_relationships"
    
    id = Column(Integer, primary_key=True, index=True)
    alert_id_1 = Column(Integer, ForeignKey("alerts.id"), nullable=False)
    alert_id_2 = Column(Integer, ForeignKey("alerts.id"), nullable=False)
    relationship_type = Column(SQLEnum(RelationshipType), nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    alert_1 = relationship("Alert", foreign_keys=[alert_id_1], back_populates="relationships_as_1")
    alert_2 = relationship("Alert", foreign_keys=[alert_id_2], back_populates="relationships_as_2")
    
    def to_dict(self):
        """Convert relationship to dictionary."""
        return {
            "id": self.id,
            "alert_id_1": self.alert_id_1,
            "alert_id_2": self.alert_id_2,
            "relationship_type": self.relationship_type.value if self.relationship_type else None,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }









