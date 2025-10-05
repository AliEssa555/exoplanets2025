import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, classification_report
import joblib
import pymongo
from pymongo import MongoClient
import warnings
warnings.filterwarnings('ignore')

class KeplerMLModel:
    def __init__(self):
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.models = {
            'rf': RandomForestClassifier(n_estimators=50, max_depth=10, random_state=42),
            'lr': LogisticRegression(max_iter=1000, random_state=42),
            'svm': SVC(probability=True, kernel='linear', random_state=42)
        }
        self.ensemble_model = None
        
    def prepare_data(self, df):
        """Prepare data for training"""
        # Select features (excluding identifiers and text columns)
        feature_columns = [
            'koi_period', 'koi_impact', 'koi_duration', 'koi_depth',
            'koi_prad', 'koi_teq', 'koi_insol', 'koi_model_snr',
            'koi_steff', 'koi_slogg', 'koi_srad', 'koi_kepmag'
        ]
        
        # Handle missing values
        df = df.dropna(subset=feature_columns + ['koi_disposition'])
        
        X = df[feature_columns].fillna(0)
        y = df['koi_disposition']
        
        return X, y
    
    def train(self, df):
        """Train the ensemble model"""
        X, y = self.prepare_data(df)
        
        # Encode labels
        y_encoded = self.label_encoder.fit_transform(y)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
        )
        
        # Create ensemble
        self.ensemble_model = VotingClassifier(
            estimators=[('rf', self.models['rf']), 
                       ('lr', self.models['lr']), 
                       ('svm', self.models['svm'])],
            voting='soft'
        )
        
        # Train ensemble
        self.ensemble_model.fit(X_train, y_train)
        
        # Evaluate
        y_pred = self.ensemble_model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        
        print(f"Ensemble Model Accuracy: {accuracy:.4f}")
        print("\nClassification Report:")
        print(classification_report(y_test, y_pred, 
                                 target_names=self.label_encoder.classes_))
        
        return accuracy
    
    def predict(self, features):
        """Predict disposition for new data"""
        if self.ensemble_model is None:
            raise ValueError("Model not trained yet!")
        
        features_scaled = self.scaler.transform([features])
        prediction_encoded = self.ensemble_model.predict(features_scaled)[0]
        probabilities = self.ensemble_model.predict_proba(features_scaled)[0]
        
        prediction = self.label_encoder.inverse_transform([prediction_encoded])[0]
        confidence = np.max(probabilities)
        
        return prediction, confidence
    
    def save_model(self, filepath='ml_model/kepler_model.joblib'):
        """Save the trained model"""
        model_data = {
            'ensemble_model': self.ensemble_model,
            'scaler': self.scaler,
            'label_encoder': self.label_encoder
        }
        joblib.dump(model_data, filepath)
        print(f"Model saved to {filepath}")
    
    def load_model(self, filepath='ml_model/kepler_model.joblib'):
        """Load a trained model"""
        model_data = joblib.load(filepath)
        self.ensemble_model = model_data['ensemble_model']
        self.scaler = model_data['scaler']
        self.label_encoder = model_data['label_encoder']
        print(f"Model loaded from {filepath}")

def load_data_from_mongodb():
    """Load data from MongoDB Atlas for training"""
    # Replace with your actual credentials
    atlas_uri = "mongodb+srv://your_username:your_password@cluster0.pqrrv9n.mongodb.net/kepler_db?retryWrites=true&w=majority"
    
    client = MongoClient(atlas_uri)
    db = client['kepler_db']
    collection = db['keplerdatas']
    
    # Convert MongoDB data to DataFrame
    data = list(collection.find({}))
    df = pd.DataFrame(data)
    
    client.close()
    return df

def main():
    # Initialize model
    model = KeplerMLModel()
    
    # Load data
    print("Loading data from MongoDB...")
    df = load_data_from_mongodb()
    
    if len(df) == 0:
        print("No data found in MongoDB. Please import CSV data first.")
        return
    
    print(f"Loaded {len(df)} records")
    
    # Train model
    print("Training ensemble model...")
    accuracy = model.train(df)
    
    # Save model
    model.save_model()
    
    # Example prediction
    if len(df) > 0:
        sample = df.iloc[0]
        features = [
            sample['koi_period'], sample['koi_impact'], sample['koi_duration'],
            sample['koi_depth'], sample['koi_prad'], sample['koi_teq'],
            sample['koi_insol'], sample['koi_model_snr'], sample['koi_steff'],
            sample['koi_slogg'], sample['koi_srad'], sample['koi_kepmag']
        ]
        
        prediction, confidence = model.predict(features)
        print(f"\nSample Prediction: {prediction} (Confidence: {confidence:.4f})")

if __name__ == "__main__":
    main()