import os
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from data_generator import WasteDataGenerator

def train_and_save_model():
    print("Generating training data...")
    # Initialize generator and generate historical dataset
    generator = WasteDataGenerator(num_bins=50, random_state=42)
    df = generator.generate_historical_data(size=12000)
    
    # Split into features and target
    X = df.drop(columns=['hours_until_overflow'])
    y = df['hours_until_overflow']
    
    # Define categorical and numerical features
    categorical_features = ['population_density', 'zone_type']
    numerical_features = ['fill_level', 'fill_rate', 'hour', 'day_of_week', 'temperature']
    
    # Create the preprocessing pipeline
    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(drop='first', sparse_output=False), categorical_features),
            ('num', 'passthrough', numerical_features)
        ]
    )
    
    # Define the Random Forest Regressor pipeline
    model_pipeline = Pipeline(
        steps=[
            ('preprocessor', preprocessor),
            ('regressor', RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1))
        ]
    )
    
    # Split into train and test sets
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    print(f"Training set size: {X_train.shape[0]} samples")
    print(f"Test set size: {X_test.shape[0]} samples")
    
    print("Training Random Forest Regressor model...")
    model_pipeline.fit(X_train, y_train)
    
    # Predict on test set
    y_pred = model_pipeline.predict(X_test)
    
    # Calculate metrics
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)
    
    print("\nModel Evaluation Metrics:")
    print(f"Mean Absolute Error (MAE): {mae:.4f} hours")
    print(f"Root Mean Squared Error (RMSE): {rmse:.4f} hours")
    print(f"R-squared (R2) Score: {r2:.4f}")
    
    # Save the model
    os.makedirs('models', exist_ok=True)
    model_path = os.path.join('models', 'overflow_predictor.joblib')
    joblib.dump(model_pipeline, model_path)
    print(f"\nModel saved successfully to {model_path}!")

if __name__ == '__main__':
    train_and_save_model()
