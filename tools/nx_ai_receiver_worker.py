"""Unprivileged NX-AI-01 receiver worker; launched only by nx_ai_isolation."""
import json
import os
import sys
from pathlib import Path

# -I intentionally ignores ambient import paths; add only this checked-out tools dir.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nx_ai_lab import RuleBasedBaselineReceiver, _write_json


def main() -> None:
    if len(sys.argv) not in (3, 5):
        raise SystemExit("usage: worker PACKET OUTPUT [--probe-private-path PATH]")
    packet_path, output_path = sys.argv[1:3]
    probe = None
    if len(sys.argv) == 5:
        if sys.argv[3] != "--probe-private-path":
            raise SystemExit("invalid probe argument")
        probe = sys.argv[4]
    os.umask(0o022)
    packet = json.loads(Path(packet_path).read_text(encoding="utf-8"))
    predictions = RuleBasedBaselineReceiver().predict(packet)
    private_probe_readable = None
    if probe is not None:
        try:
            Path(probe).read_text(encoding="utf-8")
            private_probe_readable = True
        except (PermissionError, FileNotFoundError):
            private_probe_readable = False
    result = {
        "predictions": predictions,
        "receiver_uid": os.getuid(),
        "receiver_gid": os.getgid(),
        "private_probe_readable": private_probe_readable,
    }
    _write_json(Path(output_path), result, private=False)


if __name__ == "__main__":
    main()
