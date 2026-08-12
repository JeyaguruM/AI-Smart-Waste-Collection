import os
import joblib
import pandas as pd
import numpy as np

class PriorityEngine:
    def __init__(self, model_path='models/overflow_predictor.joblib'):
        self.model_path = model_path
        self.model = None
        self._load_model()
        
    def _load_model(self):
        """Loads the trained machine learning pipeline if available"""
        if os.path.exists(self.model_path):
            try:
                self.model = joblib.load(self.model_path)
                print(f"Loaded ML model from {self.model_path}")
            except Exception as e:
                print(f"Failed to load ML model: {e}. Falling back to rule-based prediction.")
        else:
            print(f"Model file {self.model_path} not found. Falling back to rule-based prediction.")

    def predict_overflow_hours(self, bins_df):
        """Predicts hours until overflow using ML or heuristic fallback"""
        if self.model is not None:
            # Reorder/select columns needed by pipeline
            # Pipeline features: ['fill_level', 'fill_rate', 'hour', 'day_of_week', 'population_density', 'zone_type', 'temperature']
            features_df = bins_df.copy()
            if 'zone_type' not in features_df.columns and 'zone' in bins_df.columns:
                features_df['zone_type'] = bins_df['zone']
            
            # Select features in exact order
            cols = ['fill_level', 'fill_rate', 'hour', 'day_of_week', 'population_density', 'zone_type', 'temperature']
            features_df = features_df[cols]
            
            predictions = self.model.predict(features_df)
            return np.clip(predictions, 0.0, 72.0)
        else:
            # Rule-based fallback: base_hours = (100 - fill_level) / fill_rate
            hours = []
            for _, row in bins_df.iterrows():
                fill_left = 100.0 - row['fill_level']
                rate = row['fill_rate']
                pop_weight = {'Low': 0.8, 'Medium': 1.0, 'High': 1.3}[row['population_density']]
                zone = row.get('zone', row.get('zone_type', 'Residential'))
                zone_weight = {'Residential': 1.0, 'Commercial': 1.2, 'Industrial': 0.8}[zone]
                
                eff_rate = max(0.1, rate * pop_weight * zone_weight)
                h = fill_left / eff_rate
                hours.append(max(0.0, min(72.0, h)))
            return np.array(hours)

    def calculate_priorities(self, bins_df):
        """Computes risk categories and normalized priority scores (0-100)"""
        df = bins_df.copy()
        
        # 1. Predict hours until overflow
        df['predicted_overflow_hours'] = self.predict_overflow_hours(df)
        df['predicted_overflow_hours'] = df['predicted_overflow_hours'].round(2)
        
        # 2. Categorize risk
        conditions = [
            (df['predicted_overflow_hours'] <= 3.0),
            (df['predicted_overflow_hours'] > 3.0) & (df['predicted_overflow_hours'] <= 6.0),
            (df['predicted_overflow_hours'] > 6.0) & (df['predicted_overflow_hours'] <= 12.0),
            (df['predicted_overflow_hours'] > 12.0)
        ]
        choices = ['Critical', 'High', 'Medium', 'Low']
        df['risk_level'] = np.select(conditions, choices, default='Low')
        
        # 3. Compute continuous Priority Score (0 to 100)
        priority_scores = []
        for idx, row in df.iterrows():
            fill_level = row['fill_level']
            hours_left = row['predicted_overflow_hours']
            pop_density = row['population_density']
            temp = row['temperature']
            
            # Fill Level weight (up to 40 pts)
            fill_score = fill_level * 0.4
            
            # Urgency weight (up to 40 pts)
            if hours_left <= 12.0:
                urgency_score = 40.0 * (1.0 - (hours_left / 12.0))
            else:
                urgency_score = 0.0
                
            # Population weight (up to 15 pts)
            pop_score = {'High': 15.0, 'Medium': 10.0, 'Low': 5.0}[pop_density]
            
            # Temperature weight (up to 5 pts)
            temp_score = 5.0 if temp > 32.0 else 0.0
            
            total_score = fill_score + urgency_score + pop_score + temp_score
            priority_scores.append(round(min(100.0, max(0.0, total_score)), 1))
            
        df['priority_score'] = priority_scores
        
        return df

if __name__ == '__main__':
    from data_generator import WasteDataGenerator
    gen = WasteDataGenerator()
    bins = gen.generate_bin_locations()
    active = gen.generate_active_bins(bins)
    engine = PriorityEngine()
    prioritized = engine.calculate_priorities(active)
    print(prioritized[['bin_id', 'fill_level', 'predicted_overflow_hours', 'risk_level', 'priority_score']].head())
