"""Auto-approve all pending projects."""
import urllib.request, json, sys

BASE = "http://127.0.0.1:8000"

# Login as investor1
r = json.loads(urllib.request.urlopen(urllib.request.Request(
    f"{BASE}/api/auth/login",
    json.dumps({"username": "investor1", "password": "123456"}).encode(),
    {"Content-Type": "application/json"},
)).read())
token = r["token"]

# Get all projects
r = json.loads(urllib.request.urlopen(urllib.request.Request(
    f"{BASE}/api/admin/projects/all",
    headers={"Authorization": f"Bearer {token}"},
)).read())

for p in r["items"]:
    if p["status"] in ("pending", "draft"):
        req = urllib.request.Request(
            f"{BASE}/api/admin/projects/{p['id']}/approve",
            method="PUT",
            headers={"Authorization": f"Bearer {token}"},
        )
        urllib.request.urlopen(req)
        print(f"Approved: {p['name']} ({p['id']})")

print("Done!")
