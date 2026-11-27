import pandas as pd                                      
from sklearn.linear_model import LogisticRegression      
from sklearn.preprocessing import StandardScaler         
from sklearn.pipeline import make_pipeline               
from sklearn.metrics import accuracy_score, roc_auc_score    
from sklearn.model_selection import GroupShuffleSplit    
from sklearn.ensemble import HistGradientBoostingClassifier


df = pd.read_csv("all_data_v2.csv")    
                
print("Rows:", len(df), "Users:", df["handle"].nunique())   # pandas
df["rating_diff"] = df["rating"] - df["user_rating"]     # pandas
df["tag_rate"] = df["tag_rate"].fillna(0.5)              # pandas

splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)   # scikit-learn
train_idx, test_idx = next(splitter.split(df, groups=df["handle"]))
train, test = df.iloc[train_idx], df.iloc[test_idx]      # pandas

guess = train["first_try"].mode()[0]                     # pandas
print("Baseline:", round((test["first_try"] == guess).mean(), 3))

old = ["rating", "user_rating", "rating_diff", "solved_before"]

for features in [old, old + ["tag_rate"]]:               
    model = HistGradientBoostingClassifier(random_state=42)    # scikit-learn  
    model.fit(train[features], train["first_try"])

    pred = model.predict(test[features])
    prob = model.predict_proba(test[features])[:, 1]

    print(features)
    print("  Accuracy:", round(accuracy_score(test["first_try"], pred), 3))   # scikit-learn
    print("  ROC AUC:", round(roc_auc_score(test["first_try"], prob), 3))     # scikit-learn



    features = old + ["tag_rate"]                            
splitter = GroupShuffleSplit(n_splits=5, test_size=0.2, random_state=42)   # scikit-learn
scores = []

for train_idx, test_idx in splitter.split(df, groups=df["handle"]):
    train, test = df.iloc[train_idx], df.iloc[test_idx]  # pandas

    model = HistGradientBoostingClassifier(random_state=42)    # scikit-learn
    model.fit(train[features], train["first_try"])

    prob = model.predict_proba(test[features])[:, 1]
    scores.append(roc_auc_score(test["first_try"], prob))      # scikit-learn

print("Each split:", [round(float(s), 3) for s in scores])
print("Average ROC AUC:", round(float(sum(scores) / len(scores)), 3))