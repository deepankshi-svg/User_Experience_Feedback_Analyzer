
import pandas as pd
import joblib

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

model = joblib.load("final_emotion_model.pkl")
tfidf = joblib.load("final_tfidf_vectorizer.pkl")

X_test_tfidf = tfidf.transform(X_test)
probabilities = model.predict_proba(X_test_tfidf)

i = emotions.index("Anger")
threshold = 0.5

predicted = probabilities[:, i] >= threshold
actual = y_test["Anger"].values

print("\nFALSE POSITIVE ANGER:\n")

for sentence in X_test[predicted & (actual == 0)]:
    print("-", sentence)

print("\nFALSE POSITIVES:", sum(predicted & (actual == 0)))
print("TRUE POSITIVES:", sum(predicted & (actual == 1)))
