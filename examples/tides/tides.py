"""A tide table for one harbour: a page and a small API, with nothing but Python's own library.

Run it with `python3 tides.py`, then open http://localhost:8000.
"""
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path

PAGE = Path(__file__).with_name("index.html")
PORT = 8000

# The moon's tide comes every 12.42 hours, the sun's every 12. Together they make spring and neap tides.
MOON = (1.9, 12.4206)
SUN = (0.6, 12.0)
MEAN_LEVEL = 3.1
FIRST_HIGH = datetime(2026, 1, 3, 11, 24)


def level(moment):
    """The height of the water in metres."""
    hours = (moment - FIRST_HIGH).total_seconds() / 3600
    waves = (height * math.cos(2 * math.pi * hours / period) for height, period in (MOON, SUN))
    return MEAN_LEVEL + sum(waves)


def curve(day, step=timedelta(minutes=10)):
    """The level through one day, as (time, metres) pairs."""
    points = int(timedelta(days=1) / step) + 1
    return [(day + i * step, level(day + i * step)) for i in range(points)]


def turns(day):
    """The day's high and low waters."""
    points = curve(day, timedelta(minutes=1))
    found = []
    for (_, before), (moment, here), (_, after) in zip(points, points[1:], points[2:]):
        if before < here >= after:
            found.append({"kind": "high", "time": f"{moment:%H:%M}", "metres": round(here, 2)})
        elif before > here <= after:
            found.append({"kind": "low", "time": f"{moment:%H:%M}", "metres": round(here, 2)})
    return found


def table(now):
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return {
        "harbour": "Port Alder",
        "date": f"{now:%A, %d %B}",
        "now": {"time": f"{now:%H:%M}", "metres": round(level(now), 2), "rising": level(now + timedelta(minutes=10)) > level(now)},
        "curve": [round(metres, 2) for _, metres in curve(day)],
        "turns": turns(day),
        "week": [{"day": f"{day + timedelta(days=i):%a}", "turns": turns(day + timedelta(days=i))} for i in range(7)],
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.answer("text/html; charset=utf-8", PAGE.read_bytes())
        elif self.path == "/api/today":
            self.answer("application/json", json.dumps(table(datetime.now())).encode())
        else:
            self.send_error(404)

    def answer(self, kind, body):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print(f"Port Alder tides on http://localhost:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
