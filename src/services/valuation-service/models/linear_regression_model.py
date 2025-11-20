"""
Linear Regression Model for Property Valuation
Uses scikit-learn for deterministic price prediction
"""
import logging
import numpy as np
from typing import Dict, Any, Optional
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
import joblib
import os

logger = logging.getLogger(__name__)


class LinearRegressionValuator:
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize Linear Regression model
        In production, load pre-trained model from storage
        """
        self.model: Optional[LinearRegression] = None
        self.rent_model: Optional[LinearRegression] = None
        self.scaler = StandardScaler()
        
        if model_path and os.path.exists(model_path):
            self.load_model(model_path)
        else:
            # Initialize with baseline model
            logger.warning("No pre-trained model found. Using baseline model.")
            self._initialize_baseline_model()
    
    def _initialize_baseline_model(self):
        """Initialize a simple baseline model for demo purposes"""
        self.model = LinearRegression()
        self.rent_model = LinearRegression()
        
        # Dummy training data (in production, train on historical data)
        # Features: [size_sqm, rooms, floor, age, city_index]
        X_train = np.array([
            [80, 3, 2, 10, 1],   # Tel Aviv
            [100, 4, 5, 5, 1],
            [60, 2, 1, 15, 2],   # Haifa
            [120, 5, 3, 8, 1],
            [90, 3, 4, 12, 3],   # Jerusalem
        ])
        
        # Target: prices in ILS (millions)
        y_train = np.array([2.5, 3.2, 1.8, 4.0, 2.8]) * 1_000_000
        
        # Rental prices (monthly, ILS)
        y_rent = np.array([8000, 10000, 6000, 12000, 8500])
        
        self.scaler.fit(X_train)
        X_train_scaled = self.scaler.transform(X_train)
        
        self.model.fit(X_train_scaled, y_train)
        self.rent_model.fit(X_train_scaled, y_rent)
        
        logger.info("Baseline model initialized")
    
    def predict_fair_value(self, features: Dict[str, Any]) -> float:
        """
        Predict fair market value using Linear Regression
        Returns value in ILS
        """
        feature_vector = self._extract_features(features)
        feature_scaled = self.scaler.transform([feature_vector])
        
        prediction = self.model.predict(feature_scaled)[0]
        
        # Clamp to reasonable bounds
        return max(100_000, min(prediction, 50_000_000))
    
    def predict_monthly_rent(self, features: Dict[str, Any]) -> float:
        """
        Predict monthly rental price
        Returns value in ILS
        """
        feature_vector = self._extract_features(features)
        feature_scaled = self.scaler.transform([feature_vector])
        
        prediction = self.rent_model.predict(feature_scaled)[0]
        
        return max(1000, min(prediction, 100_000))
    
    def _extract_features(self, data: Dict[str, Any]) -> np.ndarray:
        """
        Extract numerical features from property data
        Returns: [size_sqm, rooms, floor, age, city_index]
        """
        size_sqm = data.get("size_sqm", 80)  # Default
        rooms = data.get("rooms", 3)
        floor = data.get("floor", 2)
        
        year_built = data.get("year_built", 2010)
        age = max(0, 2024 - year_built)
        
        city = data.get("city", "").lower()
        city_index = self._get_city_index(city)
        
        return np.array([size_sqm, rooms, floor, age, city_index])
    
    def _get_city_index(self, city: str) -> int:
        """Map city to numeric index (for feature encoding)"""
        city_map = {
            "tel aviv": 1,
            "haifa": 2,
            "jerusalem": 3,
            "beer sheva": 4,
            "rishon lezion": 5,
            "petah tikva": 6
        }
        
        for key, value in city_map.items():
            if key in city:
                return value
        
        return 0  # Unknown city
    
    def save_model(self, path: str):
        """Save trained model to disk"""
        joblib.dump({
            "model": self.model,
            "rent_model": self.rent_model,
            "scaler": self.scaler
        }, path)
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str):
        """Load pre-trained model from disk"""
        data = joblib.load(path)
        self.model = data["model"]
        self.rent_model = data["rent_model"]
        self.scaler = data["scaler"]
        logger.info(f"Model loaded from {path}")
