import os
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

host   = os.getenv("TG_HOST")
graph  = os.getenv("TG_GRAPH")
secret = os.getenv("TG_SECRET")

# Get token
r = requests.post(
    f"{host}/gsql/v1/tokens",
    json={"secret": secret},
    timeout=10
)
r.raise_for_status()
token = r.json()["token"]
print("Token obtained:", token[:40] + "...")

HEADERS = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

def get_vertex_count(vertex_type):
    """Get clean count of a vertex type."""
    r = requests.get(
        f"{host}/restpp/graph/{graph}/vertices/{vertex_type}",
        headers=HEADERS,
        params={"limit": 1000000},
        timeout=30
    )
    data = r.json()
    results = data.get("results", [])
    return len(results)

def get_all_vertices(vertex_type, limit=100):
    """Get list of vertices of a type."""
    r = requests.get(
        f"{host}/restpp/graph/{graph}/vertices/{vertex_type}",
        headers=HEADERS,
        params={"limit": limit},
        timeout=10
    )
    return r.json().get("results", [])

def get_neighbors(vertex_type, vertex_id, edge_type=None, limit=50):
    """Get neighbors of a specific vertex."""
    url = f"{host}/restpp/graph/{graph}/vertices/{vertex_type}/{vertex_id}"
    r = requests.get(url, headers=HEADERS, timeout=10)
    return r.json().get("results", [])

def run_interpreted_query(query):
    """Run a GSQL interpreted query."""
    r = requests.post(
        f"{host}/gsqlserver/gsql/interpretquery",
        headers=HEADERS,
        data=query,
        timeout=30
    )
    return r.json()

# Test connection
if __name__ == "__main__":
    print("\nGraph summary:")
    for vtype in ["Transaction", "DeviceInfo", "DeviceType", "EmailDomain"]:
        count = get_vertex_count(vtype)
        print(f"  {vtype}: {count:,}")