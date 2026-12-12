
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score
)

# 1. Load dataset
df = pd.read_excel(
    "geospatial_data/LandslideDatabase.xlsx",
    sheet_name="hexagon tiles",
    na_values=["<Null>"]
)

# 2. Define geographical features
geo_features = [
    "ELEV_MEAN",
    "ELEV_RANGE",
    "ELEV_STD",
    "Slope_MEAN",
    "Slope_MAX",
    "Slope_RANGE"
]

# Model B additionally uses historical inventory
all_features = geo_features + ["Inventory_COUNT"]

df = df.dropna(
    subset=all_features + ["Susceptibility_MEAN"]
).copy()

for col in all_features + ["Susceptibility_MEAN"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(
    subset=all_features + ["Susceptibility_MEAN"]
)

# 3. Create target
median = df["Susceptibility_MEAN"].median()

y = (
    df["Susceptibility_MEAN"] > median
).astype(int)

# 4. Split data ONCE for a fair comparison
X = df[all_features]

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# 5. Define both models
models = {
    "Model A - Geographical features only": geo_features,
    "Model B - Geography + Inventory": all_features
}

# 6. Train and compare
for name, features in models.items():

    model = RandomForestClassifier(
        n_estimators=100,
        random_state=42,
        class_weight="balanced"
    )

    model.fit(
        X_train[features],
        y_train
    )

    predictions = model.predict(
        X_test[features]
    )

    probabilities = model.predict_proba(
        X_test[features]
    )[:, 1]

    print("\n" + "=" * 55)
    print(name)
    print("=" * 55)

    print(f"Accuracy:  {accuracy_score(y_test, predictions):.4f}")
    print(f"Precision: {precision_score(y_test, predictions):.4f}")
    print(f"Recall:    {recall_score(y_test, predictions):.4f}")
    print(f"F1 Score:  {f1_score(y_test, predictions):.4f}")
    print(f"ROC-AUC:   {roc_auc_score(y_test, probabilities):.4f}")
