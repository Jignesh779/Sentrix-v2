"""Sentrix v2 — ML Model Training Script."""

import os
import json
import logging
from pathlib import Path
import numpy as np
import joblib
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error

# Set up logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("sentrix.ml.train")

# Paths
BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / "saved_models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

RISK_MODEL_PATH = MODELS_DIR / "risk_rf_model.pkl"
ANOMALY_MODEL_PATH = MODELS_DIR / "anomaly_if_model.pkl"

def generate_risk_data(num_samples=2000):
    """Generate synthetic data for training the Risk Score Random Forest."""
    np.random.seed(42)
    
    # Features: altitude (0-5500m), battery (0-100), distance_to_danger (0-50km), hour (0-23)
    altitude = np.random.uniform(0, 5500, num_samples)
    battery = np.random.uniform(1, 100, num_samples)
    distance = np.random.uniform(0, 50, num_samples)
    hour = np.random.randint(0, 24, num_samples)
    
    # Base risk score calculation (our ground truth formula to train against)
    # Higher altitude = higher risk
    alt_risk = np.where(altitude > 4000, 25, np.where(altitude > 3000, 15, np.where(altitude > 2000, 5, 0)))
    
    # Lower battery = higher risk
    bat_risk = np.where(battery < 10, 20, np.where(battery < 20, 10, np.where(battery < 40, 5, 0)))
    
    # Closer distance = higher risk (max 30 points if within 5km)
    dist_risk = np.where(distance < 5, 30, np.where(distance < 10, 15, np.where(distance < 20, 5, 0)))
    
    # Night time = higher risk (8 PM to 5 AM)
    time_risk = np.where((hour >= 20) | (hour <= 5), 10, 0)
    
    # Add some random noise
    noise = np.random.normal(0, 3, num_samples)
    
    total_risk = alt_risk + bat_risk + dist_risk + time_risk + noise
    total_risk = np.clip(total_risk, 0, 100) # Clamp between 0-100
    
    X = np.column_stack((altitude, battery, distance, hour))
    y = total_risk
    
    return X, y

def train_risk_model():
    """Train and save the Random Forest model for Risk Scoring."""
    logger.info("Generating synthetic risk data...")
    X, y = generate_risk_data()
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    logger.info("Training Random Forest Regressor...")
    model = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42)
    model.fit(X_train, y_train)
    
    preds = model.predict(X_test)
    rmse = np.sqrt(mean_squared_error(y_test, preds))
    logger.info(f"Risk Model RMSE: {rmse:.2f}")
    
    joblib.dump(model, RISK_MODEL_PATH)
    logger.info(f"Risk model saved to {RISK_MODEL_PATH}")

def generate_anomaly_data(num_samples=2000):
    """Generate synthetic data for training the Isolation Forest Anomaly model."""
    np.random.seed(42)
    
    # Features: speed_kmh, altitude_change_m, time_delta_sec
    # Normal behavior (95% of data):
    # Speed: 0 to 15 km/h (walking/running)
    # Alt change: -10 to 10 meters per ping
    # Time delta: 30 to 120 seconds
    num_normal = int(num_samples * 0.95)
    
    speed_normal = np.random.uniform(0, 15, num_normal)
    alt_change_normal = np.random.normal(0, 3, num_normal)
    time_delta_normal = np.random.uniform(30, 120, num_normal)
    
    X_normal = np.column_stack((speed_normal, alt_change_normal, time_delta_normal))
    
    # Abnormal behavior (5% of data):
    # e.g., Speed > 80km/h off-road, falling (huge alt change in short time), spoofed GPS jumps
    num_abnormal = num_samples - num_normal
    
    speed_abnormal = np.random.uniform(50, 200, num_abnormal)
    alt_change_abnormal = np.random.uniform(-100, -20, num_abnormal) # falling
    time_delta_abnormal = np.random.uniform(1, 10, num_abnormal)
    
    X_abnormal = np.column_stack((speed_abnormal, alt_change_abnormal, time_delta_abnormal))
    
    X = np.vstack((X_normal, X_abnormal))
    np.random.shuffle(X)
    return X

def train_anomaly_model():
    """Train and save the Isolation Forest model for Anomaly Detection."""
    logger.info("Generating synthetic anomaly data...")
    X = generate_anomaly_data()
    
    logger.info("Training Isolation Forest...")
    # contamination is the estimated proportion of outliers in the dataset
    model = IsolationForest(n_estimators=100, contamination=0.05, random_state=42)
    model.fit(X)
    
    joblib.dump(model, ANOMALY_MODEL_PATH)
    logger.info(f"Anomaly model saved to {ANOMALY_MODEL_PATH}")

if __name__ == "__main__":
    logger.info("Starting Sentrix v2 ML Pipeline Training...")
    train_risk_model()
    train_anomaly_model()
    logger.info("Training complete. Models are ready for production.")
