import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
import joblib

# Load data
df = pd.read_csv("attention_log.csv")

# Clean column names
df.columns = df.columns.str.strip()
df = df.dropna()

# -------- FEATURES --------
X = df[[
    "dwell_time",
    "switches_last_min",
    "attention_score"
]]

# -------- LABELS --------
def label_attention(score):
    if score >= 85:
        return "focused"
    elif score >= 70:
        return "drifting"
    else:
        return "doomscroll"

df["attention_state"] = df["attention_score"].apply(label_attention)
y = df["attention_state"]

# -------- TRAIN / TEST SPLIT --------
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42
)

# -------- MODEL --------
model = LogisticRegression(max_iter=1000)
model.fit(X_train, y_train)

# -------- EVALUATION --------
preds = model.predict(X_test)
print(classification_report(y_test, preds))

# -------- SAVE MODEL --------
joblib.dump(model, "attention_model.pkl")
print("✅ Model trained and saved as attention_model.pkl")
