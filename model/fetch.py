import requests                          
from collections import defaultdict

handle = "abhinav09955"                  
url = f"https://codeforces.com/api/user.status?handle={handle}"

response = requests.get(url)             
data = response.json()                   

attempted = defaultdict(set)             
solved_tags = defaultdict(set)
failed_subs = defaultdict(int)

for sub in data["result"]:
    problem = sub["problem"]
    key = (problem.get("contestId"), problem.get("index"))

    for tag in problem["tags"]:
        attempted[tag].add(key)

        if sub["verdict"] == "OK":
            solved_tags[tag].add(key)
        else:
            failed_subs[tag] += 1

results = []

for tag in attempted:
    if len(attempted[tag]) < 10:         
        continue

    score = len(solved_tags[tag]) / (failed_subs[tag] + len(attempted[tag]))
    results.append((score, tag))

results.sort()                           

print("Weakest topics:")
for score, tag in results[:5]:
    print(f"  {tag}: {score:.2f}")

print("Strongest topics:")
for score, tag in results[-5:][::-1]:
    print(f"  {tag}: {score:.2f}")