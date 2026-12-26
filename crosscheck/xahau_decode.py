#!/usr/bin/env python3
"""Cross-check for Batch D.1: Xahau profile decoding.

The corpus is the seven captured court SetHook transactions in
`crosscheck/fixtures-xahau/` (provenance in that directory's
PROVENANCE.md): real validated blobs from Xahau testnet. No
Python Xahau codec oracle stands pinned for this surface, so the
oracle is the pinned Xahau definitions themselves plus the
captured bytes: under the Xahau profile each blob must decode as
TransactionType SetHook (code 22) with its Hooks array, Hook
objects, and CreateCode, and must re-encode byte-identical to
the captured blob. Under the XRPL profile each blob must refuse
whole: code 22 stands unassigned in the XRPL definitions, so the
refusal comes from the profile, not from a blocklist.

Per blob the script counts six Xahau checks (decode, SetHook
type line, Hooks array, Hook object, CreateCode, byte-identical
re-encode) and one XRPL refusal. HookParameters, HookOn, and
HookNamespace lines are reported per blob where present; they
are evidence, not counted checks, because presence varies by
install.

Usage: python3 xahau_decode.py [path-to-driver-binary]
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DRIVER = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "driver-bin")
FIXTURES = os.path.join(HERE, "fixtures-xahau")


def blood_decode_p(profile, blob_hex):
    out = subprocess.run([DRIVER, "decode-p", profile, blob_hex],
                         capture_output=True, text=True, check=True)
    lines = out.stdout.strip().splitlines()
    if lines == ["REFUSED"]:
        return None, None
    reenc = None
    if lines and lines[-1].startswith("REENC "):
        reenc = lines[-1][len("REENC "):]
        lines = lines[:-1]
    return lines, reenc


def main():
    paths = sorted(glob.glob(os.path.join(FIXTURES, "*.hex")))
    agree = 0
    total = 0
    refused = 0
    failures = []

    def check(case, field, ok):
        nonlocal agree, total
        total += 1
        if ok:
            agree += 1
        else:
            failures.append(f"{case} {field}")

    for path in paths:
        name = os.path.basename(path)[:-4]
        with open(path) as fh:
            blob = fh.read().strip().lower()
        lines, reenc = blood_decode_p("xahau", blob)
        check(name, "DECODE", lines is not None)
        if lines is None:
            continue
        check(name, "TXTYPE",
              "TransactionType UInt16 SetHook" in lines)
        check(name, "HOOKS",
              any(l.startswith("Hooks STArray ARRAY") for l in lines))
        check(name, "HOOK",
              any(".Hook STObject OBJECT" in l for l in lines))
        check(name, "CREATECODE",
              any(l.split(" ")[0].endswith("CreateCode") for l in lines))
        check(name, "REENC", reenc == blob)
        present = [fam for fam in ("HookParameters", "HookOn",
                                   "HookNamespace")
                   if any(l.split(" ")[0].split(".")[-1] == fam
                          for l in lines)]
        fams = ", ".join(present) if present else \
            "none of HookParameters/HookOn/HookNamespace"
        print(f"{name}: {len(lines)} lines; families present: {fams}")
        xrpl_lines, _ = blood_decode_p("xrpl", blob)
        if xrpl_lines is None:
            refused += 1
        else:
            failures.append(f"{name} XRPL-REFUSAL: decoded under XRPL")

    for f in failures:
        print("MISMATCH", f)
    print(f"xahau decode cross-check: {agree}/{total} checks agree "
          f"across {len(paths)} captured SetHook blobs "
          f"(Xahau profile == captured bytes)")
    print(f"xrpl profile refusals: {refused}/{len(paths)} SetHook "
          f"blobs refused whole (code 22 unassigned on XRPL)")
    return 0 if agree == total and refused == len(paths) else 1


if __name__ == "__main__":
    sys.exit(main())
