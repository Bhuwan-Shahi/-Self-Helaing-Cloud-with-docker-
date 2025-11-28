#!/usr/bin/env python3
"""
Data Preprocessing and Feature Engineering
Prepares collected metrics for ML model training
"""

import pandas as pd
import numpy as np
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DataPreprocessor:
    """Preprocess and engineer features from container metrics"""
    
    def __init__(self, csv_path='data/metrics_log.csv'):
        self.csv_path = csv_path
        self.df = None
        
    def load_data(self):
        """Load CSV data"""
        logger.info(f"Loading data from {self.csv_path}")
        self.df = pd.read_csv(self.csv_path)
        logger.info(f"Loaded {len(self.df)} records")
        
        # Convert timestamp to datetime
        self.df['timestamp'] = pd.to_datetime(self.df['timestamp'])
        
        return self
    
    def clean_data(self):
        """Clean and handle missing values"""
        logger.info("Cleaning data...")
        
        # Remove duplicates
        initial_count = len(self.df)
        self.df = self.df.drop_duplicates()
        logger.info(f"Removed {initial_count - len(self.df)} duplicates")
        
        # Fill missing values
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns
        self.df[numeric_cols] = self.df[numeric_cols].fillna(0)
        
        # Sort by timestamp
        self.df = self.df.sort_values('timestamp')
        
        return self
    
    def create_labels(self):
        """Create target labels based on container health metrics"""
        logger.info("Creating labels...")
        
        def label_row(row):
            # FAILED: Container crashed or frequently restarting
            if row['status'] == 'exited':
                return 'failed'
            
            # CRITICAL: About to fail (high restarts with low uptime)
            if row['restarts'] > 5 and row['uptime_seconds'] < 120:
                return 'critical'
            
            # DEGRADED: High resource usage but still running
            if (row['cpu_percent'] > 70 or 
                row['memory_percent'] > 80 or 
                row['block_write_mb'] > 10000):
                return 'degraded'
            
            # RECOVERING: Recently restarted but stable now
            if row['restarts'] > 0 and row['uptime_seconds'] < 300:
                return 'recovering'
            
            # HEALTHY: Normal operation
            return 'healthy'
        
        self.df['label'] = self.df.apply(label_row, axis=1)
        
        # Print label distribution
        label_counts = self.df['label'].value_counts()
        logger.info(f"Label distribution:\n{label_counts}")
        
        return self
    
    def engineer_features(self):
        """Create time-series and derived features"""
        logger.info("Engineering features...")
        
        # Group by container for time-series features
        for container in self.df['container_name'].unique():
            mask = self.df['container_name'] == container
            
            # Rolling averages (last 5 measurements)
            self.df.loc[mask, 'cpu_rolling_mean'] = \
                self.df.loc[mask, 'cpu_percent'].rolling(window=5, min_periods=1).mean()
            
            self.df.loc[mask, 'memory_rolling_mean'] = \
                self.df.loc[mask, 'memory_percent'].rolling(window=5, min_periods=1).mean()
            
            # Rolling std (volatility)
            self.df.loc[mask, 'cpu_rolling_std'] = \
                self.df.loc[mask, 'cpu_percent'].rolling(window=5, min_periods=1).std().fillna(0)
            
            self.df.loc[mask, 'memory_rolling_std'] = \
                self.df.loc[mask, 'memory_percent'].rolling(window=5, min_periods=1).std().fillna(0)
            
            # Rate of change (delta)
            self.df.loc[mask, 'cpu_delta'] = \
                self.df.loc[mask, 'cpu_percent'].diff().fillna(0)
            
            self.df.loc[mask, 'memory_delta'] = \
                self.df.loc[mask, 'memory_percent'].diff().fillna(0)
            
            # Cumulative restarts rate
            self.df.loc[mask, 'restart_rate'] = \
                self.df.loc[mask, 'restarts'].diff().fillna(0)
        
        # Resource utilization ratio
        self.df['memory_utilization_ratio'] = \
            self.df['memory_usage_mb'] / (self.df['memory_limit_mb'] + 1)
        
        # Disk I/O total
        self.df['disk_io_total'] = \
            self.df['block_read_mb'] + self.df['block_write_mb']
        
        # Network I/O total
        self.df['network_io_total'] = \
            self.df['network_rx_kb'] + self.df['network_tx_kb']
        
        # Time-based features
        self.df['hour'] = self.df['timestamp'].dt.hour
        self.df['minute'] = self.df['timestamp'].dt.minute
        
        logger.info(f"Created {len(self.df.columns)} total features")
        
        return self
    
    def get_feature_columns(self):
        """Get list of feature columns for training"""
        feature_cols = [
            'cpu_percent', 'memory_percent', 'memory_usage_mb',
            'network_rx_kb', 'network_tx_kb',
            'block_read_mb', 'block_write_mb',
            'pids', 'restarts', 'uptime_seconds',
            'cpu_rolling_mean', 'memory_rolling_mean',
            'cpu_rolling_std', 'memory_rolling_std',
            'cpu_delta', 'memory_delta', 'restart_rate',
            'memory_utilization_ratio', 'disk_io_total', 'network_io_total',
            'hour', 'minute'
        ]
        
        # Filter to only existing columns
        feature_cols = [col for col in feature_cols if col in self.df.columns]
        
        return feature_cols
    
    def prepare_for_training(self, test_size=0.2):
        """Prepare train/test split"""
        from sklearn.model_selection import train_test_split
        
        logger.info("Preparing data for training...")
        
        feature_cols = self.get_feature_columns()
        
        X = self.df[feature_cols]
        y = self.df['label']
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )
        
        logger.info(f"Training set: {len(X_train)} samples")
        logger.info(f"Test set: {len(X_test)} samples")
        
        return X_train, X_test, y_train, y_test
    
    def save_processed_data(self, output_path='data/processed_data.csv'):
        """Save processed data"""
        logger.info(f"Saving processed data to {output_path}")
        self.df.to_csv(output_path, index=False)
        logger.info(f"Saved {len(self.df)} records")
        
        return self
    
    def run_pipeline(self):
        """Run complete preprocessing pipeline"""
        logger.info("=== Starting preprocessing pipeline ===")
        
        self.load_data()
        self.clean_data()
        self.create_labels()
        self.engineer_features()
        self.save_processed_data()
        
        logger.info("=== Preprocessing complete ===")
        
        return self


if __name__ == "__main__":
    # Run preprocessing
    preprocessor = DataPreprocessor()
    preprocessor.run_pipeline()
    
    # Show summary
    print("\n=== Data Summary ===")
    print(f"Total records: {len(preprocessor.df)}")
    print(f"\nLabel distribution:")
    print(preprocessor.df['label'].value_counts())
    print(f"\nFeature columns: {len(preprocessor.get_feature_columns())}")
    print(preprocessor.get_feature_columns())
