import time                              
import requests                          
import pandas as pd                      

handle = "abhinav09955"                  
base = "https://codeforces.com/api"

data = requests.get(f"{base}/user.status?handle={handle}").json()      
time.sleep(2)                                                          # time: respect API limit
history = requests.get(f"{base}/user.rating?handle={handle}").json()   

def rating_at(when):
    rating = None                        
    for change in history["result"]:     
        if change["ratingUpdateTimeSeconds"] < when:
            rating = change["newRating"]
        else:
            break
    return rating

subs = sorted(data["result"], key=lambda s: s["creationTimeSeconds"])

rows = {}
solved = set()

for sub in subs:
    problem = sub["problem"]
    key = (problem.get("contestId"), problem.get("index"))

    if key not in rows:
        rows[key] = {
            "rating": problem.get("rating"),
            "user_rating": rating_at(sub["creationTimeSeconds"]),
            "solved_before": len(solved),
            "first_try": 1 if sub["verdict"] == "OK" else 0,
        }

    if sub["verdict"] == "OK":
        solved.add(key)

df = pd.DataFrame(list(rows.values()))              # pandas
df = df.dropna(subset=["rating", "user_rating"])    # pandas
print(df.head())                                    # pandas
print(len(df))                                      
print(df["first_try"].value_counts())               # pandas
df.to_csv("dataset.csv", index=False)               # pandas