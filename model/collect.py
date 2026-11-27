import time                              
import requests                         
import pandas as pd                     
from collections import defaultdict     
base = "https://codeforces.com/api"

def api(method, handle):
    data = requests.get(f"{base}/{method}?handle={handle}", timeout=60).json()  
    time.sleep(2)                        
    if data["status"] != "OK":
        raise ValueError(data.get("comment"))
    return data["result"]

def build_rows(handle):                 
    subs = api("user.status", handle)
    history = api("user.rating", handle)

    def rating_at(when):
        rating = None
        for change in history:
            if change["ratingUpdateTimeSeconds"] < when:
                rating = change["newRating"]
            else:
                break
        return rating

    rows = {}
    solved = set()
    tag_tried = defaultdict(int)         
    tag_first = defaultdict(int)         

    for sub in sorted(subs, key=lambda s: s["creationTimeSeconds"]):
        problem = sub["problem"]
        key = (problem.get("contestId"), problem.get("index"))
        accepted = sub.get("verdict") == "OK"

        if key not in rows:
            tags = problem.get("tags", [])
            tried = sum(tag_tried[t] for t in tags)
            first = sum(tag_first[t] for t in tags)

            rows[key] = {
                "handle": handle,
                "time": sub["creationTimeSeconds"],
                "rating": problem.get("rating"),
                "user_rating": rating_at(sub["creationTimeSeconds"]),
                "solved_before": len(solved),
                "tag_rate": first / tried if tried else None,
                "first_try": 1 if accepted else 0,
            }

            for t in tags:              
                tag_tried[t] += 1
                if accepted:
                    tag_first[t] += 1

        if accepted:
            solved.add(key)

    return [r for r in rows.values()
            if r["rating"] is not None and r["user_rating"] is not None]

with open("handles.txt") as f:
    handles = f.read().split()

all_rows = []

for i, handle in enumerate(handles):    
    try:
        all_rows += build_rows(handle)
    except Exception as e:
        print("Skipped", handle, e)

    pd.DataFrame(all_rows).to_csv("all_data_v2.csv", index=False)  
    print(i + 1, handle, "total rows:", len(all_rows))