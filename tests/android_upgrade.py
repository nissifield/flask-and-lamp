"""Exercise the release preflight with two disposable keys, generated APKs and a fake ADB."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "android/upgrade.py"
SDK = Path(os.environ["ANDROID_HOME"]).resolve()
TOOLS = SDK / "build-tools/35.0.0"
SERIAL = "FictionalDevice123"
FAKE = r'''#!/usr/bin/env python3
import json
import os
from pathlib import Path
import shutil
import sys

args = sys.argv[1:]
log = Path(os.environ["CALLS"])
with log.open("a") as stream:
    print(json.dumps(args), file=stream)
if args[:2] != ["-s", "FictionalDevice123"]:
    sys.exit(5)
args = args[2:]
mode = os.environ["MODE"]
app = os.environ["APP"]
source = "/data/app/~~PrivatePlace==/org.flaskandlamp." + app + "-PrivateInstall==/base.apk"
if mode == "offline":
    print("PrivateDeviceError", file=sys.stderr)
    sys.exit(2)
if args == ["shell", "am", "get-current-user"]:
    print("12" if mode == "switched" and "pull" in log.read_text() else "10")
elif args[:4] == ["shell", "pm", "path", "--user"] and args[5:] == ["org.flaskandlamp." + app]:
    if mode == "missing":
        sys.exit(0)
    if mode == "unexpected":
        print("package:/data/data/private-secrets/base.apk")
    else:
        print("package:" + source)
        if mode == "split":
            print("package:" + source.replace("base.apk", "split_config.apk"))
elif args[:2] == ["pull", source] and len(args) == 3:
    dest = Path(args[2])
    assert dest.parent.parent == Path(os.environ["TMPDIR"])
    assert (dest.parent.stat().st_mode & 0o077) == 0
    shutil.copyfile(os.environ["FIXTURE"], dest)
    print("PrivateTransferOK")
else:
    sys.exit(9)
'''


def exercise(work):
    # Only the SDK compiler and verifier are real. Never point this test at platform-tools.
    sdk = work / "sdk"
    (sdk / "platform-tools").mkdir(parents=True)
    (sdk / "build-tools").symlink_to(SDK / "build-tools", target_is_directory=True)
    fake = sdk / "platform-tools/adb"
    fake.write_text(FAKE)
    fake.chmod(0o700)
    stage = work / "private-stage"
    stage.mkdir()
    log = work / "calls"
    env = dict(os.environ, ANDROID_HOME=str(sdk), HOME=str(work), TMPDIR=str(stage), CALLS=str(log))
    for key in ("ADB_SERVER_SOCKET", "ANDROID_ADB_SERVER_ADDRESS"):
        env.pop(key, None)
    password = secrets.token_hex(24)
    signing = dict(env, FIXTURE_PASS=password)

    def build(*cmd):
        subprocess.run(cmd, cwd=work, env=signing, check=True, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=40)

    keys = [work / "one.p12", work / "two.p12"]
    for key in keys:
        # Same display name on purpose. A certificate digest must decide the comparison.
        build("keytool", "-genkeypair", "-keyalg", "RSA", "-validity", "1", "-alias", key.stem,
              "-dname", "CN=PrivatePublisher", "-keystore", key, "-storepass:env", "FIXTURE_PASS",
              "-keypass:env", "FIXTURE_PASS")

    def make(name, role, code, signer=0, manifest="", application="", multiple=False):
        source = work / "AndroidManifest.xml"
        source.write_text(f'''<manifest xmlns:android="http://schemas.android.com/apk/res/android"
  package="org.flaskandlamp.{role}" android:versionCode="{code}" android:versionName="private-label" {manifest}>
  <uses-sdk android:minSdkVersion="28" android:targetSdkVersion="35"/>
  <application android:label="PrivateHousehold" android:hasCode="false" {application}/>
</manifest>''')
        apk = work / ("Private-" + name + ".apk")
        unsigned = work / "Private-unsigned.apk"
        build(TOOLS / "aapt2", "link", "--manifest", source, "-o", unsigned, "-I", SDK / "platforms/android-35/android.jar")
        options = ["--ks", keys[signer], "--ks-pass", "env:FIXTURE_PASS"]
        if multiple:
            options += ["--v2-signing-enabled", "true", "--v3-signing-enabled", "false",
                        "--next-signer", "--ks", keys[1], "--ks-pass", "env:FIXTURE_PASS"]
        build(TOOLS / "apksigner", "sign", *options, "--out", apk, unsigned)
        return apk

    old = {role: make(role + "-installed", role, 9) for role in ("parent", "child")}
    new = {role: make(role + "-new", role, 10) for role in old}
    wrong_key = make("other", "parent", 11, signer=1)
    alternate = make("test-package", "parent.tailtest", 11)
    debug = make("debug", "parent", 11, application='android:debuggable="true"')
    major = make("major", "parent", 11, manifest='android:versionCodeMajor="1"')
    multiple = make("multiple", "parent", 11, multiple=True)
    lower = make("lower", "child", 7)
    broken = work / "Private-broken.apk"
    data = bytearray(new["parent"].read_bytes())
    data[52] ^= 1
    broken.write_bytes(data)
    link = work / "Private-shortcut"
    link.symlink_to(new["parent"])
    before = {apk: apk.read_bytes() for apk in work.glob("*.apk")}

    def check(*arguments, rc=1, phrase="STOP.", role="parent", mode="normal", baseline=None):
        log.write_text("")
        run = subprocess.run([sys.executable, "-B", TOOL, *arguments], cwd=work, timeout=60,
                             env=dict(env, FIXTURE=str(baseline or old[role]), MODE=mode, APP=role),
                             capture_output=True, text=True)
        output = run.stdout + run.stderr
        assert run.returncode == rc and phrase in output, (rc, phrase, output)
        assert all(s not in output for s in (SERIAL, password, str(work), "Private", "private-", "digest",
                                             "org.flaskandlamp", "Traceback", "certificate DN"))
        assert not list(stage.iterdir()), "Preflight left temporary files"
        calls = [json.loads(line)[2:] for line in log.read_text().splitlines()]
        if "--device" not in arguments:
            assert not calls
        assert all(call[0] == "pull" or call[:2] in (["shell", "am"], ["shell", "pm"]) for call in calls)
        return calls

    for role in old:
        check(role, new[role], "--installed", old[role], rc=0, phrase="Version code 9 to 10")
        calls = check(role, new[role], "--device", SERIAL, rc=0, role=role, phrase="match the device")
        assert [cmd[0] for cmd in calls] == ["shell", "shell", "pull", "shell", "shell"]
        assert calls[1] == ["shell", "pm", "path", "--user", "10", "org.flaskandlamp." + role]
        check(role, old[role], "--installed", old[role], phrase="Version code must increase")
    check("child", lower, "--installed", old["child"], phrase="Version code must increase")
    check("parent", wrong_key, "--installed", old["parent"], phrase="certificates differ")
    check("parent", new["parent"], "--installed", old["child"], phrase="package does not match")
    check("parent", new["child"], "--installed", old["parent"], phrase="package does not match")
    check("parent", alternate, "--installed", old["parent"], phrase="package does not match")
    check("parent", debug, "--installed", old["parent"], phrase="release APK")
    check("parent", major, "--installed", old["parent"], phrase="version code")
    check("parent", multiple, "--installed", old["parent"], phrase="one unambiguous")
    for invalid in (broken, work / "Private-unsigned.apk", work / "Private-missing.apk", link):
        assert not check("parent", invalid, "--device", SERIAL)
    for mode in ("missing", "split", "unexpected", "offline"):
        calls = check("parent", new["parent"], "--device", SERIAL, mode=mode)
        assert all(call[0] != "pull" for call in calls)
    check("parent", new["parent"], "--device", SERIAL, mode="switched", phrase="Android user or installed")
    check("parent", new["parent"], "--device", SERIAL, baseline=wrong_key, phrase="certificates differ")
    assert not check("parent", new["parent"], "--device", "PrivateHost:5555")
    env["ADB_SERVER_SOCKET"] = "tcp:PrivateHost:5037"
    assert not check("parent", new["parent"], "--device", SERIAL, phrase="local ADB server")
    del env["ADB_SERVER_SOCKET"]
    check("parent", new["parent"], rc=2)
    check("parent", new["parent"], "--device", SERIAL, "--installed", old["parent"], rc=2)
    check("PrivateRole", new["parent"], "--device", SERIAL, rc=2)
    assert not check("parent", new["parent"], "--device", SERIAL, "--device", SERIAL, rc=2)
    check("parent", new["parent"], "--installed", old["parent"], "--installed", old["parent"], rc=2)
    env["TMPDIR"] = str(work / "PrivateMissing")
    assert not check("parent", new["parent"], "--device", SERIAL)
    assert all(path.read_bytes() == value for path, value in before.items())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="lamp-fixtures-") as directory:
        exercise(Path(directory))
    print("Parent and child upgrade checks passed with disposable signatures and simulated device reads")
