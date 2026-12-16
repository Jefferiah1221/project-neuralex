"""Bundle a desktop release on a Mac, or make just the local HTML file anywhere."""
import argparse
import base64
import hashlib
import gzip
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
NAME = "Market Mind Bot"
ART = ROOT / "desktop-assets"


def data_uri(path, mime):
    data = base64.b64encode((WEB / path).read_bytes()).decode()
    return f"data:{mime};base64,{data}"


def standalone(destination, binaries):
    doc = (WEB / "index.html").read_text(encoding="utf-8")

    def inline_css(match):
        css = (WEB / match[1]).read_text(encoding="utf-8")
        css = css.replace("assets/dm-sans.woff2", data_uri("assets/dm-sans.woff2", "font/woff2"))
        return f"<style>\n{css}</style>"

    def inline_js(match):
        js = (WEB / match[1]).read_text(encoding="utf-8")
        if "</script" in js.lower():
            raise ValueError("Unexpected closing script tag")
        return f"<script>\n{js}</script>"

    doc = re.sub(r'<link rel="stylesheet" href="([^"]+)">', inline_css, doc)
    doc = re.sub(r'<script src="([^"]+)"></script>', inline_js, doc)
    doc = doc.replace("assets/mark.svg", data_uri("assets/mark.svg", "image/svg+xml"))
    credits = (WEB / "THIRD-PARTY.txt").read_text(encoding="utf-8")
    runtime = (binaries / "wasm_exec.js").read_text(encoding="utf-8")
    module = base64.b64encode(gzip.compress((binaries / "bot.wasm").read_bytes(), mtime=0)).decode("ascii")
    if "</script" in runtime.lower():
        raise ValueError("Unexpected runtime script tag")
    engine = f'<script>\n{runtime}\n</script><script type="text/plain" id="bot-module">{module}</script>'
    doc = doc.replace("<body>", "<body>" + engine)
    credits += "\nGo runtime and standard library\n" + (binaries / "Go-LICENSE.txt").read_text()
    doc = doc.replace("</body>", '<script type="text/plain" id="third-party-licenses">\n'+credits+'</script>\n</body>')
    if "<script src=" in doc or 'rel="stylesheet"' in doc:
        raise RuntimeError("Missing inline resource")
    destination.write_text(doc, encoding="utf-8")


def run(*args):
    subprocess.run([str(arg) for arg in args], check=True)


def mac_app(binaries, dest):
    app = dest / (NAME + ".app")
    contents = app / "Contents"
    exe, resources = contents / "MacOS", contents / "Resources"
    exe.mkdir(parents=True)
    resources.mkdir()
    run("/usr/bin/lipo", "-create", binaries / "MarketMind-arm64", binaries / "MarketMind-amd64",
        "-output", exe / "MarketMind")
    (exe / "MarketMind").chmod(0o755)
    shutil.copyfile(ART / "MarketMind.icns", resources / "MarketMind.icns")
    info = {
        "CFBundleName": NAME, "CFBundleDisplayName": NAME,
        "CFBundleExecutable": "MarketMind", "CFBundleIdentifier": "local.marketmind.bot",
        "CFBundleIconFile": "MarketMind.icns", "CFBundlePackageType": "APPL",
        "CFBundleInfoDictionaryVersion": "6.0", "CFBundleShortVersionString": "2.0",
        "CFBundleVersion": "2", "LSUIElement": True, "NSHighResolutionCapable": True
    }
    (contents / "Info.plist").write_bytes(plistlib.dumps(info))
    run("/usr/bin/codesign", "--force", "--sign", "-", "--timestamp=none", app)
    run("/usr/bin/codesign", "--verify", "--strict", "--verbose=2", app)
    return app


def archive(dest, files):
    with zipfile.ZipFile(dest, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=8) as z:
        for src, member in files:
            z.write(src, member)
    with zipfile.ZipFile(dest, "r") as z:
        assert z.testzip() is None


def help_text(platform, first_line):
    return f"""{NAME} for {platform}

{first_line}
The app opens a browser tab on this computer. No setup or login is required.
Open Trading bot and click Start bot to run the sample. The bot starts with its
own paper cash. The Portfolio tab is a separate manual account. Choose an
on-device strategy to run without a sign-in. Optional connected sources are
identified before you start. The desktop bot keeps working if you close the tab.
Use Pause bot to freeze a run. Choose End run after pausing to close a position
at the next eligible close. Settings, then Quit Market Mind stops the app.

All orders are simulated. There is no brokerage connection. Demo prices are
invented. The live choices require internet access. Keep the laptop awake.
The .pine file is a visual reference for the 5/20 rule. See Guide.md for details.
Use Export run to save the bot ledger. Backup and restore covers manual accounts.

This is a local test build without publisher verification. If the operating
system blocks it, open Market-Mind-Offline.html in this folder instead.
The offline file replays in an open browser tab and saves in browser storage.
To transfer a manual account use Backup and restore. Keep backups private.
"""


def bundle(binaries, dest):
    app = mac_app(binaries, dest)
    readme = dest / "Start here.txt"
    readme.write_text(help_text("Mac", "Unzip the archive. Double-click Market Mind Bot.app."), encoding="utf-8")
    pine = dest / "Market-Mind-5-20.pine"
    source = (WEB / "pine.js").read_text(encoding="utf-8")
    script = re.search(r"const pineOverlay=`([^`]+)`;", source)
    if not script or not script[1].startswith("//@version=6"):
        raise ValueError("Pine overlay missing")
    pine.write_text(script[1], encoding="utf-8")
    extras = [(readme, readme.name), (pine, pine.name), (ROOT / "README.md", "Guide.md"), (WEB / "THIRD-PARTY.txt", "Credits.txt"),
              (dest / "Market-Mind-Offline.html", "Market-Mind-Offline.html"),
              (binaries / "Go-LICENSE.txt", "Go-LICENSE.txt")]
    archive(dest / "Market-Mind-Mac.zip",
            [(f, f.relative_to(dest).as_posix()) for f in sorted(app.rglob("*")) if f.is_file()] + extras)
    for arch, binary in [("x64", "MarketMind.exe"), ("ARM64", "MarketMind-arm64.exe")]:
        readme.write_text(help_text("Windows " + arch,
            "Choose Extract All. In the extracted folder, double-click Market Mind Bot.exe."),
            newline="\r\n", encoding="utf-8-sig")
        archive(dest / f"Market-Mind-Windows-{arch}.zip",
                [(binaries / binary, NAME + ".exe")] + extras)
    readme.unlink()


def checksums(dest):
    files = sorted(f for f in dest.iterdir() if f.suffix in (".html", ".zip", ".pine"))
    checks = [f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in files]
    (dest / "SHA256SUMS.txt").write_text("".join(checks),encoding="utf-8")


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("destination", type=Path)
    cli.add_argument("--binaries", type=Path, required=True, help="Directory returned by scripts/build.sh")
    cli.add_argument("--offline-only", action="store_true")
    args = cli.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if any(dest.iterdir()):
        cli.error("Use an empty destination.")
    standalone(dest / "Market-Mind-Offline.html", args.binaries.resolve())
    if not args.offline_only:
        bundle(args.binaries.resolve(), dest)
    checksums(dest)


if __name__ == "__main__":
    main()
