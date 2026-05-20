import requests

BASE_URL = "http://127.0.0.1:8000"

def call_tool(name, input_data):
    try:
        r = requests.post(
            f"{BASE_URL}/call",
            json={"tool": name, "input": input_data},
            timeout=10
        )
        return r.json()
    except Exception as e:
        return {"error": str(e)}