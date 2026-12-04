
import os
import json
from urllib.request import Request, urlopen


API_BASE_URL = os.getenv(
    "AEGIS_API_URL",
    "http://127.0.0.1:8090"
).rstrip("/")

API_URL = f"{API_BASE_URL}/api/state"

API_TOKEN = os.getenv("AEGIS_API_TOKEN", "")


def get_live_telemetry():
    try:
        headers = {
            "Accept": "application/json"
        }

        if API_TOKEN:
            headers["Authorization"] = f"Bearer {API_TOKEN}"

        request = Request(API_URL, headers=headers)

        with urlopen(request, timeout=10) as response:
            state = json.load(response)

        team4 = state["team4"]

        telemetry = dict(team4["telemetry"])

        telemetry.update({
            "brakes": team4["brakes"],
            "refusal": team4["refusal"],
            "simulation_time": state["t"],
            "mission_state": state["team1"]["state"]
        })

        return telemetry

    except (OSError, ValueError, KeyError, TypeError):
        return None
