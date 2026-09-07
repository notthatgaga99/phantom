"""Unit tests for ML trainer."""

import pytest
import pandas as pd
import numpy as np
import tempfile
from pathlib import Path

from phantom.ml.trainer import ModelTrainer


def test_prepare_data():
    """Test data preparation."""
    # Create sample data
    data = {
        "timestamp": ["2024-01-01"] * 10,
        "src_ip": ["192.168.1.1"] * 10,
        "dst_ip": ["10.0.0.1"] * 10,
        "src_port": [80] * 10,
        "dst_port": [443] * 10,
        "protocol": ["TCP"] * 10,
        "alert_type": ["suspicious"] * 10,
        "bytes": [1024] * 10,
        "label": [0, 1] * 5
    }
    
    df = pd.DataFrame(data)
    trainer = ModelTrainer()
    
    X, y, feature_names = trainer.prepare_data(df)
    
    assert X.shape[0] == 10
    assert len(y) == 10
    assert len(feature_names) > 0


def test_train_model():
    """Test model training."""
    # Create sample data
    data = {
        "timestamp": ["2024-01-01"] * 100,
        "src_ip": ["192.168.1.1"] * 100,
        "dst_ip": ["10.0.0.1"] * 100,
        "src_port": [80] * 100,
        "dst_port": [443] * 100,
        "protocol": ["TCP"] * 100,
        "alert_type": ["suspicious"] * 100,
        "bytes": [1024] * 100,
        "label": [0, 1] * 50
    }
    
    df = pd.DataFrame(data)
    trainer = ModelTrainer()
    
    X, y, feature_names = trainer.prepare_data(df)
    
    # Split data
    from sklearn.model_selection import train_test_split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Train model
    metrics = trainer.train(X_train, y_train, X_test, y_test)
    
    assert "train_accuracy" in metrics
    assert metrics["train_accuracy"] > 0


def test_predict():
    """Test prediction."""
    # This test requires a trained model
    trainer = ModelTrainer()
    
    try:
        trainer.load_model()
        
        # Create sample alert
        alert_data = {
            "timestamp": "2024-01-01",
            "src_ip": "192.168.1.1",
            "dst_ip": "10.0.0.1",
            "src_port": 80,
            "dst_port": 443,
            "protocol": "TCP",
            "alert_type": "suspicious",
            "bytes": 1024
        }
        
        result = trainer.predict(np.array([[1.0] * 10]))  # Dummy features
        assert result is not None
    
    except ValueError:
        # Model not trained yet, skip test
        pytest.skip("Model not trained yet")








