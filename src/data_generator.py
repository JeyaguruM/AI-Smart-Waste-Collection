import numpy as np
import pandas as pd
import os

class WasteDataGenerator:
    def __init__(self, num_bins=50, random_state=42):
        self.num_bins = num_bins
        self.random_state = random_state
        np.random.seed(self.random_state)
        # Chennai central coordinates
        self.center_lat = 13.0827
        self.center_lng = 80.2707
        
        # Define constants
        self.zones = ['Residential', 'Commercial', 'Industrial']
        self.waste_types = ['Mixed', 'Organic', 'Recyclable', 'Hazardous']
        self.population_densities = ['Low', 'Medium', 'High']

    def generate_bin_locations(self):
        """Generates static parameters for bins including IDs and Lat/Lng"""
        bin_data = []
        for i in range(self.num_bins):
            bin_id = f"B{100 + i + 1}"
            # Select zone based on distribution
            zone = np.random.choice(self.zones, p=[0.5, 0.35, 0.15])
            # Select population density based on zone
            if zone == 'Commercial':
                pop_density = np.random.choice(self.population_densities, p=[0.1, 0.4, 0.5])
            elif zone == 'Residential':
                pop_density = np.random.choice(self.population_densities, p=[0.2, 0.6, 0.2])
            else:
                pop_density = np.random.choice(self.population_densities, p=[0.6, 0.3, 0.1])
                
            # Disperse coords slightly within ~7km
            lat = self.center_lat + np.random.uniform(-0.06, 0.06)
            lng = self.center_lng + np.random.uniform(-0.06, 0.06)
            
            capacity = int(np.random.choice([800, 1000, 1200]))
            waste_type = np.random.choice(self.waste_types, p=[0.4, 0.3, 0.2, 0.1])
            
            bin_data.append({
                'bin_id': bin_id,
                'zone': zone,
                'latitude': lat,
                'longitude': lng,
                'capacity': capacity,
                'waste_type': waste_type,
                'population_density': pop_density
            })
            
        return pd.DataFrame(bin_data)

    def generate_historical_data(self, size=5000):
        """Generates a historical dataset for training the ML model"""
        data = []
        for _ in range(size):
            # Features
            fill_level = np.random.uniform(10, 95)
            # Fill rate between 1% and 12% per hour
            fill_rate = np.random.uniform(1.0, 12.0)
            hour = np.random.randint(0, 24)
            day_of_week = np.random.randint(0, 7)
            zone = np.random.choice(self.zones, p=[0.5, 0.35, 0.15])
            pop_density = np.random.choice(self.population_densities, p=[0.3, 0.4, 0.3])
            temperature = np.random.uniform(22, 38)
            
            # Map categorical to numeric weights for target calculation
            pop_weight = {'Low': 0.8, 'Medium': 1.0, 'High': 1.3}[pop_density]
            zone_weight = {'Residential': 1.0, 'Commercial': 1.2, 'Industrial': 0.8}[zone]
            
            # Hourly multipliers: higher filling in morning (7-10) and evening (17-20)
            if 7 <= hour <= 10 or 17 <= hour <= 20:
                time_weight = 1.3
            else:
                time_weight = 0.8
                
            # Weekend multiplier (residential increases, commercial decreases)
            is_weekend = 1 if day_of_week >= 5 else 0
            if is_weekend:
                weekend_weight = 1.2 if zone == 'Residential' else 0.7
            else:
                weekend_weight = 0.9 if zone == 'Residential' else 1.2
                
            # Calculate simulated base hours until overflow
            effective_fill_rate = fill_rate * pop_weight * zone_weight * time_weight * weekend_weight
            # Ensure it is at least 0.1 to avoid division by zero
            effective_fill_rate = max(0.1, effective_fill_rate)
            
            hours_until_overflow = (100.0 - fill_level) / effective_fill_rate
            # Add some realistic noise
            hours_until_overflow += np.random.normal(0, hours_until_overflow * 0.1)
            # Ensure output is non-negative and capped realistically
            hours_until_overflow = max(0.0, min(72.0, hours_until_overflow))
            
            data.append({
                'fill_level': fill_level,
                'fill_rate': fill_rate,
                'hour': hour,
                'day_of_week': day_of_week,
                'population_density': pop_density,
                'zone_type': zone,
                'temperature': temperature,
                'hours_until_overflow': hours_until_overflow
            })
            
        return pd.DataFrame(data)

    def generate_active_bins(self, bin_locations_df, hour=8, day_of_week=0):
        """Generates active sensor data for the dashboard bins"""
        active_bins = bin_locations_df.copy()
        
        fill_levels = []
        fill_rates = []
        temperatures = []
        last_collection_hours = []
        
        for idx, row in active_bins.iterrows():
            # Current fill level between 10% and 98%
            fill_level = np.random.uniform(15, 98)
            # Base fill rate depending on population density
            base_rate = {'Low': 2.0, 'Medium': 4.5, 'High': 7.0}[row['population_density']]
            fill_rate = np.random.uniform(base_rate * 0.7, base_rate * 1.3)
            # Temperature depends on current Chennai time, say average 28-36 C
            temperature = np.random.uniform(28.0, 36.0)
            
            # Last collection: higher fill levels generally mean longer since last collection
            if fill_level > 80:
                last_col = np.random.uniform(16, 36)
            elif fill_level > 50:
                last_col = np.random.uniform(8, 20)
            else:
                last_col = np.random.uniform(2, 10)
                
            fill_levels.append(round(fill_level, 1))
            fill_rates.append(round(fill_rate, 2))
            temperatures.append(round(temperature, 1))
            last_collection_hours.append(round(last_col, 1))
            
        active_bins['fill_level'] = fill_levels
        active_bins['fill_rate'] = fill_rates
        active_bins['temperature'] = temperatures
        active_bins['last_collection'] = last_collection_hours
        active_bins['hour'] = hour
        active_bins['day_of_week'] = day_of_week
        
        return active_bins

if __name__ == '__main__':
    # Test generation
    gen = WasteDataGenerator()
    bins = gen.generate_bin_locations()
    hist = gen.generate_historical_data(100)
    active = gen.generate_active_bins(bins)
    print(f"Generated {len(bins)} bins.")
    print(f"Generated {len(hist)} historical records.")
    print(f"Generated {len(active)} active bins.")
