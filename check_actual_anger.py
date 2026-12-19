
import pandas as pd
from sklearn.model_selection import train_test_split

df = pd.read_csv("data/final_dataset.csv")

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

X = df["sentence"].fillna("")
y = df[emotions].fillna(0).astype(int)

X_train, X_temp, y_train, y_temp = train_test_split(
    X, y, test_size=0.30, random_state=42
)

X_val, X_test, y_val, y_test = train_test_split(
    X_temp, y_temp, test_size=0.50, random_state=42
)

print("\nACTUAL ANGER SAMPLES IN TEST SET:\n")

for sentence in X_test[y_test["Anger"] == 1]:
    print("-", sentence)

print("\nTOTAL:", y_test["Anger"].sum())
