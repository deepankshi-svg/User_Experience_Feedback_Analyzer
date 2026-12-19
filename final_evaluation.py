
import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.multiclass import OneVsRestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score

# Load dataset
df = pd.read_csv("data/final_dataset.csv")

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

X = df["sentence"].fillna("")
y = df[emotions].fillna(0).astype(int)

# Split dataset: 70% training, 15% validation, 15% testing
X_train, X_temp, y_train, y_temp = train_test_split(
    X, y, test_size=0.30, random_state=42
)

X_val, X_test, y_val, y_test = train_test_split(
    X_temp, y_temp, test_size=0.50, random_state=42
)

# TF-IDF
tfidf = TfidfVectorizer(
    max_features=3000,
    ngram_range=(1, 2),
    min_df=2
)

X_train_tfidf = tfidf.fit_transform(X_train)
X_val_tfidf = tfidf.transform(X_val)
X_test_tfidf = tfidf.transform(X_test)

# Train model
model = OneVsRestClassifier(
    LogisticRegression(
        max_iter=2000,
        class_weight="balanced"
    )
)

model.fit(X_train_tfidf, y_train)

# Validation predictions
val_probabilities = model.predict_proba(X_val_tfidf)

# Tune thresholds using validation data only
thresholds = {}

print("\nOPTIMIZED EMOTION THRESHOLDS")

for i, emotion in enumerate(emotions):

    best_threshold = 0.5
    best_f1 = -1

    # Avoid unstable tuning with very few positive examples
    if y_val.iloc[:, i].sum() < 5:
        thresholds[emotion] = 0.5
        print(emotion, ":", 0.5, "(default)")
        continue

    for threshold in np.arange(0.10, 0.91, 0.05):

        pred = (
            val_probabilities[:, i] >= threshold
        ).astype(int)

        score = f1_score(
            y_val.iloc[:, i],
            pred,
            zero_division=0
        )

        if score > best_f1:
            best_f1 = score
            best_threshold = threshold

    thresholds[emotion] = float(best_threshold)

    print(emotion, ":", round(best_threshold, 2))

# Final test evaluation
test_probabilities = model.predict_proba(X_test_tfidf)

predictions = np.column_stack([
    (test_probabilities[:, i] >= thresholds[emotion]).astype(int)
    for i, emotion in enumerate(emotions)
])

print("\nFINAL TEST EVALUATION")

print(classification_report(
    y_test,
    predictions,
    target_names=emotions,
    zero_division=0
))

micro = f1_score(y_test, predictions, average="micro")
macro = f1_score(y_test, predictions, average="macro")

print("Micro F1:", round(micro, 3))
print("Macro F1:", round(macro, 3))

# Save model, vectorizer and thresholds
joblib.dump(model, "final_emotion_model.pkl")
joblib.dump(tfidf, "final_tfidf_vectorizer.pkl")
joblib.dump(thresholds, "emotion_thresholds.pkl")

print("\nIMPROVED MODEL TRAINED AND SAVED!")
