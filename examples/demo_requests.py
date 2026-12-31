import requests

resp = requests.get("https://jsonplaceholder.typicode.com/posts")

data = resp.json()
assert isinstance(data, list)

assert resp.status_code == 200

print(resp.json())
print(resp.status_code)