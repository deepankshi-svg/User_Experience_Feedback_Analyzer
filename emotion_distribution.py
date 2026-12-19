import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("data/final_dataset.csv")

emotions = [
    "Joy", "Trust", "Fear", "Surprise", "Sadness",
    "Disgust", "Anger", "Anticipation", "Neutral"
]

counts = df[emotions].sum()

print("EMOTION DISTRIBUTION:")
print(counts)

counts.plot(kind="bar", figsize=(10, 5))

plt.title("Emotion Distribution in Dataset")
plt.xlabel("Emotions")
plt.ylabel("Number of Sentences")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()