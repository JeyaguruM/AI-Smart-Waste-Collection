import numpy as np
from sklearn.ensemble import RandomForestClassifier

class DelayRiskPredictor:
    def __init__(self):
        # Features: [distance_km, traffic_factor (1-5), driver_on_time_pct, num_stops]
        # Label: 0 (On Time), 1 (Delayed)
        self.model = RandomForestClassifier(n_estimators=10, random_state=42)
        self._train_initial_model()

    def _train_initial_model(self):
        X = []
        y = []
        for i in range(200):
            dist = np.random.uniform(2.0, 25.0)
            traffic = np.random.randint(1, 6) # 1: Low, 5: Critical
            driver_perf = np.random.uniform(60.0, 100.0)
            stops = np.random.randint(5, 30)
            
            # Simple rule to simulate likelihood of delay
            score = (dist * 1.5) + (traffic * 15) + ((100 - driver_perf) * 0.8) + (stops * 0.5)
            # Threshold to classify delay risk
            is_delayed = 1 if score > 80 else 0
            
            X.append([dist, traffic, driver_perf, stops])
            y.append(is_delayed)
            
        self.model.fit(X, y)

    def predict_delay_risk(self, distance_km: float, traffic_factor: int, driver_on_time_pct: float, num_stops: int) -> dict:
        features = [[distance_km, traffic_factor, driver_on_time_pct, num_stops]]
        
        # Get probability of delay class (class 1)
        prob = self.model.predict_proba(features)[0][1]
        risk_pct = int(prob * 100)
        
        # Formulate reason explanation
        reasons = []
        if traffic_factor >= 4:
            reasons.append("Peak hours / severe traffic congestion")
        if distance_km > 15:
            reasons.append("Long-distance route coverage")
        if driver_on_time_pct < 80:
            reasons.append("Driver historical delay trend")
        if num_stops > 20:
            reasons.append("High number of stops on active shift")
            
        if not reasons:
            reasons.append("Standard travel variance")
            
        reason_str = " + ".join(reasons)
        
        return {
            "delay_risk_percentage": risk_pct,
            "reasons": reason_str,
            "risk_level": "High" if risk_pct > 65 else ("Medium" if risk_pct > 35 else "Low")
        }

delay_risk_predictor = DelayRiskPredictor()
