import requests

DATA_SERVICE_URL = "http://data_service:8000/candles"

def fetch_candles():
    try:
        response = requests.get(DATA_SERVICE_URL, timeout=5)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        raise RuntimeError(f"Data service unavailable: {e}")

# import requests

# DATA_SERVICE_URL = "http://data_service:8000/candles"

# def fetch_candles():
#     response = requests.get(DATA_SERVICE_URL, timeout=5)
#     response.raise_for_status()
#     return response.json()
