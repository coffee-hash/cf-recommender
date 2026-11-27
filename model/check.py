import pandas as pd                      # pandas

df = pd.read_csv("all_data.csv")         # pandas
print("Rows:", len(df))                 
print("Users:", df["handle"].nunique())  # pandas
print(df["first_try"].value_counts())    # pandas