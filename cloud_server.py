
import os
import json
import hmac
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


API_TOKEN = os.environ.get("AEGIS_API_TOKEN", "")
PORT = int(os.environ.get("PORT", "8090"))
HOST = os.environ.get("HOST", "127.0.0.1")

START_TIME = time.monotonic()

if not API_TOKEN:
    raise RuntimeError("AEGIS_API_TOKEN is not configured")


class Handler(BaseHTTPRequestHandler):

    def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()

        self.wfile.write(body)

    def authorized(self):
        supplied = self.headers.get("Authorization", "")
        expected = f"Bearer {API_TOKEN}"

        return hmac.compare_digest(
            supplied.encode("utf-8"),
            expected.encode("utf-8")
        )

    def do_GET(self):

        if self.path == "/health":
            self.send_json(200, {
                "status": "healthy",
                "mode": "demonstration"
            })
            return

        if not self.authorized():
            self.send_json(401, {
                "error": "Unauthorized"
            })
            return

        if self.path == "/api/state":
            self.send_json(200, {
                "mode": "demonstration",
                "t": round(time.monotonic() - START_TIME, 2),
                "team1": {
                    "state": "DEMO"
                },
                "team4": {
                    "brakes": True,
                    "refusal": None,
                    "telemetry": {
                        "batt_pct": 95.0,
                        "actual_speed_mps": 0.0,
                        "speed_limit_mps": 0.0,
                        "bus_power_kw": 0.0,
                        "bus_voltage_v": 0.0,
                        "bus_current_a": 0.0,
                        "estimated_range_km": 0.0,
                        "cell_max_temp_c": 25.0,
                        "batt_kwh_remaining": 0.0,
                        "system_mode": "DEMONSTRATION",
                        "drivetrain_health": "DEMO",
                        "active_faults": [],
                        "estop_active": False,
                        "hv_contactor_closed": False,
                        "precharge_complete": False,
                        "bms_balancing_active": False,
                        "rails": {},
                        "motors": {}
                    }
                }
            })
        else:
            self.send_json(404, {
                "error": "Not found"
            })

    def do_POST(self):
        self.send_json(405, {
            "error": "Read-only monitoring service"
        })


if __name__ == "__main__":
    server = ThreadingHTTPServer(
        (HOST, PORT),
        Handler
    )

    print(f"AEGIS monitoring demo running on port {PORT}")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping monitoring server...")
    finally:
        server.server_close()
