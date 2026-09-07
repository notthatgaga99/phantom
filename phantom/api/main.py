"""FastAPI main application for Phantom."""

import logging
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from shared.config import get_config
from shared.utils.logger import setup_logger
from shared.utils.security import verify_api_key
from phantom.ml.trainer import ModelTrainer, train_model, predict_alert
from phantom.ml.explainer import SHAPExplainer, explain_prediction

# Setup logger
logger = setup_logger(__name__)

# Load config
config = get_config()

# Initialize FastAPI app
app = FastAPI(
    title="Phantom API",
    description="False-positive reduction tool with XGBoost and SHAP",
    version="1.0.0"
)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    try:
        from phantom.db.database import init_database
        init_database()
        logger.info("Database initialized on startup")
    except Exception as e:
        logger.warning(f"Database initialization failed (may not be available): {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Close database connection on shutdown."""
    try:
        from phantom.db.database import close_database
        close_database()
        logger.info("Database connection closed")
    except Exception as e:
        logger.warning(f"Error closing database: {e}")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.get("api.cors_origins", ["*"]),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class TrainRequest(BaseModel):
    """Train request model."""
    test_size: float = 0.2
    random_state: int = 42


class TrainResponse(BaseModel):
    """Train response model."""
    status: str
    metrics: Dict[str, float]
    message: str


class PredictRequest(BaseModel):
    """Predict request model."""
    alert_data: Dict[str, Any]


class PredictResponse(BaseModel):
    """Predict response model."""
    prediction: int
    label: str
    probability: float


class ExplainRequest(BaseModel):
    """Explain request model."""
    alert_data: Dict[str, Any]


class ExplainResponse(BaseModel):
    """Explain response model."""
    prediction: int
    label: str
    probability: float
    shap_values: List[float]
    feature_contributions: Dict[str, float]
    top_features: Dict[str, float]
    llm_explanation: str


class ChatRequest(BaseModel):
    """Chat request model."""
    query: str
    context: Optional[List[str]] = None


class ChatResponse(BaseModel):
    """Chat response model."""
    response: str
    sources: Optional[List[str]] = None
    alert_ids: Optional[List[int]] = None


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Phantom API - False-Positive Reduction", "version": "1.0.0"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.post("/train", response_model=TrainResponse)
async def train_model_endpoint(
    file: UploadFile = File(...),
    test_size: float = 0.2,
    random_state: int = 42,
    api_key: Optional[str] = Depends(verify_api_key)
):
    """Train model from uploaded CSV.
    
    Args:
        file: Uploaded CSV file with alert data
        test_size: Test set size ratio
        random_state: Random state for reproducibility
        api_key: API key for authentication
        
    Returns:
        Training metrics
    """
    try:
        # Validate file type
        if not file.filename.endswith('.csv'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only CSV files are supported"
            )
        
        # Save uploaded file temporarily
        temp_path = Path(f"temp_{file.filename}")
        with open(temp_path, 'wb') as f:
            f.write(await file.read())
        
        try:
            # Train model
            metrics = train_model(
                str(temp_path),
                test_size=test_size,
                random_state=random_state
            )
            
            return TrainResponse(
                status="success",
                metrics=metrics,
                message="Model trained successfully"
            )
        
        finally:
            # Cleanup
            if temp_path.exists():
                temp_path.unlink()
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error training model: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error training model: {str(e)}"
        )


@app.post("/predict", response_model=PredictResponse)
async def predict_alert_endpoint(
    request: PredictRequest,
    api_key: Optional[str] = Depends(verify_api_key)
):
    """Predict alert label.
    
    Args:
        request: Predict request with alert data
        api_key: API key for authentication
        
    Returns:
        Prediction result
    """
    try:
        result = predict_alert(request.alert_data)
        
        return PredictResponse(
            prediction=result["prediction"],
            label=result["label"],
            probability=result["probability"]
        )
    
    except Exception as e:
        logger.error(f"Error predicting alert: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error predicting alert: {str(e)}"
        )


@app.post("/explain", response_model=ExplainResponse)
async def explain_prediction_endpoint(
    request: ExplainRequest,
    api_key: Optional[str] = Depends(verify_api_key)
):
    """Explain prediction using SHAP.
    
    Args:
        request: Explain request with alert data
        api_key: API key for authentication
        
    Returns:
        Explanation result
    """
    try:
        result = explain_prediction(request.alert_data)
        
        return ExplainResponse(
            prediction=result["prediction"],
            label=result["label"],
            probability=result["probability"],
            shap_values=result["shap_values"],
            feature_contributions=result["feature_contributions"],
            top_features=result["top_features"],
            llm_explanation=result["llm_explanation"]
        )
    
    except Exception as e:
        logger.error(f"Error explaining prediction: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error explaining prediction: {str(e)}"
        )


@app.get("/model/status")
async def model_status():
    """Get model status."""
    try:
        trainer = ModelTrainer()
        model_path = Path("models/phantom_model.joblib")
        
        if model_path.exists():
            try:
                trainer.load_model()
                feature_importance = trainer.get_feature_importance()
                
                return {
                    "status": "loaded",
                    "model_path": str(model_path),
                    "num_features": len(trainer.feature_names) if trainer.feature_names else 0,
                    "top_features": dict(list(feature_importance.items())[:10]) if feature_importance else {}
                }
            except Exception as load_error:
                logger.error(f"Error loading model: {load_error}")
                return {
                    "status": "error",
                    "message": f"Model file exists but failed to load: {str(load_error)}"
                }
        else:
            return {
                "status": "not_loaded",
                "message": "Model not trained yet"
            }
    
    except Exception as e:
        logger.error(f"Error getting model status: {e}")
        return {
            "status": "error",
            "message": str(e)
        }


@app.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    api_key: Optional[str] = Depends(verify_api_key)
):
    """Chat endpoint for RAG-powered queries about alerts and codebase.
    
    Supports queries like:
    - "I need a complete analysis of my code for potential issues"
    - "Alert with id:1207 is generated, help me understand the cause"
    - "For alert id:369 raised the fix I want clashes with id:823 how do we solve both of them?"
    
    Args:
        request: Chat request with query
        api_key: API key for authentication
        
    Returns:
        Chat response with sources
    """
    try:
        from phantom.rag.rag_system import PhantomRAGSystem
        from phantom.db.database import get_db_session
        
        # Get database session
        with get_db_session() as db_session:
            # Initialize RAG system with database session
            rag_system = PhantomRAGSystem(db_session=db_session)
            
            # Get response from RAG system
            result = rag_system.query(request.query, request.context)
            
            return ChatResponse(
                response=result.get("response", ""),
                sources=result.get("sources", []),
                alert_ids=result.get("alert_ids", [])
            )
    
    except Exception as e:
        logger.error(f"Error in chat: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing chat query: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    
    host = config.get("api.host", "0.0.0.0")
    port = config.get("api.port", 8001)
    
    uvicorn.run(app, host=host, port=port)

