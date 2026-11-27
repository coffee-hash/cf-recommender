import pandas as pd                                          # pandas
import joblib                                                # joblib
from sklearn.ensemble import HistGradientBoostingClassifier  # scikit-learn

df = pd.read_csv("all_data_v2.csv")                          # pandas
df["rating_diff"] = df["rating"] - df["user_rating"]         # pandas
df["tag_rate"] = df["tag_rate"].fillna(0.5)                  # pandas

features = ["rating", "user_rating", "rating_diff", "solved_before", "tag_rate"]

model = HistGradientBoostingClassifier(random_state=42)      # scikit-learn
model.fit(df[features], df["first_try"])                     # scikit-learn: all rows

joblib.dump(model, "model.pkl")                              # joblib
print("Saved")