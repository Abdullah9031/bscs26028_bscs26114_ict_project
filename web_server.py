import datetime
import json
import math
import os
import re
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent
GOOGLE_ROUTES_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"
_google_api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "").strip() or None


def duration_seconds(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d+(?:\.\d+)?s", value):
        raise ValueError("Google Routes returned an invalid duration")
    seconds = float(value[:-1])
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("Google Routes returned an invalid duration")
    return seconds


class TrafficSignalHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path.startswith("/api/") and not self.is_local_request():
            return
        if path == "/api/google-route":
            self.google_route()
            return
        if path == "/api/google-key-status":
            self.send_json(200, {"configured": _google_api_key is not None})
            return
        if path.startswith("/api/"):
            self.send_json(404, {"error": "API endpoint not found"})
            return
        super().do_GET()

    def do_POST(self):
        if urlsplit(self.path).path != "/api/google-key":
            self.send_json(404, {"error": "API endpoint not found"})
            return
        if not self.is_local_browser_request():
            return
        if not self.headers.get("Content-Type", "").lower().startswith(
            "application/json"
        ):
            self.send_json(415, {"error": "Send the API key as JSON"})
            return
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(400, {"error": "Invalid request length"})
            return
        if content_length <= 0 or content_length > 4096:
            self.send_json(413, {"error": "Request body must be under 4 KB"})
            return
        try:
            payload = json.loads(self.rfile.read(content_length))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, {"error": "Invalid JSON request"})
            return
        api_key = payload.get("apiKey") if isinstance(payload, dict) else None
        if (
            not isinstance(api_key, str)
            or not api_key.strip()
            or len(api_key) > 512
            or any(character.isspace() for character in api_key)
        ):
            self.send_json(400, {"error": "Enter a valid Google API key"})
            return

        global _google_api_key
        _google_api_key = api_key.strip()
        self.send_json(200, {"configured": True})

    def do_DELETE(self):
        if urlsplit(self.path).path != "/api/google-key":
            self.send_json(404, {"error": "API endpoint not found"})
            return
        if not self.is_local_browser_request():
            return

        global _google_api_key
        _google_api_key = None
        os.environ.pop("GOOGLE_MAPS_API_KEY", None)
        self.send_json(200, {"configured": False})

    def is_local_request(self):
        expected_host = f"127.0.0.1:{self.server.server_port}"
        origin = self.headers.get("Origin")
        if self.headers.get("Host") != expected_host or (
            origin is not None and origin != f"http://{expected_host}"
        ):
            self.send_json(403, {"error": "API is available only to this local app"})
            return False
        return True

    def is_local_browser_request(self):
        expected_host = f"127.0.0.1:{self.server.server_port}"
        if (
            self.headers.get("Host") != expected_host
            or self.headers.get("Origin") != f"http://{expected_host}"
        ):
            self.send_json(403, {"error": "Settings are available only to this local app"})
            return False
        return True

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def google_route(self):
        if not _google_api_key:
            self.send_json(
                503,
                {
                    "error": (
                        "No Google API key is configured. Open Google API settings "
                        "in this page and enter a restricted key."
                    )
                },
            )
            return

        payload = {
            "origin": {
                "location": {
                    "latLng": {"latitude": 31.554504, "longitude": 74.335147}
                }
            },
            "destination": {
                "location": {
                    "latLng": {"latitude": 31.508087, "longitude": 74.469576}
                }
            },
            "travelMode": "DRIVE",
            "routingPreference": "TRAFFIC_AWARE",
            "departureTime": (
                datetime.datetime.now(datetime.timezone.utc)
                .isoformat(timespec="seconds")
                .replace("+00:00", "Z")
            ),
            "computeAlternativeRoutes": False,
            "polylineQuality": "OVERVIEW",
            "units": "METRIC",
        }
        request = urllib.request.Request(
            GOOGLE_ROUTES_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "X-Goog-Api-Key": _google_api_key,
                "X-Goog-FieldMask": (
                    "routes.duration,routes.staticDuration,routes.distanceMeters,"
                    "routes.polyline.encodedPolyline"
                ),
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                google_data = json.loads(response.read())
        except urllib.error.HTTPError as error:
            try:
                error_data = json.loads(error.read())
            except (UnicodeDecodeError, json.JSONDecodeError):
                error_data = {}
            google_error = (
                error_data.get("error", {})
                if isinstance(error_data, dict)
                else {}
            )
            message = (
                google_error.get("message", "The request was rejected.")
                if isinstance(google_error, dict)
                else "The request was rejected."
            )
            self.send_json(
                502,
                {"error": f"Google Routes API returned HTTP {error.code}: {message}"},
            )
            return
        except (TimeoutError, urllib.error.URLError) as error:
            self.send_json(
                502, {"error": f"Google Routes API could not be reached: {error}"}
            )
            return
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            self.send_json(
                502, {"error": f"Google Routes API returned invalid JSON: {error}"}
            )
            return

        try:
            route = google_data["routes"][0]
            encoded_polyline = route["polyline"]["encodedPolyline"]
            result = {
                "trafficDurationSeconds": duration_seconds(route["duration"]),
                "staticDurationSeconds": duration_seconds(route["staticDuration"]),
                "distanceMeters": route["distanceMeters"],
                "encodedPolyline": encoded_polyline,
                "fetchedAt": datetime.datetime.now(
                    datetime.timezone.utc
                ).isoformat(timespec="seconds"),
            }
            if (
                not isinstance(encoded_polyline, str)
                or not encoded_polyline
                or not isinstance(result["distanceMeters"], (int, float))
                or not math.isfinite(result["distanceMeters"])
                or result["distanceMeters"] <= 0
            ):
                raise ValueError("Google Routes returned invalid route details")
        except (IndexError, KeyError, TypeError, ValueError) as error:
            self.send_json(
                502, {"error": f"Google Routes returned incomplete route data: {error}"}
            )
            return

        self.send_json(200, result)


def main():
    port = int(os.environ.get("PORT", "8765"))
    with ThreadingHTTPServer(("127.0.0.1", port), TrafficSignalHandler) as server:
        print(f"Traffic simulator running at http://127.0.0.1:{port}/")
        if not _google_api_key:
            print("Configure the Google API key from the Lahore route page.")
        server.serve_forever()


if __name__ == "__main__":
    main()
