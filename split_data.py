
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer

# Load final dataset
df = pd.read_csv("data/final_dataset.csv")

# Input and output
X = df["sentence"]

emotions = [
    "Joy", "Trust", "Fear", "Surprise",
    "Sadness", "Disgust", "Anger",
    "Anticipation", "Neutral"
]

y = df[emotions]

# Split dataset
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# Convert text into numerical features
tfidf = TfidfVectorizer(max_features=3000)

X_train_tfidf = tfidf.fit_transform(X_train)
X_test_tfidf = tfidf.transform(X_test)

# Display results
print("TRAINING DATA:", X_train.shape)
print("TESTING DATA:", X_test.shape)

print("\nTRAINING TF-IDF:", X_train_tfidf.shape)
print("TESTING TF-IDF:", X_test_tfidf.shape)

print("\nTRAINING LABELS:", y_train.shape)
print("TESTING LABELS:", y_test.shape)

print("\nDATA SPLIT COMPLETED!")
