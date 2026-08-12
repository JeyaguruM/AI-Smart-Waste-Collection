import numpy as np
from sklearn.ensemble import RandomForestRegressor
from datetime import datetime, date, timedelta

class DemandPredictor:
    def __init__(self):
        # Let's train a lightweight Random Forest model dynamically on mock history
        self.model = RandomForestRegressor(n_estimators=10, random_state=42)
        self._train_initial_model()

    def _train_initial_model(self):
        # Generate 100 historical records
        # Features: [day_of_week (0-6), month (1-12), event_factor (0 or 1), zone_index (0-2)]
        X = []
        y = []
        
        # 0: Residential, 1: Commercial, 2: Industrial
        for i in range(200):
            day = i % 7
            month = (i // 30) % 12 + 1
            event = 1 if (day >= 5 and (i % 3 == 0)) else 0
            zone = i % 3
            
            # Predict demand (number of bookings in a day)
            # Higher on weekends (day 5,6) and commercial zones (zone 1)
            base = 15
            day_bonus = 10 if day >= 5 else 2
            zone_bonus = 8 if zone == 1 else (4 if zone == 0 else 1)
            event_bonus = 12 if event == 1 else 0
            noise = np.random.randint(-3, 4)
            
            demand = max(0, base + day_bonus + zone_bonus + event_bonus + noise)
            
            X.append([day, month, event, zone])
            y.append(demand)
            
        self.model.fit(X, y)

    def predict_tomorrow_demand(self) -> dict:
        tomorrow = date.today() + timedelta(days=1)
        day_of_week = tomorrow.weekday()
        month = tomorrow.month
        
        # Predict across the three zones
        zones = ["Zone A (Residential)", "Zone B (Commercial)", "Zone C (Industrial)"]
        predictions = []
        
        for zone_idx, zone_name in enumerate(zones):
            # predict for normal day (event=0) and peak event day (event=1)
            pred_normal = self.model.predict([[day_of_week, month, 0, zone_idx]])[0]
            pred_peak = self.model.predict([[day_of_week, month, 1, zone_idx]])[0]
            
            predictions.append({
                "zone": zone_name,
                "expected_bookings": int(pred_normal),
                "peak_potential_bookings": int(pred_peak)
            })
            
        total_bookings = sum([p["expected_bookings"] for p in predictions])
        
        # Pick high-demand zone
        high_demand = sorted(predictions, key=lambda x: x["expected_bookings"], reverse=True)
        
        return {
            "date": tomorrow.isoformat(),
            "total_expected_bookings": total_bookings,
            "predictions_by_zone": predictions,
            "high_demand_zones": [h["zone"] for h in high_demand[:2]]
        }

demand_predictor = DemandPredictor()
