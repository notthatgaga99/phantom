"""Create realistic alerts based on real codebases."""

import json
from datetime import datetime, timedelta
from typing import List
from .models import Alert, AlertFix, AlertRelationship, AlertStatus, AlertSeverity, RelationshipType, FixStatus


def create_calculator_alerts() -> List[Alert]:
    """Create realistic alerts for calculator codebase."""
    alerts = [
        Alert(
            id=2001,
            alert_type="Code Injection (eval)",
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(days=2),
            src_ip="10.0.0.100",
            dst_ip="192.168.1.50",
            src_port=443,
            dst_port=8000,
            protocol="TCP",
            bytes_transferred=512,
            description="eval() function used with user input in evaluate_expression() method. Allows arbitrary code execution.",
            codebase_context=json.dumps({
                "file_path": "calculator/calculator.py",
                "line_number": 45,
                "function": "evaluate_expression",
                "code_snippet": "result = eval(expression)  # DANGEROUS: User input in eval()",
                "vulnerability_type": "CWE-95",
                "severity": "CRITICAL",
                "impact": "Arbitrary code execution, complete system compromise"
            })
        ),
        Alert(
            id=2002,
            alert_type="Deserialization (pickle)",
            severity=AlertSeverity.HIGH,
            status=AlertStatus.INVESTIGATING,
            timestamp=datetime.now() - timedelta(days=1),
            src_ip="10.0.0.101",
            dst_ip="192.168.1.50",
            src_port=443,
            dst_port=8000,
            protocol="TCP",
            bytes_transferred=1024,
            description="pickle.loads() used with user-controlled base64 input in save_config(). Allows arbitrary object deserialization.",
            codebase_context=json.dumps({
                "file_path": "calculator/calculator.py",
                "line_number": 58,
                "function": "save_config",
                "code_snippet": "self.config = pickle.loads(decoded)  # DANGEROUS: Unpickle user input",
                "vulnerability_type": "CWE-502",
                "severity": "HIGH",
                "impact": "Remote code execution via malicious pickle object"
            })
        ),
        Alert(
            id=2003,
            alert_type="Path Traversal",
            severity=AlertSeverity.MEDIUM,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(hours=12),
            src_ip="10.0.0.102",
            dst_ip="192.168.1.50",
            src_port=443,
            dst_port=8000,
            protocol="TCP",
            bytes_transferred=256,
            description="Unvalidated file path in load_history() allows directory traversal attacks.",
            codebase_context=json.dumps({
                "file_path": "calculator/calculator.py",
                "line_number": 67,
                "function": "load_history",
                "code_snippet": "filepath = f\"history/{filename}\"  # No validation\nwith open(filepath, 'r') as f:",
                "vulnerability_type": "CWE-22",
                "severity": "MEDIUM",
                "impact": "Unauthorized file access, information disclosure"
            })
        ),
        Alert(
            id=2004,
            alert_type="Command Injection",
            severity=AlertSeverity.HIGH,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(hours=6),
            src_ip="10.0.0.103",
            dst_ip="192.168.1.50",
            src_port=443,
            dst_port=8000,
            protocol="TCP",
            bytes_transferred=2048,
            description="os.system() used with user input in export_results() allows command injection.",
            codebase_context=json.dumps({
                "file_path": "calculator/calculator.py",
                "line_number": 75,
                "function": "export_results",
                "code_snippet": "os.system(f\"echo '{command}' > results.txt\")  # DANGEROUS: User input in command",
                "vulnerability_type": "CWE-78",
                "severity": "HIGH",
                "impact": "Remote code execution, system compromise"
            })
        ),
        Alert(
            id=2005,
            alert_type="Code Injection (exec)",
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(hours=3),
            src_ip="10.0.0.104",
            dst_ip="192.168.1.50",
            src_port=443,
            dst_port=8000,
            protocol="TCP",
            bytes_transferred=512,
            description="exec() used with user input in execute_calculation() allows arbitrary code execution.",
            codebase_context=json.dumps({
                "file_path": "calculator/calculator.py",
                "line_number": 88,
                "function": "execute_calculation",
                "code_snippet": "exec(f\"result = {formula}\", namespace)  # DANGEROUS: User input in exec()",
                "vulnerability_type": "CWE-95",
                "severity": "CRITICAL",
                "impact": "Arbitrary code execution, complete system compromise"
            })
        )
    ]
    return alerts


def create_crawler_alerts() -> List[Alert]:
    """Create realistic alerts for web crawler codebase."""
    alerts = [
        Alert(
            id=3001,
            alert_type="SQL Injection",
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(days=3),
            src_ip="172.16.0.50",
            dst_ip="10.0.0.200",
            src_port=80,
            dst_port=5432,
            protocol="TCP",
            bytes_transferred=1536,
            description="String interpolation in SQL query in save_to_database() allows SQL injection attacks.",
            codebase_context=json.dumps({
                "file_path": "web_crawler/crawler.py",
                "line_number": 32,
                "function": "save_to_database",
                "code_snippet": "query = f\"INSERT INTO crawler_data (user_id, data) VALUES ('{user_id}', '{data}')\"\ncursor.execute(query)",
                "vulnerability_type": "CWE-89",
                "severity": "CRITICAL",
                "impact": "Database compromise, data exfiltration, data manipulation"
            })
        ),
        Alert(
            id=3002,
            alert_type="SSRF (Server-Side Request Forgery)",
            severity=AlertSeverity.HIGH,
            status=AlertStatus.INVESTIGATING,
            timestamp=datetime.now() - timedelta(days=2),
            src_ip="172.16.0.51",
            dst_ip="10.0.0.200",
            src_port=443,
            dst_port=8000,
            protocol="TCP",
            bytes_transferred=4096,
            description="No URL validation in crawl_page() allows SSRF attacks to internal resources.",
            codebase_context=json.dumps({
                "file_path": "web_crawler/crawler.py",
                "line_number": 18,
                "function": "crawl_page",
                "code_snippet": "response = requests.get(url, verify=False, timeout=10)  # No validation of URL",
                "vulnerability_type": "CWE-918",
                "severity": "HIGH",
                "impact": "Access to internal services, information disclosure, port scanning"
            })
        ),
        Alert(
            id=3003,
            alert_type="Insecure TLS (verify=False)",
            severity=AlertSeverity.MEDIUM,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(days=1),
            src_ip="172.16.0.52",
            dst_ip="10.0.0.200",
            src_port=443,
            dst_port=443,
            protocol="TCP",
            bytes_transferred=8192,
            description="requests.get() called with verify=False in multiple locations, disabling SSL certificate verification.",
            codebase_context=json.dumps({
                "file_path": "web_crawler/crawler.py",
                "line_number": 19,
                "function": "crawl_page",
                "code_snippet": "response = requests.get(url, verify=False, timeout=10)  # CWE-295: Insecure TLS",
                "vulnerability_type": "CWE-295",
                "severity": "MEDIUM",
                "impact": "Man-in-the-middle attacks, data interception"
            })
        ),
        Alert(
            id=3004,
            alert_type="Path Traversal",
            severity=AlertSeverity.MEDIUM,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(hours=18),
            src_ip="172.16.0.53",
            dst_ip="10.0.0.200",
            src_port=443,
            dst_port=8000,
            protocol="TCP",
            bytes_transferred=512,
            description="Unvalidated file path in load_config() and download_file() allows directory traversal.",
            codebase_context=json.dumps({
                "file_path": "web_crawler/crawler.py",
                "line_number": 48,
                "function": "load_config",
                "code_snippet": "filepath = f\"configs/{config_file}\"  # No validation\nwith open(filepath, 'r') as f:",
                "vulnerability_type": "CWE-22",
                "severity": "MEDIUM",
                "impact": "Unauthorized file access, information disclosure"
            })
        ),
        Alert(
            id=3005,
            alert_type="Command Injection",
            severity=AlertSeverity.HIGH,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(hours=9),
            src_ip="172.16.0.54",
            dst_ip="10.0.0.200",
            src_port=443,
            dst_port=8000,
            protocol="TCP",
            bytes_transferred=1024,
            description="os.system() used with user input in execute_command() allows command injection.",
            codebase_context=json.dumps({
                "file_path": "web_crawler/crawler.py",
                "line_number": 54,
                "function": "execute_command",
                "code_snippet": "os.system(f\"wget {command}\")  # DANGEROUS: User input in command",
                "vulnerability_type": "CWE-78",
                "severity": "HIGH",
                "impact": "Remote code execution, system compromise"
            })
        ),
        Alert(
            id=3006,
            alert_type="Code Injection (eval)",
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(hours=4),
            src_ip="172.16.0.55",
            dst_ip="10.0.0.200",
            src_port=443,
            dst_port=8000,
            protocol="TCP",
            bytes_transferred=256,
            description="eval() used with user input in process_url() allows arbitrary code execution.",
            codebase_context=json.dumps({
                "file_path": "web_crawler/crawler.py",
                "line_number": 60,
                "function": "process_url",
                "code_snippet": "result = eval(f\"urlparse('{url}')\")  # DANGEROUS: eval with user input",
                "vulnerability_type": "CWE-95",
                "severity": "CRITICAL",
                "impact": "Arbitrary code execution, complete system compromise"
            })
        ),
        Alert(
            id=3007,
            alert_type="Code Injection (exec)",
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(hours=2),
            src_ip="172.16.0.56",
            dst_ip="10.0.0.200",
            src_port=443,
            dst_port=8000,
            protocol="TCP",
            bytes_transferred=512,
            description="exec() used with user input in run_custom_script() allows arbitrary code execution.",
            codebase_context=json.dumps({
                "file_path": "web_crawler/crawler.py",
                "line_number": 72,
                "function": "run_custom_script",
                "code_snippet": "exec(script_content)  # DANGEROUS: Direct exec of user input",
                "vulnerability_type": "CWE-95",
                "severity": "CRITICAL",
                "impact": "Arbitrary code execution, complete system compromise"
            })
        ),
        Alert(
            id=3008,
            alert_type="Deserialization (pickle)",
            severity=AlertSeverity.HIGH,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(hours=1),
            src_ip="172.16.0.57",
            dst_ip="10.0.0.200",
            src_port=443,
            dst_port=8000,
            protocol="TCP",
            bytes_transferred=2048,
            description="pickle.loads() used with user input in save_session() allows arbitrary object deserialization.",
            codebase_context=json.dumps({
                "file_path": "web_crawler/crawler.py",
                "line_number": 76,
                "function": "save_session",
                "code_snippet": "self.session = pickle.loads(decoded)  # DANGEROUS: Unpickle user input",
                "vulnerability_type": "CWE-502",
                "severity": "HIGH",
                "impact": "Remote code execution via malicious pickle object"
            })
        ),
        Alert(
            id=3009,
            alert_type="SQL Injection",
            severity=AlertSeverity.CRITICAL,
            status=AlertStatus.OPEN,
            timestamp=datetime.now() - timedelta(minutes=30),
            src_ip="172.16.0.58",
            dst_ip="10.0.0.200",
            src_port=443,
            dst_port=5432,
            protocol="TCP",
            bytes_transferred=1024,
            description="String interpolation in SQL query in query_database() allows SQL injection.",
            codebase_context=json.dumps({
                "file_path": "web_crawler/crawler.py",
                "line_number": 82,
                "function": "query_database",
                "code_snippet": "query = f\"SELECT * FROM crawler_data WHERE user_id = '{user_input}'\"\ncursor.execute(query)",
                "vulnerability_type": "CWE-89",
                "severity": "CRITICAL",
                "impact": "Database compromise, data exfiltration"
            })
        )
    ]
    return alerts


def create_realistic_fixes() -> List[AlertFix]:
    """Create realistic fixes for alerts."""
    fixes = [
        # Calculator fixes
        AlertFix(
            alert_id=2001,
            fix_description="Replace eval() with safe expression parser (ast.literal_eval or custom parser)",
            code_changes="Replace: result = eval(expression)\nWith: result = safe_evaluate(expression)  # Use ast.literal_eval or custom parser",
            status=FixStatus.PROPOSED,
            created_by="security_team"
        ),
        AlertFix(
            alert_id=2002,
            fix_description="Replace pickle with JSON for configuration storage",
            code_changes="Replace: self.config = pickle.loads(decoded)\nWith: self.config = json.loads(decoded)",
            status=FixStatus.PROPOSED,
            created_by="security_team"
        ),
        AlertFix(
            alert_id=2003,
            fix_description="Validate and sanitize file paths using os.path.normpath and allowlist",
            code_changes="Add: validated_path = validate_path(filename)\nThen: with open(validated_path, 'r') as f:",
            status=FixStatus.PROPOSED,
            created_by="security_team"
        ),
        AlertFix(
            alert_id=2004,
            fix_description="Replace os.system() with subprocess.run() with shell=False and parameterized arguments",
            code_changes="Replace: os.system(f\"echo '{command}' > results.txt\")\nWith: subprocess.run(['echo', command], stdout=open('results.txt', 'w'), shell=False)",
            status=FixStatus.PROPOSED,
            created_by="security_team"
        ),
        # Crawler fixes
        AlertFix(
            alert_id=3001,
            fix_description="Use parameterized queries with placeholders",
            code_changes="Replace: query = f\"INSERT INTO crawler_data (user_id, data) VALUES ('{user_id}', '{data}')\"\nWith: query = \"INSERT INTO crawler_data (user_id, data) VALUES (?, ?)\"\ncursor.execute(query, (user_id, data))",
            status=FixStatus.PROPOSED,
            created_by="security_team"
        ),
        AlertFix(
            alert_id=3002,
            fix_description="Validate URLs against allowlist and block internal IP ranges",
            code_changes="Add: if not is_url_allowed(url): raise ValueError('URL not allowed')\nThen: response = requests.get(url, verify=True)",
            status=FixStatus.PROPOSED,
            created_by="security_team"
        ),
        AlertFix(
            alert_id=3003,
            fix_description="Enable SSL certificate verification (remove verify=False)",
            code_changes="Replace: requests.get(url, verify=False)\nWith: requests.get(url, verify=True)",
            status=FixStatus.PROPOSED,
            created_by="security_team"
        ),
        AlertFix(
            alert_id=3009,
            fix_description="Use parameterized queries with placeholders",
            code_changes="Replace: query = f\"SELECT * FROM crawler_data WHERE user_id = '{user_input}'\"\nWith: query = \"SELECT * FROM crawler_data WHERE user_id = ?\"\ncursor.execute(query, (user_input,))",
            status=FixStatus.PROPOSED,
            created_by="security_team"
        )
    ]
    return fixes


def create_realistic_relationships() -> List[AlertRelationship]:
    """Create realistic relationships between alerts."""
    relationships = [
        # Calculator relationships
        AlertRelationship(
            alert_id_1=2001,
            alert_id_2=2005,
            relationship_type=RelationshipType.RELATED,
            description="Both alerts involve code injection vulnerabilities (eval and exec) in calculator codebase"
        ),
        # Crawler relationships
        AlertRelationship(
            alert_id_1=3001,
            alert_id_2=3009,
            relationship_type=RelationshipType.RELATED,
            description="Both alerts involve SQL injection in different functions of the crawler"
        ),
        AlertRelationship(
            alert_id_1=3002,
            alert_id_2=3003,
            relationship_type=RelationshipType.RELATED,
            description="Both alerts involve insecure HTTP requests in crawl_page() function"
        ),
        AlertRelationship(
            alert_id_1=3006,
            alert_id_2=3007,
            relationship_type=RelationshipType.RELATED,
            description="Both alerts involve code injection (eval and exec) in crawler codebase"
        )
    ]
    return relationships


def create_all_realistic_data(session):
    """Create all realistic alerts, fixes, and relationships."""
    import json
    
    # Create calculator alerts
    calc_alerts = create_calculator_alerts()
    for alert in calc_alerts:
        session.add(alert)
    
    # Create crawler alerts
    crawler_alerts = create_crawler_alerts()
    for alert in crawler_alerts:
        session.add(alert)
    
    session.commit()
    
    # Create fixes
    fixes = create_realistic_fixes()
    for fix in fixes:
        session.add(fix)
    
    session.commit()
    
    # Create relationships
    relationships = create_realistic_relationships()
    for rel in relationships:
        session.add(rel)
    
    session.commit()
    
    return len(calc_alerts) + len(crawler_alerts), len(fixes), len(relationships)

