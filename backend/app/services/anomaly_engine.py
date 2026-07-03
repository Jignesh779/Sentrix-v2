"""Sentrix v2 — Anomaly ML Engine."""

import logging
from pathlib import Path

logger = logging.getLogger("sentrix.ml.anomaly")

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "ml" / "saved_models" / "anomaly_if_model.pkl"

# Try to load the ML model
if_model = None
try:
    import joblib
    import numpy as np
    if MODEL_PATH.exists():
        if_model = joblib.load(MODEL_PATH)
        logger.info(f"Successfully loaded Isolation Forest Anomaly Model from {MODEL_PATH}")
    else:
        logger.warning(f"Anomaly model not found at {MODEL_PATH}. Will use fallback rules.")
except ImportError:
    logger.warning("scikit-learn or joblib not installed. Using rule-based fallback.")
except Exception as e:
    logger.error(f"Error loading Anomaly model: {e}")


def predict_anomaly(speed_kmh: float, altitude_change_m: float, time_delta_sec: float) -> tuple[bool, str]:
    """Predict if the current GPS movement is an anomaly.
    
    Returns (is_anomalous: bool, reason: str)
    """
    if if_model is not None:
        try:
            import numpy as np
            features = np.array([[speed_kmh, altitude_change_m, time_delta_sec]])
            
            # IsolationForest returns -1 for outliers and 1 for inliers
            prediction = if_model.predict(features)[0]
            is_anomaly = (prediction == -1)
            
            if is_anomaly:
                return True, "ML Model detected irregular movement patterns."
            return False, "Normal movement."
            
        except Exception as e:
            logger.error(f"ML prediction failed: {e}. Using fallback.")
            
    # --- RULE-BASED FALLBACK ---
    
    # 1. Impossible Speed Check (> 100 km/h is highly suspicious on foot/hike)
    if speed_kmh > 100:
        return True, f"Impossible speed detected: {speed_kmh:.1f} km/h."
        
    # 2. Freefall / Sudden Drop Check (> 20m drop in under 10 seconds)
    if altitude_change_m < -20 and time_delta_sec < 10:
        return True, f"Sudden altitude drop detected: {altitude_change_m:.1f}m."
        
    # 3. Teleportation / Spoofing Check (Huge distance in 1 sec)
    if speed_kmh > 300 and time_delta_sec <= 2:
        return True, "GPS spoofing or teleportation detected."
        
    return False, "Normal movement."
