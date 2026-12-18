
import os
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split


# Find project directory
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# CSV file location
CSV_FILE = os.path.join(PROJECT_DIR, "data", "gestures.csv")


# Normalize one hand sample
def normalize_landmarks(landmarks):
    landmarks = np.array(landmarks)

    # Use wrist as reference point
    wrist = landmarks[0]
    relative_landmarks = landmarks - wrist

    # Find largest absolute coordinate
    max_value = np.max(np.abs(relative_landmarks))

    # Avoid division by zero
    if max_value == 0:
        return relative_landmarks

    # Scale coordinates
    normalized = relative_landmarks / max_value

    return normalized


# Load dataset
data = pd.read_csv(CSV_FILE)

# Separate features and labels
X = data.drop(columns=["label"])
y = data["label"]

# Convert each sample from 63 values into 21 landmarks
# Normalize it, then flatten it back into 63 values
X_normalized = np.array([
    normalize_landmarks(row.reshape(21, 3)).flatten()
    for row in X.to_numpy()
])


# Display dataset information
print("Dataset loaded successfully!")
print("Original features shape:", X.shape)
print("Normalized features shape:", X_normalized.shape)
print("Labels shape:", y.shape)

print("\nSamples per gesture:")
print(y.value_counts())


# Split dataset into training and testing sets
X_train, X_test, y_train, y_test = train_test_split(
    X_normalized,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)


# Display training and testing information
print("\nTraining samples:", len(X_train))
print("Testing samples:", len(X_test))
print("Training features shape:", X_train.shape)
print("Testing features shape:", X_test.shape)
