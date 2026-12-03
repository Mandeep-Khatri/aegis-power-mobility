
import json
from urllib.request import urlopen


API_URL = "http://127.0.0.1:8090/api/state"


def get_live_telemetry():
    try:
        with urlopen(API_URL, timeout=3) as response:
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

    except (OSError, ValueError, KeyError):
        return None
