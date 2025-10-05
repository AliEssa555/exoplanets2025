import sys
import json
import joblib
import pymongo
from pymongo import MongoClient
import numpy as np

def load_model():
    """Load the trained model"""
    try:
        model_data = joblib.load('ml_model/kepler_model.joblib')
        return model_data
    except FileNotFoundError:
        print("Model not found. Please train the model first.")
        sys.exit(1)

def predict_for_id(record_id):
    """Make prediction for a specific record"""
    # Connect to MongoDB
    client = MongoClient('mongodb://localhost:27017/')
    db = client['kepler_db']
    collection = db['keplerdatas']
    
    # Find the record
    record = collection.find_one({'_id': record_id})
    if not record:
        return {'error': 'Record not found'}
    
    # Load model
    model_data = load_model()
    
    # Prepare features
    feature_columns = [
        'koi_period', 'koi_impact', 'koi_duration', 'koi_depth',
        'koi_prad', 'koi_teq', 'koi_insol', 'koi_model_snr',
        'koi_steff', 'koi_slogg', 'koi_srad', 'koi_kepmag'
    ]
    
    features = []
    for col in feature_columns:
        features.append(record.get(col, 0))
    
    # Make prediction
    features_scaled = model_data['scaler'].transform([features])
    prediction_encoded = model_data['ensemble_model'].predict(features_scaled)[0]
    probabilities = model_data['ensemble_model'].predict_proba(features_scaled)[0]
    
    prediction = model_data['label_encoder'].inverse_transform([prediction_encoded])[0]
    confidence = np.max(probabilities)
    
    return {
        'prediction': prediction,
        'confidence': float(confidence)
    }

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(json.dumps({'error': 'Invalid arguments'}))
        sys.exit(1)
    
    try:
        from bson.objectid import ObjectId
        record_id = ObjectId(sys.argv[1])
        result = predict_for_id(record_id)
        print(json.dumps(result))
    except Exception as e:
        print(json.dumps({'error': str(e)}))