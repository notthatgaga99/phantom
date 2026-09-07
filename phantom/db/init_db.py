"""Initialize Phantom database with sample data."""

import logging
import json
from datetime import datetime
from sqlalchemy.orm import Session

from .database import init_database, get_db_session
from .models import Alert, AlertFix, AlertRelationship, AlertStatus, AlertSeverity, RelationshipType, FixStatus
from .realistic_data import create_all_realistic_data

logger = logging.getLogger(__name__)


def create_sample_alerts(session: Session):
    """Create sample alerts for testing.
    
    Args:
        session: Database session
    """
    try:
        # Check if alerts already exist
        existing = session.query(Alert).first()
        if existing:
            logger.info("Sample alerts already exist, skipping creation")
            return
        
        # Create sample alerts
        alerts = [
            Alert(
                id=1207,
                alert_type="SQL Injection",
                severity=AlertSeverity.HIGH,
                status=AlertStatus.OPEN,
                timestamp=datetime(2024, 1, 15, 10, 30, 0),
                src_ip="192.168.1.100",
                dst_ip="10.0.0.1",
                src_port=80,
                dst_port=443,
                protocol="TCP",
                bytes_transferred=1024,
                description="Potential SQL injection vulnerability detected in user authentication",
                codebase_context=json.dumps({"file_path": "api/auth.py", "line_number": 45, "function": "authenticate_user", "code_snippet": "query = f\"SELECT * FROM users WHERE username='{username}' AND password='{password}'\""})
            ),
            Alert(
                id=369,
                alert_type="Path Traversal",
                severity=AlertSeverity.MEDIUM,
                status=AlertStatus.INVESTIGATING,
                timestamp=datetime(2024, 1, 16, 14, 20, 0),
                src_ip="192.168.1.101",
                dst_ip="10.0.0.2",
                src_port=8080,
                dst_port=443,
                protocol="TCP",
                bytes_transferred=2048,
                description="Unvalidated file path access detected",
                codebase_context=json.dumps({"file_path": "file_handler.py", "line_number": 33, "function": "read_file", "code_snippet": "with open(user_input_path, \"r\") as f:"})
            ),
            Alert(
                id=823,
                alert_type="Performance Issue",
                severity=AlertSeverity.LOW,
                status=AlertStatus.OPEN,
                timestamp=datetime(2024, 1, 17, 9, 15, 0),
                src_ip="192.168.1.102",
                dst_ip="10.0.0.3",
                src_port=443,
                dst_port=443,
                protocol="TCP",
                bytes_transferred=4096,
                description="Slow validation layer causing performance bottleneck",
                codebase_context='{"file_path": "payment/processor.py", "line_number": 115, "function": "process_payment", "code_snippet": "for i in range(1000): validate(data)"}'
            ),
            Alert(
                id=456,
                alert_type="Code Injection",
                severity=AlertSeverity.CRITICAL,
                status=AlertStatus.OPEN,
                timestamp=datetime(2024, 1, 18, 11, 45, 0),
                src_ip="192.168.1.103",
                dst_ip="10.0.0.4",
                src_port=22,
                dst_port=443,
                protocol="TCP",
                bytes_transferred=512,
                description="eval() usage with user input detected",
                codebase_context='{"file_path": "utils.py", "line_number": 41, "function": "process_template", "code_snippet": "result = eval(user_input)"}'
            )
        ]
        
        for alert in alerts:
            session.add(alert)
        
        session.commit()
        logger.info(f"Created {len(alerts)} sample alerts")
        
        # Create sample fixes
        fixes = [
            AlertFix(
                alert_id=1207,
                fix_description="Use parameterized queries instead of string concatenation",
                code_changes="Replace: query = f\"SELECT * FROM users WHERE username='{username}'\nWith: query = \"SELECT * FROM users WHERE username=?\"\ncursor.execute(query, (username,))",
                status=FixStatus.PROPOSED,
                created_by="system"
            ),
            AlertFix(
                alert_id=369,
                fix_description="Add input validation layer before file operations",
                code_changes="Add: validated_path = validate_path(user_input_path)\nThen: with open(validated_path, \"r\") as f:",
                status=FixStatus.PROPOSED,
                created_by="system"
            ),
            AlertFix(
                alert_id=823,
                fix_description="Optimize validation logic, remove redundant checks",
                code_changes="Replace: for i in range(1000): validate(data)\nWith: if not fast_validator.validate(data): raise ValidationError",
                status=FixStatus.PROPOSED,
                created_by="system"
            )
        ]
        
        for fix in fixes:
            session.add(fix)
        
        session.commit()
        logger.info(f"Created {len(fixes)} sample fixes")
        
        # Create sample relationships
        relationships = [
            AlertRelationship(
                alert_id_1=369,
                alert_id_2=823,
                relationship_type=RelationshipType.CONFLICTS,
                description="Alert #369 wants to ADD validation, Alert #823 wants to REMOVE/OPTIMIZE validation. Both target payment/processor.py"
            ),
            AlertRelationship(
                alert_id_1=1207,
                alert_id_2=456,
                relationship_type=RelationshipType.RELATED,
                description="Both alerts involve code injection vulnerabilities in different contexts"
            )
        ]
        
        for rel in relationships:
            session.add(rel)
        
        session.commit()
        logger.info(f"Created {len(relationships)} sample relationships")
        
    except Exception as e:
        logger.error(f"Error creating sample data: {e}")
        session.rollback()
        raise


def init_phantom_database(use_realistic_data: bool = True):
    """Initialize Phantom database with schema and sample data.
    
    Args:
        use_realistic_data: If True, use realistic data from codebases. If False, use simple sample data.
    """
    try:
        logger.info("Initializing Phantom database...")
        
        # Initialize database (creates tables)
        init_database()
        
        # Create data
        with get_db_session() as session:
            if use_realistic_data:
                # Check if realistic data already exists
                existing = session.query(Alert).filter(Alert.id >= 2000).first()
                if existing:
                    logger.info("Realistic data already exists, skipping creation")
                else:
                    alerts_count, fixes_count, rels_count = create_all_realistic_data(session)
                    logger.info(f"Created {alerts_count} realistic alerts, {fixes_count} fixes, {rels_count} relationships")
            else:
                # Use simple sample data
                create_sample_alerts(session)
        
        logger.info("Phantom database initialized successfully")
        
    except Exception as e:
        logger.error(f"Error initializing Phantom database: {e}")
        raise


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Initialize database
    init_phantom_database()

