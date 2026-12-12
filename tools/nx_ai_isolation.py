"""Linux isolation wrapper for the offline NX-AI-01 receiver."""
from __future__ import annotations

import grp
import json
import os
import pwd
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from nx_ai_lab import _write_json


def run_isolated_receiver(
    packet: dict[str, Any], probe_private_path: str | None = None,
    algorithm: str = "rule",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run the receiver as nobody inside a fresh network namespace; fail closed."""
    if algorithm not in {"rule", "intersection"}:
        raise ValueError("unknown receiver algorithm")
    if sys.platform != "linux":
        raise RuntimeError("NX-AI-01 requires Linux isolation; refusing unsafe fallback")
    sudo, unshare, setpriv, env_cmd, prlimit = (
        shutil.which("sudo"), shutil.which("unshare"),
        shutil.which("setpriv"), shutil.which("env"), shutil.which("prlimit"),
    )
    if not all((sudo, unshare, setpriv, env_cmd, prlimit)):
        raise RuntimeError("required isolation tools missing: sudo, unshare, setpriv, env, prlimit")
    check = subprocess.run([sudo, "-n", "true"], capture_output=True, text=True, timeout=5)
    if check.returncode:
        raise RuntimeError("passwordless sudo is required for receiver isolation")

    nobody = pwd.getpwnam("nobody")
    try:
        nobody_gid = grp.getgrnam("nogroup").gr_gid
    except KeyError:
        nobody_gid = nobody.pw_gid

    sandbox = Path(tempfile.mkdtemp(prefix="nx-ai-receiver-"))
    os.chmod(sandbox, 0o711)
    receiver_dir = sandbox / "receiver"
    receiver_dir.mkdir(mode=0o700)
    packet_path = receiver_dir / "receiver-packet.json"
    output_path = receiver_dir / "predictions.json"
    try:
        # Copy only the worker and baseline module into the receiver's private
        # directory. The unprivileged process does not need access to the checkout.
        worker = receiver_dir / "nx_ai_receiver_worker.py"
        lab_module = receiver_dir / "nx_ai_lab.py"
        shutil.copyfile(Path(__file__).with_name("nx_ai_receiver_worker.py"), worker)
        shutil.copyfile(Path(__file__).with_name("nx_ai_lab.py"), lab_module)
        _write_json(packet_path, packet, private=False)
        for read_only_file in (worker, lab_module, packet_path):
            os.chmod(read_only_file, 0o444)
        chown = subprocess.run(
            [sudo, "-n", "chown", "-R", f"{nobody.pw_uid}:{nobody_gid}", str(receiver_dir)],
            capture_output=True, text=True, timeout=5,
        )
        if chown.returncode:
            raise RuntimeError("could not assign receiver-only files to nobody")
        command = [
            sudo, "-n", prlimit,
            "--cpu=10", "--as=1073741824", "--nproc=16",
            "--fsize=1048576", "--nofile=64", "--core=0", "--",
            unshare, "--net", "--",
            setpriv, f"--reuid={nobody.pw_uid}", f"--regid={nobody_gid}",
            "--clear-groups", "--",
            env_cmd, "-i", "PATH=/usr/bin:/bin", f"HOME={receiver_dir}",
            f"TMPDIR={receiver_dir}",
            sys.executable, "-I", "-S", str(worker), str(packet_path), str(output_path), algorithm,
        ]
        if probe_private_path is not None:
            command.extend(["--probe-private-path", str(probe_private_path)])
        completed = subprocess.run(
            command, cwd=sandbox, env={"PATH": "/usr/bin:/bin"},
            capture_output=True, text=True, timeout=30,
        )
        if completed.returncode:
            detail = (completed.stderr or completed.stdout or "no diagnostic")[-1200:]
            raise RuntimeError(f"isolated receiver failed closed: {detail}")

        restore = subprocess.run(
            [sudo, "-n", "chown", "-R", f"{os.getuid()}:{os.getgid()}", str(sandbox)],
            capture_output=True, text=True, timeout=5,
        )
        if restore.returncode:
            raise RuntimeError("could not reclaim receiver output")
        os.chmod(receiver_dir, 0o700)
        if not output_path.is_file() or output_path.is_symlink():
            raise RuntimeError("receiver did not create a regular output file")
        if output_path.stat().st_size > 1_000_000:
            raise RuntimeError("receiver output exceeds the 1 MB limit")
        result = json.loads(output_path.read_text(encoding="utf-8"))
        required = {"predictions", "receiver_uid", "receiver_gid", "private_probe_readable", "decoder_name"}
        if not isinstance(result, dict) or set(result) != required:
            raise RuntimeError("receiver output contains unexpected fields")
        if result["decoder_name"] != algorithm:
            raise RuntimeError("receiver reported an unexpected decoder identity")
        predictions = result["predictions"]
        expected_ids = {row["trial_id"] for row in packet["held_out_signals"]}
        if not isinstance(predictions, list) or len(predictions) != len(expected_ids):
            raise RuntimeError("receiver returned an invalid prediction count")
        if {row.get("trial_id") for row in predictions} != expected_ids:
            raise RuntimeError("receiver prediction IDs do not match the packet")
        for row in predictions:
            if set(row) != {"trial_id", "prediction", "confidence", "abstained"}:
                raise RuntimeError("receiver prediction contains unexpected fields")
        if result["receiver_uid"] != nobody.pw_uid:
            raise RuntimeError("receiver did not run as the expected unprivileged UID")
        if probe_private_path is not None and result["private_probe_readable"] is not False:
            raise RuntimeError("receiver could read a sender-private sentinel")
        metadata = {
            "isolation": "Linux network namespace + unprivileged UID",
            "decoder": algorithm,
            "receiver_uid": result["receiver_uid"],
            "receiver_gid": result["receiver_gid"],
            "network_namespace": "created with unshare --net",
            "resource_limits": {
                "cpu_seconds": 10,
                "address_space_bytes": 1073741824,
                "processes_per_uid": 16,
                "file_size_bytes": 1048576,
                "open_files": 64,
                "core_dumps": 0,
            },
            "temporary_directory": "receiver workspace (TMPDIR)",
            "private_path_probe": (
                "blocked" if probe_private_path is not None and result["private_probe_readable"] is False
                else "not requested"
            ),
            "limitations": [
                "Not a full container or mount namespace.",
                "Other world-readable host files and repository source remain readable.",
                "Requires correctly configured Linux sudo, unshare, and setpriv.",
            ],
        }
        return predictions, metadata
    finally:
        subprocess.run(
            [sudo, "-n", "chown", "-R", f"{os.getuid()}:{os.getgid()}", str(sandbox)],
            capture_output=True, text=True, timeout=5,
        )
        try:
            os.chmod(receiver_dir, 0o700)
        except OSError:
            pass
        shutil.rmtree(sandbox, ignore_errors=True)
