#!/usr/bin/env python3
"""Incident generator for the observability blind test.

This script only sends traffic to the local demo app. It does not stop
containers or touch the host; service outages are a separate teacher action.
"""

from __future__ import annotations

import argparse
import json
import secrets
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class Runner:
    target: str
    delay: float

    def request(self, method: str, path: str, payload: dict | None = None, user_agent: str = "incident-runner/1.0") -> int:
        body = json.dumps(payload).encode() if payload is not None else None
        headers = {"User-Agent": user_agent}
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(f"{self.target}{path}", data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=5) as response:
                return response.status
        except HTTPError as error:
            return error.code
        except URLError as error:
            print(f"request failed: {path}: {error.reason}")
            return 0

    def normal(self) -> None:
        for _ in range(5):
            self.request("GET", "/")
            self.request("GET", "/health")
            self.request("POST", "/login", {"email": "demo@example.com", "password": "secret"})
            time.sleep(self.delay)

    def brute_force(self) -> None:
        for index in range(15):
            self.request(
                "POST",
                "/login",
                {"email": "admin@test.com", "password": f"wrong-{index}"},
            )
            time.sleep(self.delay)

    def sqli(self) -> None:
        self.request(
            "POST",
            "/login",
            {"email": "' OR 1=1 --", "password": "x"},
        )

    def scan(self) -> None:
        paths = [
            "/.env",
            "/.git/config",
            "/wp-admin",
            "/admin",
            "/api/v1/users",
            "/debug",
        ]
        for index in range(8):
            for path in paths:
                self.request("GET", f"{path}?scan={index}", user_agent="python-requests/2.31")
                time.sleep(self.delay / 2)

    def mixed(self) -> None:
        self.normal()
        self.brute_force()
        self.sqli()
        self.scan()


SCENARIOS = ("normal", "brute-force", "sqli", "scan", "mixed")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate an observability incident")
    parser.add_argument("--target", default="http://localhost:8020", help="devops-demo base URL")
    scenarios = parser.add_mutually_exclusive_group()
    scenarios.add_argument("--scenario", choices=SCENARIOS, help="run a known scenario")
    scenarios.add_argument("--challenge", action="store_true", help="randomly run a scenario without revealing its name")
    parser.add_argument("--delay", type=float, default=0.15, help="seconds between requests")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    runner = Runner(args.target.rstrip("/"), max(args.delay, 0))
    scenario = secrets.choice(SCENARIOS) if args.challenge else (args.scenario or "mixed")
    if args.challenge:
        print(f"challenge started: target={runner.target}")
    else:
        print(f"incident started: target={runner.target} scenario={scenario}")
    getattr(runner, scenario.replace("-", "_"))()
    print("incident traffic finished; investigate the resulting telemetry")


if __name__ == "__main__":
    main()
