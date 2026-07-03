"""Sentrix v2 — Risk ML Engine."""

import logging
from pathlib import Path

logger = logging.getLogger("sentrix.ml.risk")

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "ml" / "saved_models" / "risk_rf_model.pkl"

# Try to load the ML model
rf_model = None
try:
    import joblib
    import numpy as np
    if MODEL_PATH.exists():
        rf_model = joblib.load(MODEL_PATH)
        logger.info(f"Successfully loaded Random Forest Risk Model from {MODEL_PATH}")
    else:
        logger.warning(f"Risk model not found at {MODEL_PATH}. Will use fallback rules.")
except ImportError:
    logger.warning("scikit-learn or joblib not installed. Using rule-based fallback.")
except Exception as e:
    logger.error(f"Error loading Risk model: {e}")


def predict_risk(altitude: float, battery: float, distance_km: float, hour: int) -> float:
    """Predict risk score using ML model, with a rule-based fallback.
    
    Returns a score between 0 and 100.
    """
    if rf_model is not None:
        try:
            # The model was trained on features: [altitude, battery, distance, hour]
            import numpy as np
            features = np.array([[altitude, battery, distance_km, hour]])
            prediction = rf_model.predict(features)[0]
            
            # Ensure the score is bounded
            return float(min(100.0, max(0.0, prediction)))
        except Exception as e:
            logger.error(f"ML prediction failed: {e}. Using fallback.")
            
    # --- RULE-BASED FALLBACK ---
    risk_score = 0.0
    
    # Altitude rules
    if altitude >= 4000: risk_score += 25
    elif altitude >= 3000: risk_score += 15
    elif altitude >= 2000: risk_score += 5
    
    # Battery rules
    if battery <= 10: risk_score += 20
    elif battery <= 20: risk_score += 10
    elif battery <= 40: risk_score += 5
    
    # Distance rules (closer to danger zone = higher risk)
    if distance_km <= 5: risk_score += 30
    elif distance_km <= 10: risk_score += 15
    elif distance_km <= 20: risk_score += 5
    
    # Time of day rules
    if hour >= 20 or hour <= 5: risk_score += 10
    
    return min(100.0, risk_score)
