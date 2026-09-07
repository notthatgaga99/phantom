"""Streamlit UI for Phantom."""

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any, Optional
import os

# Page configuration
st.set_page_config(
    page_title="Phantom - False-Positive Reduction",
    page_icon=None,
    layout="wide"
)

# API configuration
API_BASE_URL = os.getenv("PHANTOM_API_URL", "http://localhost:8001")
API_KEY = os.getenv("API_KEY", "")


def main():
    """Main Streamlit application."""
    st.title("Phantom - False-Positive Reduction")
    st.markdown("**XGBoost + SHAP + LLM-powered alert analysis**")
    
    # Sidebar
    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Select Page",
        ["Train Model", "Analyze Alert", "Model Status", "About"]
    )
    
    if page == "Train Model":
        train_page()
    elif page == "Analyze Alert":
        analyze_page()
    elif page == "Model Status":
        status_page()
    else:
        about_page()


def train_page():
    """Train model page."""
    st.header("Train Model")
    
    # File upload
    uploaded_file = st.file_uploader(
        "Upload alert dataset (CSV file)",
        type="csv",
        help="Upload a CSV file with labeled alert data"
    )
    
    if uploaded_file:
        # Display dataset preview
        df = pd.read_csv(uploaded_file)
        st.subheader("Dataset Preview")
        st.dataframe(df.head(), use_container_width=True)
        
        st.write(f"**Total rows:** {len(df)}")
        st.write(f"**Columns:** {', '.join(df.columns)}")
        
        # Training options
        col1, col2 = st.columns(2)
        
        with col1:
            test_size = st.slider("Test Size", 0.1, 0.5, 0.2, 0.05)
        
        with col2:
            random_state = st.number_input("Random State", 1, 1000, 42, 1)
        
        # Train button
        if st.button("Train Model", type="primary"):
            with st.spinner("Training model..."):
                try:
                    # Prepare file for upload
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "text/csv")}
                    
                    # API request
                    headers = {"X-API-Key": API_KEY} if API_KEY else {}
                    params = {
                        "test_size": test_size,
                        "random_state": random_state
                    }
                    
                    response = requests.post(
                        f"{API_BASE_URL}/train",
                        files=files,
                        headers=headers,
                        params=params,
                        timeout=300
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        display_training_results(result)
                    else:
                        st.error(f"Error: {response.status_code} - {response.text}")
                
                except Exception as e:
                    st.error(f"Error training model: {str(e)}")


def display_training_results(result: Dict[str, Any]):
    """Display training results.
    
    Args:
        result: Training result dictionary
    """
    st.success("Model trained successfully!")
    
    metrics = result.get("metrics", {})
    
    # Display metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Train Accuracy", f"{metrics.get('train_accuracy', 0):.4f}")
    
    with col2:
        st.metric("Train Precision", f"{metrics.get('train_precision', 0):.4f}")
    
    with col3:
        st.metric("Train Recall", f"{metrics.get('train_recall', 0):.4f}")
    
    with col4:
        st.metric("Train F1", f"{metrics.get('train_f1', 0):.4f}")
    
    if "val_accuracy" in metrics:
        st.subheader("Validation Metrics")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Val Accuracy", f"{metrics.get('val_accuracy', 0):.4f}")
        
        with col2:
            st.metric("Val Precision", f"{metrics.get('val_precision', 0):.4f}")
        
        with col3:
            st.metric("Val Recall", f"{metrics.get('val_recall', 0):.4f}")
        
        with col4:
            st.metric("Val F1", f"{metrics.get('val_f1', 0):.4f}")
        
        # Metrics comparison chart
        metrics_df = pd.DataFrame({
            "Metric": ["Accuracy", "Precision", "Recall", "F1"],
            "Train": [
                metrics.get("train_accuracy", 0),
                metrics.get("train_precision", 0),
                metrics.get("train_recall", 0),
                metrics.get("train_f1", 0)
            ],
            "Validation": [
                metrics.get("val_accuracy", 0),
                metrics.get("val_precision", 0),
                metrics.get("val_recall", 0),
                metrics.get("val_f1", 0)
            ]
        })
        
        fig = px.bar(
            metrics_df,
            x="Metric",
            y=["Train", "Validation"],
            barmode="group",
            title="Training vs Validation Metrics"
        )
        st.plotly_chart(fig, use_container_width=True)


def analyze_page():
    """Analyze alert page."""
    st.header("Analyze Alert")
    
    # Input method selection
    input_method = st.radio(
        "Input Method",
        ["Manual Entry", "Upload CSV"]
    )
    
    if input_method == "Manual Entry":
        # Manual entry form
        st.subheader("Enter Alert Data")
        
        # Create form
        with st.form("alert_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                timestamp = st.text_input("Timestamp", "2024-01-01 00:00:00")
                src_ip = st.text_input("Source IP", "192.168.1.1")
                dst_ip = st.text_input("Destination IP", "10.0.0.1")
                src_port = st.number_input("Source Port", 1, 65535, 80)
            
            with col2:
                dst_port = st.number_input("Destination Port", 1, 65535, 443)
                protocol = st.selectbox("Protocol", ["TCP", "UDP", "ICMP"])
                alert_type = st.text_input("Alert Type", "suspicious_activity")
                bytes_transferred = st.number_input("Bytes", 0, 1000000000, 1024)
            
            submitted = st.form_submit_button("Analyze Alert")
            
            if submitted:
                alert_data = {
                    "timestamp": timestamp,
                    "src_ip": src_ip,
                    "dst_ip": dst_ip,
                    "src_port": src_port,
                    "dst_port": dst_port,
                    "protocol": protocol,
                    "alert_type": alert_type,
                    "bytes": bytes_transferred
                }
                
                analyze_alert(alert_data)
    
    else:
        # CSV upload
        uploaded_file = st.file_uploader(
            "Upload alert CSV",
            type="csv",
            help="Upload a CSV file with alert data"
        )
        
        if uploaded_file:
            df = pd.read_csv(uploaded_file)
            st.dataframe(df, use_container_width=True)
            
            if st.button("Analyze All Alerts"):
                with st.spinner("Analyzing alerts..."):
                    results = []
                    for _, row in df.iterrows():
                        alert_data = row.to_dict()
                        result = analyze_alert(alert_data, display=False)
                        if result:
                            results.append(result)
                    
                    if results:
                        results_df = pd.DataFrame(results)
                        st.subheader("Analysis Results")
                        st.dataframe(results_df, use_container_width=True)


def analyze_alert(alert_data: Dict[str, Any], display: bool = True) -> Optional[Dict[str, Any]]:
    """Analyze a single alert.
    
    Args:
        alert_data: Alert data dictionary
        display: Whether to display results
        
    Returns:
        Analysis result dictionary
    """
    try:
        headers = {"X-API-Key": API_KEY} if API_KEY else {}
        payload = {"alert_data": alert_data}
        
        response = requests.post(
            f"{API_BASE_URL}/explain",
            json=payload,
            headers=headers,
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            
            if display:
                display_analysis_results(result)
            
            return result
        else:
            st.error(f"Error: {response.status_code} - {response.text}")
            return None
    
    except Exception as e:
        st.error(f"Error analyzing alert: {str(e)}")
        return None


def display_analysis_results(result: Dict[str, Any]):
    """Display analysis results.
    
    Args:
        result: Analysis result dictionary
    """
    st.success("Analysis completed!")
    
    # Prediction summary
    col1, col2, col3 = st.columns(3)
    
    with col1:
        label = result.get("label", "unknown")
        label_color = "green" if label == "false_positive" else "red"
        st.markdown(f"**Label:** <span style='color:{label_color}'>{label}</span>", unsafe_allow_html=True)
    
    with col2:
        prediction = result.get("prediction", 0)
        st.metric("Prediction", prediction)
    
    with col3:
        probability = result.get("probability", 0)
        st.metric("Probability", f"{probability:.4f}")
    
    # SHAP visualization
    st.subheader("SHAP Feature Contributions")
    
    top_features = result.get("top_features", {})
    if top_features:
        # Create bar chart
        features_df = pd.DataFrame({
            "Feature": list(top_features.keys()),
            "Contribution": list(top_features.values())
        })
        
        fig = px.bar(
            features_df,
            x="Contribution",
            y="Feature",
            orientation="h",
            title="Top Feature Contributions",
            color="Contribution",
            color_continuous_scale="RdYlGn"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # LLM explanation
    st.subheader("LLM Explanation")
    llm_explanation = result.get("llm_explanation", "No explanation available.")
    st.info(llm_explanation)


def status_page():
    """Model status page."""
    st.header("Model Status")
    
    try:
        headers = {"X-API-Key": API_KEY} if API_KEY else {}
        
        response = requests.get(
            f"{API_BASE_URL}/model/status",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get("status") == "loaded":
                st.success("Model is loaded and ready")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.metric("Number of Features", result.get("num_features", 0))
                    st.write(f"**Model Path:** {result.get('model_path', 'N/A')}")
                
                with col2:
                    top_features = result.get("top_features", {})
                    if top_features:
                        st.subheader("Top Features by Importance")
                        features_df = pd.DataFrame({
                            "Feature": list(top_features.keys()),
                            "Importance": list(top_features.values())
                        })
                        st.dataframe(features_df, use_container_width=True)
            else:
                st.warning("Model not trained yet")
                st.info(result.get("message", "Please train the model first."))
        else:
            st.error(f"Error: {response.status_code} - {response.text}")
    
    except Exception as e:
        st.error(f"Error getting model status: {str(e)}")


def about_page():
    """About page."""
    st.header("About Phantom")
    
    st.markdown("""
    **Phantom** is a false-positive reduction tool that uses XGBoost, SHAP, and LLM 
    to analyze security alerts and provide explanations.
    
    ### Features:
    - XGBoost Training: Fast and accurate model training
    - SHAP Explanations: Interpretable feature contributions
    - LLM Interpretation: Plain-language explanations
    - Interactive Visualizations: Plotly charts for analysis
    
    ### Architecture:
    - **Backend**: FastAPI (async)
    - **Frontend**: Streamlit
    - **ML Model**: XGBoost
    - **Explainability**: SHAP
    - **LLM**: Ollama (local, quantized)
    - **Database**: PostgreSQL
    
    ### Workflow:
    1. Upload labeled alert dataset
    2. Train XGBoost model
    3. Analyze alerts with SHAP explanations
    4. Get LLM plain-language interpretations
    """)


if __name__ == "__main__":
    main()

