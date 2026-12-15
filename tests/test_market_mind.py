"""Include the simulator in offline test discovery when its tools are available."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


APP = Path(__file__).resolve().parents[1] / "apps" / "market-mind"


class TestMarketMind(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Market Mind needs Node 20+")
    def test_browser_logic(self):
        major = subprocess.check_output(
            ["node", "-p", "process.versions.node.split('.')[0]"], cwd=APP, text=True
        )
        if int(major) < 20:
            self.skipTest("Market Mind needs Node 20+")
        tests = sorted((APP / "tests").glob("*.test.cjs"))
        self.assertTrue(tests)
        subprocess.run(["node", "--test", *tests], cwd=APP, check=True)

    @unittest.skipUnless(shutil.which("go"), "Market Mind needs Go 1.24+")
    def test_engine_and_offline_build(self):
        # Keep discovery offline even on machines with an older Go installation.
        env = dict(os.environ, GOTOOLCHAIN="local", GOPROXY="off", GOWORK="off")
        version = subprocess.check_output(
            ["go", "env", "GOVERSION"], env=env, text=True
        )
        match = re.search(r"go(\d+)\.(\d+)", version)
        if not match or tuple(map(int, match.groups())) < (1, 24):
            self.skipTest("Market Mind needs Go 1.24+")
        subprocess.run(["go", "test", ".", "./internal/..."], cwd=APP, env=env, check=True)
        with tempfile.TemporaryDirectory() as temp:
            wasm = Path(temp) / "bot.wasm"
            subprocess.run(
                ["go", "build", "-o", wasm, "./cmd/portable"],
                cwd=APP, env=dict(env, GOOS="js", GOARCH="wasm", CGO_ENABLED="0"), check=True,
            )
            with wasm.open("rb") as binary:
                self.assertEqual(binary.read(4), b"\x00asm")
