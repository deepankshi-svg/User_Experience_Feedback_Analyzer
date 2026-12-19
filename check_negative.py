
import pandas as pd

df = pd.read_csv("data/final_dataset.csv")

emotions = ["Sadness", "Anger", "Disgust", "Fear"]

for emotion in emotions:
    print("\n==========", emotion, "==========")

    samples = df[df[emotion] == 1]["sentence"].head(10)

    for sentence in samples:
        print("-", sentence)
