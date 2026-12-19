# SPDX-License-Identifier: Apache-2.0
"""Run from the repository root on the native x86-64 Linux build host."""

import hashlib
from pathlib import Path
import shlex
import subprocess
import sys


def run(args, **kwargs):
    print("$", shlex.join(args), flush=True)
    result = subprocess.run(args, **kwargs)
    print("exit", result.returncode, flush=True)
    if result.returncode:
        raise SystemExit(result.returncode)
    return result


for root in (".", "../rattle"):
    if (Path(root) / ".git").exists():
        run(["git", "-C", root, "rev-parse", "HEAD"])
        run(["git", "-C", root, "status", "--short"])
    else:
        print("Record the source revision and local changes separately for", root)

cmd = ["bazel", "build", "--define", "checked=off", "--color=no", "--curses=no",
       "//check:check"]
print("$", shlex.join(cmd), flush=True)
build = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
sys.stdout.buffer.write(build.stdout)
print("\nBazel exit", build.returncode, flush=True)
if build.returncode:
    raise SystemExit(build.returncode)
if b"this verdict is conditional" in build.stdout:
    raise SystemExit("Review all printed axioms before making a native claim")

exe = Path("bazel-bin/check/check")
verdict = exe.with_suffix(".verdict")
if exe.with_suffix(".verdict.axioms").exists():
    raise SystemExit("Unexpected axiom file. Check its provenance and the current log")
run(["cmp", str(verdict), str(exe)])
run(["sha256sum", str(exe)])

cases = [b"", b"abc", bytes(range(256)), b"a" * 1_000_000]
cases.extend(bytes(range(n)) for n in (55, 56, 63, 64, 65, 119, 120))
for message in cases:
    expected = hashlib.sha256(message).hexdigest().encode("ascii") + b"\n"
    result = run([str(exe)], input=message, stdout=subprocess.PIPE, timeout=60)
    if result.stdout != expected:
        raise SystemExit(f"{len(message)} bytes gave {result.stdout!r}, expected {expected!r}")
    print(len(message), "input bytes,", repr(result.stdout))
print("All byte comparisons passed. Review the build log and source revisions.")
