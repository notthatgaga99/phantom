"""SHAP explainer for Phantom predictions with LLM plain-language interpretation."""

import logging
from pathlib import Path
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional
import shap

from shared.llm import get_llm_client
from phantom.ml.trainer import ModelTrainer

logger = logging.getLogger(__name__)


class SHAPExplainer:
    """SHAP explainer for Phantom predictions with LLM interpretation."""
    
    def __init__(self):
        """Initialize SHAP explainer."""
        self.trainer = ModelTrainer()
        self.trainer.load_model()
        self.explainer = None
        self.llm_client = get_llm_client()
    
    def initialize_explainer(self, X_train: np.ndarray):
        """Initialize SHAP explainer with training data.
        
        Args:
            X_train: Training features for background data
        """
        try:
            # Scale features
            X_train_scaled = self.trainer.scaler.transform(X_train)
            
            # Create TreeExplainer for XGBoost
            self.explainer = shap.TreeExplainer(self.trainer.model)
            
            logger.info("SHAP explainer initialized")
        
        except Exception as e:
            logger.error(f"Error initializing SHAP explainer: {e}")
            raise
    
    def explain_prediction(
        self,
        X: np.ndarray,
        feature_names: Optional[List[str]] = None,
        top_k: int = 10
    ) -> Dict[str, Any]:
        """Explain a prediction using SHAP.
        
        Args:
            X: Feature array for prediction
            feature_names: Optional feature names
            top_k: Number of top features to include in explanation
            
        Returns:
            Explanation dictionary with SHAP values and LLM interpretation
        """
        try:
            if self.explainer is None:
                raise ValueError("SHAP explainer not initialized. Call initialize_explainer() first.")
            
            # Scale features
            X_scaled = self.trainer.scaler.transform(X)
            
            # Get SHAP values
            shap_values = self.explainer.shap_values(X_scaled)
            
            # Get prediction
            predictions, probabilities = self.trainer.predict(X)
            prediction = int(predictions[0])
            probability = float(probabilities[0][1])
            
            # Get feature names
            if feature_names is None:
                feature_names = self.trainer.feature_names
            
            # Calculate feature contributions
            if len(shap_values.shape) > 1:
                # Multi-class or binary classification
                shap_values = shap_values[1] if shap_values.shape[0] == 2 else shap_values[0]
            
            # Get top contributing features
            feature_contributions = {}
            for i, feature_name in enumerate(feature_names):
                if i < len(shap_values[0]):
                    feature_contributions[feature_name] = float(shap_values[0][i])
            
            # Sort by absolute value
            sorted_contributions = dict(
                sorted(
                    feature_contributions.items(),
                    key=lambda x: abs(x[1]),
                    reverse=True
                )
            )
            
            # Get top K features
            top_features = dict(list(sorted_contributions.items())[:top_k])
            
            # Generate LLM explanation
            llm_explanation = self._generate_llm_explanation(
                top_features,
                prediction,
                probability
            )
            
            return {
                "prediction": prediction,
                "label": "true_positive" if prediction == 1 else "false_positive",
                "probability": probability,
                "shap_values": shap_values[0].tolist(),
                "feature_contributions": feature_contributions,
                "top_features": top_features,
                "llm_explanation": llm_explanation
            }
        
        except Exception as e:
            logger.error(f"Error explaining prediction: {e}")
            raise
    
    def _generate_llm_explanation(
        self,
        feature_contributions: Dict[str, float],
        prediction: int,
        probability: float
    ) -> str:
        """Generate plain-language explanation using LLM.
        
        Args:
            feature_contributions: Dictionary of feature contributions
            prediction: Predicted label
            probability: Prediction probability
            
        Returns:
            Plain-language explanation
        """
        try:
            # Build prompt
            label_text = "true positive" if prediction == 1 else "false positive"
            
            prompt = f"""Given feature contributions: {feature_contributions}
            and model predicted {label_text} (probability: {probability:.2f}),
            explain why the model predicted this and what a human analyst should check.
            Keep it concise and actionable (2-3 sentences)."""
            
            system_prompt = """You are a security analyst who explains model outputs 
            to non-ML engineers in 2-3 sentences. Keep explanations clear, concise, and actionable."""
            
            # Generate explanation
            explanation = self.llm_client.generate_text(
                prompt=prompt,
                system_prompt=system_prompt
            )
            
            return explanation
        
        except Exception as e:
            logger.error(f"Error generating LLM explanation: {e}")
            return "Unable to generate explanation at this time."


def explain_prediction(
    alert_data: Dict[str, Any],
    X_train: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """Explain a prediction using SHAP.
    
    Args:
        alert_data: Alert data dictionary
        X_train: Optional training data for explainer initialization
        
    Returns:
        Explanation dictionary
    """
    explainer = SHAPExplainer()
    
    # Initialize explainer if training data provided
    if X_train is not None:
        explainer.initialize_explainer(X_train)
    else:
        # Try to load from file or use default
        try:
            import joblib
            X_train_path = Path("models/phantom_X_train.joblib")
            if X_train_path.exists():
                X_train = joblib.load(X_train_path)
                explainer.initialize_explainer(X_train)
        except Exception as e:
            logger.warning(f"Could not load training data for explainer: {e}")
    
    # Convert alert data to DataFrame
    df = pd.DataFrame([alert_data])
    
    # Remove label column if present (shouldn't be there for prediction)
    if "label" in df.columns:
        df = df.drop(columns=["label"])
    
    # Prepare features (without label column)
    trainer = ModelTrainer()
    trainer.load_model()
    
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
        feature_names = trainer.feature_names
    else:
        feature_names = list(df.columns)
    
    # Convert to numpy array
    X = df.values.astype(np.float32)
    
    # Explain prediction
    explanation = explainer.explain_prediction(X, feature_names)
    
    return explanation

