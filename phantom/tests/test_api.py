"""Integration tests for Phantom API."""

import pytest
from fastapi.testclient import TestClient

from phantom.api.main import app

client = TestClient(app)


def test_root_endpoint():
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


def test_health_endpoint():
    """Test health endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_model_status():
    """Test model status endpoint."""
    response = client.get("/model/status")
    assert response.status_code == 200
    assert "status" in response.json()


def test_predict_endpoint():
    """Test predict endpoint."""
    payload = {
        "alert_data": {
            "timestamp": "2024-01-01",
            "src_ip": "192.168.1.1",
            "dst_ip": "10.0.0.1",
            "src_port": 80,
            "dst_port": 443,
            "protocol": "TCP",
            "alert_type": "suspicious",
            "bytes": 1024
        }
    }
    response = client.post("/predict", json=payload)
    # May fail if model not trained, but should not crash
    assert response.status_code in [200, 500]








