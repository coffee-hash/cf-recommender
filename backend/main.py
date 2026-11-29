import time                                    # time (standard library)
from collections import defaultdict          # collections (standard library)
from pathlib import Path                     # pathlib (standard library)

import joblib                                # joblib
import pandas as pd                          # pandas
import requests                              # requests
from fastapi import FastAPI, HTTPException   # fastapi

# Everything not marked with a library name is plain Python.
from datetime import datetime, timedelta, timezone   # datetime (standard library)

IST = timezone(timedelta(hours=5, minutes=30))      


BASE = "https://codeforces.com/api"
FEATURES = ["rating", "user_rating", "rating_diff", "solved_before", "tag_rate"]
MIN_PROB, MAX_PROB = 0.40, 0.70   
BELOW, ABOVE = 100, 300                   
MIN_ATTEMPTED = 10                           # problems needed to judge a topic

app = FastAPI()                              # fastapi

MODEL_PATH = Path(__file__).parent.parent / "model" / "model.pkl"   # pathlib
model = joblib.load(MODEL_PATH)              # joblib: loaded once

problem_cache = []                           # problem list, downloaded once
last_call = 0.0
cache = {}                       # (handle, limit) -> (saved_time, result)
CACHE_SECONDS = 600              # 10 minutes


def api(method, **params):
    """Call the Codeforces API, at most once every 2 seconds."""
    global last_call
    wait = 2 - (time.time() - last_call)     # time
    if wait > 0:
        time.sleep(wait)
    try:
        data = requests.get(f"{BASE}/{method}", params=params, timeout=60).json()   # requests
    except (requests.RequestException, ValueError):
        raise HTTPException(502, "Could not reach Codeforces")      # fastapi
    finally:
        last_call = time.time()
    if data["status"] != "OK":
        raise HTTPException(400, data.get("comment", "Codeforces error"))
    return data["result"]


def get_problems():
    if not problem_cache:
        problem_cache.extend(api("problemset.problems")["problems"])
    return problem_cache


def get_user_state(handle):
    subs = api("user.status", handle=handle)
    history = api("user.rating", handle=handle)
    if not history:
        raise HTTPException(400, "This user has no rated contests yet")

    seen, solved = set(), set()
    tag_tried = defaultdict(int)             # collections: for tag_rate
    tag_first = defaultdict(int)
    attempted = defaultdict(set)             # for topic strength
    solved_tags = defaultdict(set)
    failed_subs = defaultdict(int)
    by_rating = defaultdict(int)     # collections
    by_day = defaultdict(int)

    for sub in sorted(subs, key=lambda s: s["creationTimeSeconds"]):
        problem = sub["problem"]
        key = (problem.get("contestId"), problem.get("index"))
        tags = problem.get("tags", [])
        accepted = sub.get("verdict") == "OK"

        if key not in seen:                  # first submission on this problem
            seen.add(key)
            for t in tags:
                tag_tried[t] += 1
                if accepted:
                    tag_first[t] += 1

        for t in tags:
            attempted[t].add(key)
            if accepted:
                solved_tags[t].add(key)
            else:
                failed_subs[t] += 1

        if accepted and key not in solved:
            solved.add(key)
            if "rating" in problem:
                by_rating[problem["rating"]] += 1
            day = datetime.fromtimestamp(sub["creationTimeSeconds"], IST).date().isoformat()   # datetime
            by_day[day] += 1

    return {
        "rating": history[-1]["newRating"],
        "seen": seen,
        "solved": solved,
        "tag_tried": tag_tried,
        "tag_first": tag_first,
        "attempted": attempted,
        "solved_tags": solved_tags,
        "failed_subs": failed_subs,
        "by_rating": by_rating,
        "by_day": by_day,
    }


def topic_scores(state):
    """solved / (wrong submissions + attempted), weakest first."""
    results = []
    for tag, keys in state["attempted"].items():
        if len(keys) < MIN_ATTEMPTED:
            continue
        score = len(state["solved_tags"][tag]) / (state["failed_subs"][tag] + len(keys))
        results.append({"tag": tag, "score": round(score, 2)})
    return sorted(results, key=lambda r: r["score"])


def tag_rate_for(tags, state):
    tried = sum(state["tag_tried"][t] for t in tags)
    first = sum(state["tag_first"][t] for t in tags)
    return first / tried if tried else 0.5   # same fill value as training


def make_row(rating, user_rating, solved_before, tag_rate):
    return {
        "rating": rating,
        "user_rating": user_rating,
        "rating_diff": rating - user_rating,
        "solved_before": solved_before,
        "tag_rate": tag_rate,
    }


@app.get("/health")                          # fastapi
def health():
    return {"status": "ok"}


@app.get("/predict")
def predict(rating: int, user_rating: int, solved_before: int, tag_rate: float = 0.5):
    row = pd.DataFrame([make_row(rating, user_rating, solved_before, tag_rate)])   # pandas
    prob = model.predict_proba(row[FEATURES])[0, 1]          # scikit-learn
    return {"probability": round(float(prob), 3)}


@app.get("/recommend/{handle}")
def recommend(handle: str, limit: int = 10, refresh: bool = False):
    cache_key = (handle.lower(), limit)
    if not refresh and cache_key in cache:
        saved_time, result = cache[cache_key]
        if time.time() - saved_time < CACHE_SECONDS:     # time: still fresh?
            return result

    state = get_user_state(handle)
    topics = topic_scores(state)
    weak = [t["tag"] for t in topics[:5]]
    strong = [t["tag"] for t in topics[-5:][::-1] if t["tag"] not in weak]

    candidates, rows = [], []
    for p in get_problems():
        key = (p.get("contestId"), p.get("index"))
        tags = p.get("tags", [])
        if "rating" not in p or key in state["seen"] or "*special" in tags:
            continue                         # unrated, already tried, or special
        if weak and not set(weak) & set(tags):
            continue      
        if not state["rating"] - BELOW <= p["rating"] <= state["rating"] + ABOVE:
            continue             # plain Python: skip too easy or too hard                  
        candidates.append(p)
        rows.append(make_row(p["rating"], state["rating"],
                             len(state["solved"]), tag_rate_for(tags, state)))

    picks = []
    if rows:
        probs = model.predict_proba(pd.DataFrame(rows)[FEATURES])[:, 1]   # scikit-learn
        for p, prob in zip(candidates, probs):
            if MIN_PROB <= prob <= MAX_PROB:
                picks.append({
                    "name": p["name"],
                    "rating": p["rating"],
                    "tags": p["tags"],
                    "probability": round(float(prob), 3),
                    "url": f"https://codeforces.com/problemset/problem/{p['contestId']}/{p['index']}",
                })

    

    picks.sort(key=lambda x: x["rating"] * x["probability"], reverse=True)   # plain Python

    final, used = [], set()
    for topic in weak:
        count = 0
        for p in picks:
            if topic in p["tags"] and p["url"] not in used:
                final.append(p)
                used.add(p["url"])
                count += 1
            if count == 2:
                break

    result = {
        "handle": handle,
        "rating": state["rating"],
        "solved": len(state["solved"]),
        "weak_topics": topics[:5],
        "strong_topics": [t for t in topics[::-1] if t["tag"] in strong],
        "recommendations": final[:limit],
        "solved_by_rating": dict(sorted(state["by_rating"].items())),
        "solved_by_day": dict(sorted(state["by_day"].items())),

    }
    cache[cache_key] = (time.time(), result)                   # time
    return result