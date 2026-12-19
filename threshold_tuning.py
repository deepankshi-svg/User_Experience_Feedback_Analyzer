import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

df = pd.read_csv("data/final_dataset.csv")

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

X = df["sentence"].fillna("")
y = df[emotions]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

tfidf = joblib.load("tfidf_vectorizer_improved.pkl")
model = joblib.load("emotion_model_improved.pkl")

X_test_tfidf = tfidf.transform(X_test)

probabilities = model.predict_proba(X_test_tfidf)

for threshold in [0.3, 0.4, 0.5, 0.6]:
    predictions = (probabilities >= threshold).astype(int)

    print("\nTHRESHOLD:", threshold)

    print(classification_report(
        y_test,
        predictions,
        target_names=emotions,
        zero_division=0
    ))