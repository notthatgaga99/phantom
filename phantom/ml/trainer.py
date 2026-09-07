"""ML model trainer for Phantom using XGBoost."""

import logging
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report
import xgboost as xgb

from shared.config import get_config

logger = logging.getLogger(__name__)


class ModelTrainer:
    """Efficient XGBoost model trainer for Phantom."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize model trainer.
        
        Args:
            config: Optional configuration dictionary
        """
        if config is None:
            config = get_config()
        
        self.config = config
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_names = []
        self.model_path = Path("models/phantom_model.joblib")
        self.scaler_path = Path("models/phantom_scaler.joblib")
        self.encoders_path = Path("models/phantom_encoders.joblib")
        
        # Create models directory
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
    
    def prepare_data(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray, List[str]]:
        """Prepare data for training.
        
        Args:
            df: Input DataFrame with alert data
            
        Returns:
            Tuple of (X, y, feature_names)
        """
        # Separate features and target
        target_col = "label"
        if target_col not in df.columns:
            raise ValueError(f"Target column '{target_col}' not found in data")
        
        # Separate features and target
        X = df.drop(columns=[target_col])
        y = df[target_col]
        
        # Encode categorical features
        categorical_cols = X.select_dtypes(include=['object']).columns
        for col in categorical_cols:
            if col not in self.label_encoders:
                self.label_encoders[col] = LabelEncoder()
                X[col] = self.label_encoders[col].fit_transform(X[col].astype(str))
            else:
                # Handle unseen categories
                X[col] = X[col].astype(str)
                X[col] = X[col].map(
                    lambda x: self.label_encoders[col].transform([x])[0] 
                    if x in self.label_encoders[col].classes_ 
                    else -1
                )
        
        # Fill missing values
        X = X.fillna(X.median() if X.select_dtypes(include=[np.number]).shape[1] > 0 else 0)
        
        # Store feature names
        self.feature_names = list(X.columns)
        
        # Convert to numpy arrays
        X_array = X.values.astype(np.float32)
        y_array = y.values.astype(np.int32)
        
        return X_array, y_array, self.feature_names
    
    def train(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: Optional[np.ndarray] = None,
        y_val: Optional[np.ndarray] = None,
        **xgb_params
    ) -> Dict[str, Any]:
        """Train XGBoost model.
        
        Args:
            X_train: Training features
            y_train: Training labels
            X_val: Optional validation features
            y_val: Optional validation labels
            **xgb_params: Additional XGBoost parameters
            
        Returns:
            Training metrics dictionary
        """
        try:
            # Scale features
            X_train_scaled = self.scaler.fit_transform(X_train)
            
            # Default XGBoost parameters
            default_params = {
                "objective": "binary:logistic",
                "eval_metric": "logloss",
                "max_depth": 6,
                "learning_rate": 0.1,
                "n_estimators": 100,
                "subsample": 0.8,
                "colsample_bytree": 0.8,
                "random_state": 42,
                "use_label_encoder": False
            }
            
            # Merge with provided parameters
            params = {**default_params, **xgb_params}
            
            # Initialize model
            self.model = xgb.XGBClassifier(**params)
            
            # Train model
            if X_val is not None and y_val is not None:
                X_val_scaled = self.scaler.transform(X_val)
                self.model.fit(
                    X_train_scaled,
                    y_train,
                    eval_set=[(X_val_scaled, y_val)],
                    verbose=False
                )
            else:
                self.model.fit(X_train_scaled, y_train)
            
            # Calculate metrics
            train_pred = self.model.predict(X_train_scaled)
            train_acc = accuracy_score(y_train, train_pred)
            train_precision = precision_score(y_train, train_pred, zero_division=0)
            train_recall = recall_score(y_train, train_pred, zero_division=0)
            train_f1 = f1_score(y_train, train_pred, zero_division=0)
            
            metrics = {
                "train_accuracy": train_acc,
                "train_precision": train_precision,
                "train_recall": train_recall,
                "train_f1": train_f1
            }
            
            if X_val is not None and y_val is not None:
                val_pred = self.model.predict(X_val_scaled)
                metrics["val_accuracy"] = accuracy_score(y_val, val_pred)
                metrics["val_precision"] = precision_score(y_val, val_pred, zero_division=0)
                metrics["val_recall"] = recall_score(y_val, val_pred, zero_division=0)
                metrics["val_f1"] = f1_score(y_val, val_pred, zero_division=0)
            
            logger.info(f"Model trained successfully. Train Accuracy: {train_acc:.4f}")
            
            return metrics
        
        except Exception as e:
            logger.error(f"Error training model: {e}")
            raise
    
    def save_model(self):
        """Save trained model and preprocessors."""
        try:
            if self.model is None:
                raise ValueError("Model not trained yet")
            
            # Save model
            joblib.dump(self.model, self.model_path)
            logger.info(f"Model saved to {self.model_path}")
            
            # Save scaler
            joblib.dump(self.scaler, self.scaler_path)
            logger.info(f"Scaler saved to {self.scaler_path}")
            
            # Save encoders
            joblib.dump(self.label_encoders, self.encoders_path)
            logger.info(f"Encoders saved to {self.encoders_path}")
            
            # Save feature names
            feature_names_path = Path("models/phantom_feature_names.json")
            import json
            with open(feature_names_path, 'w') as f:
                json.dump(self.feature_names, f)
            
        except Exception as e:
            logger.error(f"Error saving model: {e}")
            raise
    
    def load_model(self):
        """Load trained model and preprocessors."""
        try:
            if not self.model_path.exists():
                raise ValueError(f"Model file not found: {self.model_path}")
            
            # Load model
            self.model = joblib.load(self.model_path)
            logger.info(f"Model loaded from {self.model_path}")
            
            # Load scaler
            if self.scaler_path.exists():
                self.scaler = joblib.load(self.scaler_path)
                logger.info(f"Scaler loaded from {self.scaler_path}")
            
            # Load encoders
            if self.encoders_path.exists():
                self.label_encoders = joblib.load(self.encoders_path)
                logger.info(f"Encoders loaded from {self.encoders_path}")
            
            # Load feature names
            feature_names_path = Path("models/phantom_feature_names.json")
            if feature_names_path.exists():
                import json
                with open(feature_names_path, 'r') as f:
                    self.feature_names = json.load(f)
            
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            raise
    
    def predict(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Predict labels and probabilities.
        
        Args:
            X: Feature array
            
        Returns:
            Tuple of (predictions, probabilities)
        """
        if self.model is None:
            self.load_model()
        
        # Scale features
        X_scaled = self.scaler.transform(X)
        
        # Predict
        predictions = self.model.predict(X_scaled)
        probabilities = self.model.predict_proba(X_scaled)
        
        return predictions, probabilities
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance scores.
        
        Returns:
            Dictionary of feature names and importance scores
        """
        if self.model is None:
            self.load_model()
        
        importances = self.model.feature_importances_
        feature_importance = dict(zip(self.feature_names, importances))
        
        # Sort by importance
        feature_importance = dict(
            sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
        )
        
        return feature_importance


def train_model(
    data_path: str,
    test_size: float = 0.2,
    random_state: int = 42,
    **xgb_params
) -> Dict[str, Any]:
    """Train model from data file.
    
    Args:
        data_path: Path to CSV file
        test_size: Test set size ratio
        random_state: Random state for reproducibility
        **xgb_params: Additional XGBoost parameters
        
    Returns:
        Training metrics dictionary
    """
    # Load data
    df = pd.read_csv(data_path)
    
    # Initialize trainer
    trainer = ModelTrainer()
    
    # Prepare data
    X, y, feature_names = trainer.prepare_data(df)
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )
    
    # Train model
    metrics = trainer.train(X_train, y_train, X_test, y_test, **xgb_params)
    
    # Save model
    trainer.save_model()
    
    return metrics


def predict_alert(alert_data: Dict[str, Any]) -> Dict[str, Any]:
    """Predict alert label.
    
    Args:
        alert_data: Alert data dictionary (should NOT include 'label' column)
        
    Returns:
        Prediction dictionary
    """
    trainer = ModelTrainer()
    trainer.load_model()
    
    # Convert to DataFrame
    df = pd.DataFrame([alert_data])
    
    # Remove label column if present (shouldn't be there for prediction)
    if "label" in df.columns:
        df = df.drop(columns=["label"])
    
    # Prepare features (without label column)
    # Encode categorical features
    categorical_cols = df.select_dtypes(include=['object']).columns
    for col in categorical_cols:
        if col in trainer.label_encoders:
            # Handle unseen categories
            df[col] = df[col].astype(str)
            df[col] = df[col].map(
                lambda x: trainer.label_encoders[col].transform([x])[0] 
                if x in trainer.label_encoders[col].classes_ 
                else -1
            )
        else:
            # If encoder doesn't exist, use -1 for unknown
            df[col] = -1
    
    # Fill missing values
    df = df.fillna(df.median() if df.select_dtypes(include=[np.number]).shape[1] > 0 else 0)
    
    # Ensure columns match training feature order
    if trainer.feature_names:
        # Reorder columns to match training order
        missing_cols = set(trainer.feature_names) - set(df.columns)
        for col in missing_cols:
            df[col] = 0  # Fill missing features with 0
        df = df[trainer.feature_names]
    
    # Convert to numpy array
    X = df.values.astype(np.float32)
    
    # Predict
    predictions, probabilities = trainer.predict(X)
    
    return {
        "prediction": int(predictions[0]),
        "probability": float(probabilities[0][1]),  # Probability of positive class
        "label": "true_positive" if predictions[0] == 1 else "false_positive"
    }

