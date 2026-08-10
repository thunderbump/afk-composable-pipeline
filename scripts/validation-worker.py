#!/usr/bin/env python3
"""Run the repository validation command through AFK's Candidate broker."""

import argparse
import json
import socket
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", required=True)
    args = parser.parse_args()
    request = json.loads(Path(args.request).read_text(encoding="utf-8"))
    capability = request["candidate_broker"]
    broker_request = {
        "schema_version": 1,
        "token": capability["token"],
        "command": ["/candidate/scripts/validate.sh"],
        "timeout_seconds": 2400,
        "output_byte_limit": 64 * 1024 * 1024,
    }
    with socket.socket(socket.AF_UNIX) as client:
        client.connect(capability["socket_path"])
        client.sendall((json.dumps(broker_request) + "\n").encode())
        with client.makefile("r", encoding="utf-8") as response_stream:
            response = json.loads(response_stream.readline())

    passed = response.get("status") == "completed"
    status = "passed" if passed else "rejected"
    evidence = Path(request["evidence_dir"])
    log = response.get("stdout", "") + response.get("stderr", "")
    (evidence / "repository-validation.log").write_text(log, encoding="utf-8")
    result = {
        "schema_version": 1,
        "candidate_sha": request["candidate_sha"],
        "status": status,
        "summary": (
            "Complete unittest suite and pre-commit checks passed"
            if passed
            else "Repository validation failed"
        ),
        "checks": [
            {
                "name": "repository-validation",
                "status": status,
                "log_path": "repository-validation.log",
            }
        ],
    }
    (evidence / "result.json").write_text(
        json.dumps(result, sort_keys=True) + "\n", encoding="utf-8"
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
