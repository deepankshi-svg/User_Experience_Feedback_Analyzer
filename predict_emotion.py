
import joblib

model = joblib.load("emotion_model.pkl")
tfidf = joblib.load("tfidf_vectorizer.pkl")

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

print("USER EXPERIENCE FEEDBACK ANALYZER")

text = input("\nEnter your feedback: ")

text_vector = tfidf.transform([text])

probabilities = model.predict_proba(text_vector)[0]

print("\nEMOTION PROBABILITIES:")

for emotion, probability in zip(emotions, probabilities):
    print(f"{emotion}: {probability * 100:.2f}%")
