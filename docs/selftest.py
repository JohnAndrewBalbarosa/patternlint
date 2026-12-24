"""Opens the page in a headless Firefox with a throwaway profile, clicks everything and prints what is wrong.

Usage: python3 docs/selftest.py
"""
import json
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PAGE = Path(__file__).parent / "index.html"


class Report(BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.report = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *_):
        pass


def test(width: int) -> dict:
    server = HTTPServer(("127.0.0.1", 0), Report)
    server.timeout, server.report = 90, {"problems": ["no report after 90 seconds"]}
    with tempfile.TemporaryDirectory() as profile:
        frame = Path(profile) / "frame.html"        # a frame gives the exact width, also below the smallest window
        frame.write_text(f'<iframe style="border:0;width:{width}px;height:900px" '
                         f'src="{PAGE.as_uri()}?selftest={server.server_port}"></iframe>')
        browser = subprocess.Popen(
            ["firefox-esr", "--headless", "--no-remote", "--profile", profile, frame.as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        server.handle_request()
        browser.terminate()
        browser.wait()
    server.server_close()
    return server.report


def main() -> int:
    bad = 0
    for width in (1280, 390):
        report = test(width)
        problems = report.pop("problems")
        bad += len(problems)
        print(f"window {width}:", report, f"{len(problems)} problems")
        print("".join(f"  {p}\n" for p in problems), end="")
    return bool(bad)


if __name__ == "__main__":
    raise SystemExit(main())
