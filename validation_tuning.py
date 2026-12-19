
import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.multiclass import OneVsRestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score

df = pd.read_csv("data/final_dataset.csv")

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

X = df["sentence"].fillna("")
y = df[emotions].fillna(0).astype(int)

# 70% training, 15% validation, 15% testing
X_train, X_temp, y_train, y_temp = train_test_split(
    X, y, test_size=0.30, random_state=42
)

X_val, X_test, y_val, y_test = train_test_split(
    X_temp, y_temp, test_size=0.50, random_state=42
)

print("TRAINING DATA:", len(X_train))
print("VALIDATION DATA:", len(X_val))
print("TESTING DATA:", len(X_test))

# TF-IDF
tfidf = TfidfVectorizer(
    max_features=3000,
    ngram_range=(1, 2),
    min_df=2
)

X_train_tfidf = tfidf.fit_transform(X_train)
X_val_tfidf = tfidf.transform(X_val)

# Train model
model = OneVsRestClassifier(
    LogisticRegression(
        max_iter=2000,
        class_weight="balanced"
    )
)

model.fit(X_train_tfidf, y_train)

# Validation predictions
probabilities = model.predict_proba(X_val_tfidf)

print("\nVALIDATION RESULTS")

for threshold in [0.3, 0.4, 0.5, 0.6]:
    predictions = (probabilities >= threshold).astype(int)

    micro = f1_score(
        y_val, predictions, average="micro", zero_division=0
    )

    macro = f1_score(
        y_val, predictions, average="macro", zero_division=0
    )

    print("\nThreshold:", threshold)
    print("Micro F1:", round(micro, 3))
    print("Macro F1:", round(macro, 3))

print("\nVALIDATION COMPLETED!")
