#!/usr/bin/env python3
"""
Model Overfitting Analysis
Check if the model is truly overfitting or just working well
"""

import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import cross_val_score, TimeSeriesSplit
from sklearn.ensemble import RandomForestClassifier
import matplotlib.pyplot as plt
import seaborn as sns

print("=" * 70)
print("OVERFITTING ANALYSIS")
print("=" * 70)

# Load data
df = pd.read_csv('data/metrics_log.csv')
print(f"\n📊 Dataset: {len(df)} records")

# Check label distribution
print("\n📈 Label Distribution:")
label_counts = df.apply(lambda row: 'failed' if row['status'] == 'exited' 
                       else 'critical' if row['restarts'] > 5 and row['uptime_seconds'] < 120
                       else 'degraded' if row['cpu_percent'] > 70 or row['memory_percent'] > 80
                       else 'recovering' if row['restarts'] > 0 and row['uptime_seconds'] < 300
                       else 'healthy', axis=1).value_counts()
print(label_counts)

# Check if patterns are too simple
print("\n🔍 Pattern Analysis:")
print(f"Critical containers (restarts>5, uptime<120s): {len(df[(df['restarts'] > 5) & (df['uptime_seconds'] < 120)])}")
print(f"Degraded containers (cpu>70% OR mem>80%): {len(df[(df['cpu_percent'] > 70) | (df['memory_percent'] > 80)])}")
print(f"Failed containers (exited): {len(df[df['status'] == 'exited'])}")

# Load the trained model
model_data = joblib.load('ml/models/container_health_model.pkl')
feature_cols = model_data['feature_cols']

# Simple preprocessing
df['timestamp'] = pd.to_datetime(df['timestamp'])
df = df.sort_values('timestamp')

# Create simple features (without rolling stats to avoid data leakage)
for container in df['container_name'].unique():
    mask = df['container_name'] == container
    df.loc[mask, 'cpu_delta'] = df.loc[mask, 'cpu_percent'].diff().fillna(0)
    df.loc[mask, 'memory_delta'] = df.loc[mask, 'memory_percent'].diff().fillna(0)

df['memory_utilization_ratio'] = df['memory_usage_mb'] / (df['memory_limit_mb'] + 1)
df['disk_io_total'] = df['block_read_mb'] + df['block_write_mb']
df['network_io_total'] = df['network_rx_kb'] + df['network_tx_kb']

# Create labels
df['label'] = df.apply(lambda row: 'failed' if row['status'] == 'exited'
                      else 'critical' if row['restarts'] > 5 and row['uptime_seconds'] < 120
                      else 'degraded' if row['cpu_percent'] > 70 or row['memory_percent'] > 80
                      else 'recovering' if row['restarts'] > 0 and row['uptime_seconds'] < 300
                      else 'healthy', axis=1)

# Use subset of features that exist
basic_features = ['cpu_percent', 'memory_percent', 'memory_usage_mb',
                 'network_rx_kb', 'network_tx_kb', 'pids', 'restarts', 'uptime_seconds',
                 'cpu_delta', 'memory_delta', 'memory_utilization_ratio', 
                 'disk_io_total', 'network_io_total']

X = df[basic_features].fillna(0)
from sklearn.preprocessing import LabelEncoder
le = LabelEncoder()
y = le.fit_transform(df['label'])

print("\n" + "=" * 70)
print("CROSS-VALIDATION TEST (More Reliable)")
print("=" * 70)

# Standard K-Fold Cross Validation
rf = RandomForestClassifier(n_estimators=100, max_depth=15, random_state=42, n_jobs=-1)
cv_scores = cross_val_score(rf, X, y, cv=5, scoring='accuracy')

print(f"\n5-Fold Cross-Validation Scores: {cv_scores}")
print(f"Mean CV Accuracy: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")

# Time-based split (proper for time-series)
print("\n" + "=" * 70)
print("TIME-SERIES SPLIT (Realistic Test)")
print("=" * 70)

tscv = TimeSeriesSplit(n_splits=5)
ts_scores = []

for i, (train_idx, test_idx) in enumerate(tscv.split(X)):
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]
    
    rf_temp = RandomForestClassifier(n_estimators=50, max_depth=15, random_state=42)
    rf_temp.fit(X_train, y_train)
    score = rf_temp.score(X_test, y_test)
    ts_scores.append(score)
    print(f"Fold {i+1}: {score:.4f}")

print(f"\nMean Time-Series CV Accuracy: {np.mean(ts_scores):.4f} (+/- {np.std(ts_scores) * 2:.4f})")

# Diagnosis
print("\n" + "=" * 70)
print("DIAGNOSIS")
print("=" * 70)

if cv_scores.mean() < 0.95:
    print("⚠️  OVERFITTING DETECTED!")
    print(f"   Original test accuracy (100%) >> CV accuracy ({cv_scores.mean():.2%})")
    print("\n💡 Why this happened:")
    print("   1. Rolling features (5-window avg) create data leakage")
    print("   2. Labels are deterministic from features (restarts, cpu, memory)")
    print("   3. Random split puts similar time-points in train & test")
    print("\n✅ Solutions:")
    print("   1. Use time-based train/test split")
    print("   2. Add noise/uncertainty to labels")
    print("   3. Test on completely different containers")
    print("   4. Reduce model complexity (max_depth)")
else:
    print("✅ Model is performing well!")
    print(f"   CV accuracy ({cv_scores.mean():.2%}) matches test accuracy")
    print("\n   Your labeling is deterministic (which is actually good for rule-based health checks)")

# Feature importance check
print("\n" + "=" * 70)
print("TOP FEATURES (Check if too simple)")
print("=" * 70)

rf.fit(X, y)
feature_importance = pd.DataFrame({
    'feature': basic_features,
    'importance': rf.feature_importances_
}).sort_values('importance', ascending=False)

print(feature_importance.head(10))

if feature_importance.iloc[0]['importance'] > 0.5:
    print(f"\n⚠️  One feature ({feature_importance.iloc[0]['feature']}) dominates!")
    print("   This suggests overly simple decision boundaries")
