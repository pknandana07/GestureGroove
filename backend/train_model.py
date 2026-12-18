import os
import joblib
import numpy as np
import pandas as pd

from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_score,
    train_test_split
)
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix


# Find project directory
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# CSV file location
CSV_FILE = os.path.join(PROJECT_DIR, "data", "gestures.csv")

# Model save location
MODEL_DIR = os.path.join(PROJECT_DIR, "models")
MODEL_FILE = os.path.join(MODEL_DIR, "gesture_model.pkl")


# Normalize one hand sample
def normalize_landmarks(landmarks):
    landmarks = np.array(landmarks)

    wrist = landmarks[0]
    relative_landmarks = landmarks - wrist

    max_value = np.max(np.abs(relative_landmarks))

    if max_value == 0:
        return relative_landmarks

    return relative_landmarks / max_value


# Create the model (one place, so training and cross-validation match)
def make_model():
    return RandomForestClassifier(
        n_estimators=100,
        random_state=42,
        class_weight="balanced"
    )


# Load dataset
data = pd.read_csv(CSV_FILE)

# Separate features and labels
X = data.drop(columns=["label"])
y = data["label"]

# 21 landmarks x 3 coordinates = 63 features
if X.shape[1] != 63:
    raise ValueError(
        f"Expected 63 landmark columns, found {X.shape[1]}. "
        "Check data/gestures.csv."
    )

# Show how many samples each gesture has
print("Samples per gesture:")
print(y.value_counts())

smallest_class = int(y.value_counts().min())

if smallest_class < 2:
    raise ValueError("Every gesture needs at least 2 samples.")

# A model that only knows 4 gestures must pick one of them for ANY hand pose.
# A "none" class (relaxed hand, random poses) prevents accidental triggers.
if "none" not in set(y):
    print(
        "\nWarning: no 'none' class found. A relaxed hand will be "
        "forced into one of your gestures. Collect some 'none' samples."
    )

# Normalize all samples
X_normalized = np.array([
    normalize_landmarks(row.reshape(21, 3)).flatten()
    for row in X.to_numpy()
])


# Split dataset
X_train, X_test, y_train, y_test = train_test_split(
    X_normalized,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)


# Create Random Forest model
model = make_model()


# Train the model
print("\nTraining Random Forest model...")
model.fit(X_train, y_train)


# Make predictions
y_pred = model.predict(X_test)


# Evaluate model
accuracy = accuracy_score(y_test, y_pred)

print("\nModel Accuracy:", round(accuracy * 100, 2), "%")

print("\nClassification Report:")
print(classification_report(y_test, y_pred))

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred))


# Cross-validation: a more honest estimate than a single split
n_splits = min(5, smallest_class)

cv_scores = cross_val_score(
    make_model(),
    X_normalized,
    y,
    cv=StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
)

print(
    f"\n{n_splits}-fold cross-validation accuracy: "
    f"{cv_scores.mean() * 100:.2f}% (+/- {cv_scores.std() * 100:.2f})"
)


# Retrain on ALL data for the final model (the split above was only for testing)
model = make_model()
model.fit(X_normalized, y)


# Save trained model
os.makedirs(MODEL_DIR, exist_ok=True)
joblib.dump(model, MODEL_FILE)

print("\nModel saved successfully!")
print("Saved at:", MODEL_FILE)