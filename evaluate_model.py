~
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    roc_auc_score
)

# Load dataset
df = pd.read_excel(
    "geospatial_data/LandslideDatabase.xlsx",
    sheet_name="hexagon tiles",
    na_values=["<Null>"]
)

features = [
    "ELEV_MEAN",
    "ELEV_RANGE",
    "ELEV_STD",
    "Slope_MEAN",
    "Slope_MAX",
    "Slope_RANGE",
    "Inventory_COUNT"
]

df = df.dropna(
    subset=features + ["Susceptibility_MEAN"]
)

for col in features + ["Susceptibility_MEAN"]:
    df[col] = pd.to_numeric(df[col])

X = df[features]

# Current target definition (for comparison only)
y = (
    df["Susceptibility_MEAN"] >
    df["Susceptibility_MEAN"].median()
).astype(int)

# Stratified split
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# Train model
model = RandomForestClassifier(
    n_estimators=100,
    random_state=42,
    class_weight="balanced"
)

model.fit(X_train, y_train)

# Predictions
y_pred = model.predict(X_test)
y_prob = model.predict_proba(X_test)[:, 1]

# Evaluation
print("\n========== MODEL EVALUATION ==========")

print("Accuracy:", accuracy_score(y_test, y_pred))

print("\nClassification Report:")
print(classification_report(y_test, y_pred))

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred))

print("\nROC-AUC:")
print(roc_auc_score(y_test, y_prob))
