"""Docker-backed NX-AI-01 receiver isolation with a read-only root filesystem."""
from __future__ import annotations

import json
import os
import pwd
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from nx_ai_lab import _write_json, validate_predictions, validate_receiver_packet


def _chown(path: Path, uid: int, gid: int) -> None:
    if os.geteuid() == 0:
        os.chown(path, uid, gid)
        return
    sudo = shutil.which("sudo")
    if not sudo:
        raise RuntimeError("sudo is required to transfer receiver output ownership")
    result = subprocess.run(
        [sudo, "-n", "chown", f"{uid}:{gid}", str(path)],
        capture_output=True, text=True, timeout=5,
    )
    if result.returncode:
        raise RuntimeError("could not change receiver workspace ownership")


def run_isolated_receiver(
    packet: dict[str, Any], probe_private_path: str | None = None,
    algorithm: str = "rule",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run fixed receiver code in a networkless, read-only-root container; fail closed."""
    validate_receiver_packet(packet)
    if algorithm not in {"rule", "intersection"}:
        raise ValueError("unknown receiver algorithm")

    docker = shutil.which("docker")
    if not docker:
        raise RuntimeError("Docker CLI is required; refusing an unsafe process-only fallback")
    image = os.environ.get("NEURALEX_RECEIVER_IMAGE", "neuralex-nx-ai-receiver:local")
    image_check = subprocess.run(
        [docker, "image", "inspect", "--format", "{{.Id}}", image],
        capture_output=True, text=True, timeout=10,
    )
    if image_check.returncode:
        raise RuntimeError(
            f"receiver image {image!r} is unavailable; build it with "
            "'docker build -f tools/Dockerfile.nx-ai-receiver -t neuralex-nx-ai-receiver:local .'"
        )

    nobody = pwd.getpwnam("nobody")
    sandbox = Path(tempfile.mkdtemp(prefix="nx-ai-container-"))
    os.chmod(sandbox, 0o700)
    input_dir = sandbox / "input"
    output_dir = sandbox / "output"
    input_dir.mkdir(mode=0o700)
    output_dir.mkdir(mode=0o700)
    packet_path = input_dir / "receiver-packet.json"
    output_path = output_dir / "predictions.json"

    try:
        _write_json(packet_path, packet, private=False)
        os.chmod(packet_path, 0o444)
        os.chmod(input_dir, 0o555)
        _chown(output_dir, nobody.pw_uid, nobody.pw_gid)
        os.chmod(output_dir, 0o700)

        command = [
            docker, "run", "--rm",
            "--network", "none",
            "--read-only",
            "--user", f"{nobody.pw_uid}:{nobody.pw_gid}",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--pids-limit=16",
            "--memory=536870912",
            "--cpus=1",
            "--ulimit", "fsize=1048576:1048576",
            "--ulimit", "nofile=64:64",
            "--ulimit", "core=0:0",
            "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777",
            "--mount", f"type=bind,source={input_dir},target=/input,readonly",
            "--mount", f"type=bind,source={output_dir},target=/output,rw",
            "--workdir", "/opt/nx",
            "--env", "HOME=/tmp",
            "--env", "TMPDIR=/tmp",
            "--log-driver=none",
            image,
            "/input/receiver-packet.json",
            "/output/predictions.json",
            algorithm,
        ]
        if probe_private_path is not None:
            command.extend(["--probe-private-path", str(probe_private_path)])
        completed = subprocess.run(
            command, cwd=sandbox, env={"PATH": "/usr/bin:/bin"},
            capture_output=True, text=True, timeout=45,
        )
        if completed.returncode:
            detail = (completed.stderr or completed.stdout or "no diagnostic")[-1200:]
            raise RuntimeError(f"isolated container receiver failed closed: {detail}")

        # The container's only writable host mount is output_dir. Reclaim it before reading.
        _chown(output_dir, os.getuid(), os.getgid())
        os.chmod(output_dir, 0o700)
        if not output_path.is_file() or output_path.is_symlink():
            raise RuntimeError("container receiver did not create a regular output file")
        if output_path.stat().st_size > 1_000_000:
            raise RuntimeError("container receiver output exceeds the 1 MB limit")
        result = json.loads(output_path.read_text(encoding="utf-8"))
        required = {"predictions", "receiver_uid", "receiver_gid", "private_probe_readable", "decoder_name"}
        if not isinstance(result, dict) or set(result) != required:
            raise RuntimeError("container receiver output contains unexpected fields")
        if result["decoder_name"] != algorithm:
            raise RuntimeError("container receiver reported an unexpected decoder identity")
        if result["receiver_uid"] != nobody.pw_uid or result["receiver_gid"] != nobody.pw_gid:
            raise RuntimeError("container receiver did not run as the expected unprivileged identity")
        if probe_private_path is not None and result["private_probe_readable"] is not False:
            raise RuntimeError("container receiver could read a sender-private sentinel")
        predictions = result["predictions"]
        try:
            validate_predictions(predictions, packet)
        except (TypeError, ValueError, KeyError) as exc:
            raise RuntimeError(f"container receiver prediction contract failed: {exc}") from exc

        metadata = {
            "isolation": "Docker container with network disabled and read-only root filesystem",
            "decoder": algorithm,
            "image": image,
            "image_id": image_check.stdout.strip(),
            "receiver_uid": result["receiver_uid"],
            "receiver_gid": result["receiver_gid"],
            "network": "none",
            "filesystem": {
                "root": "read-only",
                "input": "separate read-only bind mount",
                "output": "separate writable bind mount",
                "temporary": "private 16 MB noexec/nosuid/nodev tmpfs",
            },
            "resource_limits": {
                "memory_bytes": 536870912,
                "cpu_cores": 1,
                "processes": 16,
                "file_size_bytes": 1048576,
                "open_files": 64,
                "core_dumps": 0,
            },
            "capabilities": "all dropped; no-new-privileges",
            "private_path_probe": (
                "blocked" if probe_private_path is not None and result["private_probe_readable"] is False
                else "not requested"
            ),
            "limitations": [
                "Container isolation shares the host kernel and Docker daemon; it is not a virtual machine.",
                "The host and Docker daemon remain trusted components.",
                "The image build base tag must be recorded and reviewed for reproducibility.",
                "This harness is intended for fixed synthetic code, not arbitrary hostile workloads.",
            ],
        }
        return predictions, metadata
    finally:
        try:
            _chown(output_dir, os.getuid(), os.getgid())
            os.chmod(output_dir, 0o700)
        except (OSError, RuntimeError):
            pass
        shutil.rmtree(sandbox, ignore_errors=True)
