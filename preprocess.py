
import pandas as pd

df = pd.read_csv("data/Ground Truth.csv", sep=";")

print("DUPLICATE SENTENCES:")
print(df["sentence"].duplicated().sum())

print("\nEMPTY SENTENCES:")
print(df["sentence"].isnull().sum())

print("\nREJECT DISTRIBUTION:")
print(df["Reject"].value_counts())

print("\nTEXT LENGTH:")
print(df["sentence"].str.len().describe())

print("\nUNIQUE SENTENCES:")
print(df["sentence"].nunique())
