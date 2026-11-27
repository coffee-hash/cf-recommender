import random                            
import requests                          

url = "https://codeforces.com/api/user.ratedList?activeOnly=true"
users = requests.get(url).json()["result"]            

random.seed(42)                                       
handles = []

for low, high in [(0, 1000), (1000, 1200), (1200, 1400), (1400, 1600), (1600, 2200)]:
    group = [u["handle"] for u in users if low <= u["rating"] < high]   
    handles += random.sample(group, 40)               

with open("handles.txt", "w") as f:                   
    f.write("\n".join(handles))

print(len(handles))