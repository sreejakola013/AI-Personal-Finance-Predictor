import requests

BASE_URL = "http://127.0.0.1:5000"

# Test home API
response = requests.get(BASE_URL + "/")

print("Home API:")
print(response.status_code)
print(response.json())

# Test health API
response = requests.get(BASE_URL + "/api/health")

print("\nHealth API:")
print(response.status_code)
print(response.json())