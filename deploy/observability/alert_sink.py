"""Alertmanager webhook sink (step 5.3): appends each notification to a JSONL file. Standard library only."""

import json
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST, PORT, OUT = sys.argv[1], int(sys.argv[2]), sys.argv[3]


class Sink(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        with open(OUT, "a") as f:
            for a in body.get("alerts", []):
                rec = {
                    "received": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "status": a.get("status"),
                    "alert": a.get("labels", {}).get("alertname"),
                    "labels": a.get("labels", {}),
                    "summary": a.get("annotations", {}).get("summary"),
                    "startsAt": a.get("startsAt"),
                }
                f.write(json.dumps(rec) + "\n")
        self.send_response(200)
        self.end_headers()

    def log_message(self, *a):
        pass


HTTPServer((HOST, PORT), Sink).serve_forever()
