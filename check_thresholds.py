
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.metrics import precision_score, recall_score, f1_score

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

model = joblib.load("final_emotion_model.pkl")
tfidf = joblib.load("final_tfidf_vectorizer.pkl")

X_val_tfidf = tfidf.transform(X_val)
probabilities = model.predict_proba(X_val_tfidf)

print("\nVALIDATION EMOTION COUNTS")

for emotion in emotions:
    print(emotion, ":", y_val[emotion].sum())

print("\nANGER THRESHOLD COMPARISON")

i = emotions.index("Anger")

for threshold in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7]:

    pred = (probabilities[:, i] >= threshold).astype(int)
    actual = y_val["Anger"]

    print("\nThreshold:", threshold)
    print("Precision:", round(
        precision_score(actual, pred, zero_division=0), 3
    ))
    print("Recall:", round(
        recall_score(actual, pred, zero_division=0), 3
    ))
    print("F1:", round(
        f1_score(actual, pred, zero_division=0), 3
    ))
    print("Predicted:", pred.sum())
