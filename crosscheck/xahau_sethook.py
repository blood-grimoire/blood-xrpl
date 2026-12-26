#!/usr/bin/env python3
"""The SetHook evidence package for Batch D.2: SH-01..SH-20.

Design: recon section 5. Each case names its expected result
before the run, in the CASES table below and in this header.
Agreement is counted per case; a case passes when every one of
its checks agrees. Fixture sources per case:

- Court blobs: the seven captured Xahau testnet SetHook
  transactions in fixtures-xahau/ (provenance there).
- Constructed variants: judged against xahau-py 3.0.0 inside
  its valid surface (SetHook is in it, code 22 in both
  sources), or against the reference encoder in xahau_ref.py
  (pinned definitions, own implementation) where a case needs
  a shape xahau-py's codec will not build (wrong-length hash,
  oversized code). The pinned xahau.js fixture corpus carries
  no SetHook fixture (see fixtures-xahau-js/PROVENANCE.md), so
  no case rests on it; Remit and UNLReport in
  xahau_prepare.py do.
- Refusal cases: constructed locally, judged against the
  definitions and the package's named stage-2 SetHook rules.

Size boundaries, named before construction (SH-13/SH-14):
- CreateCode: 65,535 bytes. Source: the Xahau Hooks
  documentation, CreateCode field page (docs.xahau.tools,
  read 2026-12-26): maxHookWasmSize() returns 0xFFFF
  (65,535 bytes), checked in preflight for every Hook entry
  carrying CreateCode; a larger blob is temMALFORMED.
- Hooks array: 10 entries. Source: the Xahau documentation
  of Hook chains (xahau.network, Chaining; rshooks book,
  Hook Chains): a SetHook transaction's Hooks array holds at
  most 10 entries, chain positions 0..9.
- SH-14's total-transaction boundary is the largest total
  constructible under those two documented caps together:
  10 Hook entries each carrying a 65,535-byte CreateCode.
  No separate documented total-transaction byte cap stands
  in the sources read; the package names the composed
  boundary under its true name rather than inventing one.
  One past the boundary stands in two forms: an eleventh
  Hook entry, and a 65,536-byte CreateCode inside a
  ten-entry array.

Serialization evidence only. A correctly serialized SetHook
transaction does NOT establish that its Hook code is safe to
deploy (SOL section 8.2). This package makes no Hook safety
claim, anywhere.

Usage: PYTHONPATH=~/workspace/tools/xahau-venv/lib/python3.12/site-packages \
       python3 xahau_sethook.py [path-to-driver-binary]
"""
import subprocess
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path
            if os.path.abspath(p or ".") != HERE]
import importlib.util
_spec = importlib.util.spec_from_file_location(
    "xahau_ref", os.path.join(HERE, "xahau_ref.py"))
xahau_ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(xahau_ref)
import glob
import json

DRIVER = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "driver-bin")

from xahau.core import binarycodec as xcodec
from xahau.core import addresscodec

ACCT_ID = bytes.fromhex("A8683DC013F856ACCDD629E0730E9FBB707D0D1B")
DEST_ID = bytes.fromhex("629CCC144AC8464561F11D8870A57DC376A0D191")
ACCT = addresscodec.encode_classic_address(ACCT_ID)
DEST = addresscodec.encode_classic_address(DEST_ID)
NS = "AB" * 32
HASH = "0DEB58950D262747756051A6A7999FF236D5A4D176CF3AFDB34ADCD3C1BA58DA"
CODE = "0061736d0100000001130360027f7f017f60037f7f7e017e"

results = {}


def run(args):
    out = subprocess.run([DRIVER] + args, capture_output=True, text=True)
    return out.stdout.strip()


def blob_of(lines):
    for line in lines.splitlines():
        if line.startswith("BLOB "):
            return line[5:].upper()
    return None


def case(case_id, label, checks):
    ok = all(checks)
    results[case_id] = (label, ok, len(checks))
    print(f"{case_id} {'PASS' if ok else 'FAIL'}  {label} "
          f"({sum(checks)}/{len(checks)} checks)")


def _validate(profile, blob):
    if len(blob) > 100000:
        # Too large for the command line: ride a scratch file.
        import tempfile
        with tempfile.NamedTemporaryFile(
                "w", suffix=".hex", delete=False) as fh:
            fh.write(blob)
            path = fh.name
        try:
            return run(["validate-pf", profile, path])
        finally:
            os.unlink(path)
    return run(["validate-p", profile, blob])


def valid_p(profile, blob):
    return blob_of(_validate(profile, blob))


def refused_p(profile, blob):
    return _validate(profile, blob).splitlines()[-1] == "REFUSED"


def sethook(hooks, **extra):
    tx = {"TransactionType": "SetHook", "Account": ACCT, "Fee": "10",
          "Sequence": 7, "SigningPubKey": "", "Hooks": hooks}
    tx.update(extra)
    return tx


def hook(**fields):
    return {"Hook": fields}


court = {}
for path in sorted(glob.glob(os.path.join(HERE, "fixtures-xahau", "*.hex"))):
    court[os.path.basename(path)[:-4]] = open(path).read().strip().upper()

# SH-01: one Hook object, full field set — court S3 and S4.
case("SH-01", "one Hook object, full field set [court S3+S4 blobs]",
     [valid_p("xahau", court["s3-install"]) == court["s3-install"],
      valid_p("xahau", court["s4-install"]) == court["s4-install"]])

# SH-02: nested HookParameters, several pairs — xahau-py.
tx = sethook([hook(HookApiVersion=0, HookNamespace=NS, CreateCode=CODE,
                   HookOn="FF" * 32,
                   HookParameters=[
                       {"HookParameter": {"HookParameterName": "4b455931",
                                          "HookParameterValue": "01"}},
                       {"HookParameter": {"HookParameterName": "4b455932",
                                          "HookParameterValue": "0203"}},
                       {"HookParameter": {"HookParameterName": "4b455933",
                                          "HookParameterValue": ""}}])])
blob = xcodec.encode(tx)
case("SH-02", "nested HookParameters, several pairs [xahau-py]",
     [valid_p("xahau", blob) == blob])

# SH-03: HookParameters order preserved byte for byte — the
# parameter names stand in non-sorted order in the oracle blob;
# Blood's re-serialization must reproduce that order exactly.
tx = sethook([hook(HookApiVersion=0, HookNamespace=NS, CreateCode=CODE,
                   HookParameters=[
                       {"HookParameter": {"HookParameterName": "5a5a",
                                          "HookParameterValue": "01"}},
                       {"HookParameter": {"HookParameterName": "4141",
                                          "HookParameterValue": "02"}},
                       {"HookParameter": {"HookParameterName": "4d4d",
                                          "HookParameterValue": "03"}}])])
blob = xcodec.encode(tx)
case("SH-03", "HookParameters order preserved byte for byte [xahau-py]",
     [valid_p("xahau", blob) == blob])

# SH-04: several Hook objects, order preserved — xahau-py.
tx = sethook([
    hook(HookApiVersion=0, HookNamespace=NS, CreateCode=CODE),
    hook(HookHash=HASH),
    hook(HookApiVersion=0, HookNamespace="CD" * 32, CreateCode="00"),
])
blob = xcodec.encode(tx)
case("SH-04", "several Hook objects, order preserved [xahau-py]",
     [valid_p("xahau", blob) == blob])

# SH-05: CreateCode form — the remaining five court blobs.
names = ["ribcage-install", "ribcage-killswitch", "pulse-install",
         "transfusion-install", "bloodbank-install"]
case("SH-05", "CreateCode form, code as a Blob field [5 court blobs]",
     [valid_p("xahau", court[n]) == court[n] for n in names])

# SH-06: HookHash reference form, no CreateCode — xahau-py.
tx = sethook([hook(HookHash=HASH)])
blob = xcodec.encode(tx)
case("SH-06", "HookHash reference form, no CreateCode [xahau-py]",
     [valid_p("xahau", blob) == blob])

# SH-07: HookOn omitted against HookOn at all zeros — both
# serialize; the omitted form is the shorter blob. Constructed
# pair judged by xahau-py; the court blobs' own HookOn
# presence stands recorded in xahau_decode.py's evidence.
tx_omit = sethook([hook(HookApiVersion=0, HookNamespace=NS,
                        CreateCode=CODE)])
tx_zero = sethook([hook(HookApiVersion=0, HookNamespace=NS,
                        CreateCode=CODE, HookOn="00" * 32)])
b_omit, b_zero = xcodec.encode(tx_omit), xcodec.encode(tx_zero)
case("SH-07", "HookOn omitted vs HookOn all zeros [xahau-py + court]",
     [valid_p("xahau", b_omit) == b_omit,
      valid_p("xahau", b_zero) == b_zero,
      len(b_omit) < len(b_zero)])

# SH-08: HookNamespace omitted against an explicit namespace.
tx_omit = sethook([hook(HookApiVersion=0, CreateCode=CODE)])
tx_ns = sethook([hook(HookApiVersion=0, HookNamespace=NS,
                      CreateCode=CODE)])
b_omit, b_ns = xcodec.encode(tx_omit), xcodec.encode(tx_ns)
case("SH-08", "HookNamespace omitted vs explicit [xahau-py + court]",
     [valid_p("xahau", b_omit) == b_omit,
      valid_p("xahau", b_ns) == b_ns,
      len(b_omit) < len(b_ns)])

# SH-09: both CreateCode and HookHash — refusal.
tx = sethook([hook(HookApiVersion=0, HookNamespace=NS, CreateCode=CODE,
                   HookHash=HASH)])
case("SH-09", "both CreateCode and HookHash, refusal [definitions]",
     [refused_p("xahau", xcodec.encode(tx))])

# SH-10: neither CreateCode nor HookHash — refusal.
tx = sethook([hook(HookApiVersion=0, HookNamespace=NS)])
case("SH-10", "neither CreateCode nor HookHash, refusal [definitions]",
     [refused_p("xahau", xcodec.encode(tx))])

# SH-11: HookHash at a wrong length (31 bytes) — refusal.
# Built by the reference encoder; xahau-py's codec will not
# build a wrong-length Hash256.
tx = sethook([hook(HookHash="AB" * 31)])
case("SH-11", "HookHash at 31 bytes, refusal [definitions]",
     [refused_p("xahau", xahau_ref.encode_tx(tx))])

# SH-12: an unknown HookApiVersion value (1) — refusal. The
# one known value in the pinned definitions era is 0.
tx = sethook([hook(HookApiVersion=1, HookNamespace=NS, CreateCode=CODE)])
case("SH-12", "unknown HookApiVersion 1, refusal [definitions]",
     [refused_p("xahau", xcodec.encode(tx))])

# SH-13: CreateCode at the documented boundary, 65,535 bytes,
# serializes; one past it, 65,536 bytes, refuses.
big = "00" * 65535
tx = sethook([hook(HookApiVersion=0, HookNamespace=NS, CreateCode=big)])
blob = xahau_ref.encode_tx(tx)
over = sethook([hook(HookApiVersion=0, HookNamespace=NS,
                     CreateCode="00" * 65536)])
case("SH-13", "CreateCode at 65535 bytes; 65536 refuses "
              "[reference encoder + definitions]",
     [valid_p("xahau", blob) == blob,
      refused_p("xahau", xahau_ref.encode_tx(over))])

# SH-14: the largest constructible total under the two
# documented caps (10 Hooks x 65,535-byte CreateCode)
# serializes; an eleventh Hook refuses.
tx = sethook([hook(HookApiVersion=0, HookNamespace=NS, CreateCode=big)
              for _ in range(10)])
blob = xahau_ref.encode_tx(tx)
tx11 = sethook([hook(HookApiVersion=0, HookNamespace=NS, CreateCode="00")
                 for _ in range(11)])
case("SH-14", "total at composed boundary (10 x 65535); 11 Hooks "
              "refuses [reference encoder + definitions]",
     [valid_p("xahau", blob) == blob,
      refused_p("xahau", xahau_ref.encode_tx(tx11))])

# SH-15: signing fields from the Xahau profile flags — every
# Hook-family field is a signing field, and a SetHook signing
# payload from Blood equals xahau-py's encode_for_signing.
hook_fields = ["Hooks", "Hook", "CreateCode", "HookHash", "HookOn",
               "HookNamespace", "HookApiVersion", "HookParameters",
               "HookParameter", "HookParameterName",
               "HookParameterValue", "HookGrants", "HookGrant"]
flags = []
for name in hook_fields:
    line = run(["signflag", "xahau", name])
    flags.append(line == "SIGNING 1")
tx = sethook([hook(HookApiVersion=0, HookNamespace=NS, CreateCode=CODE,
                   HookOn="FF" * 32)],
             TxnSignature="AB" * 64)
blob = xcodec.encode(tx)
payload = run(["signing-p", "xahau", blob])
want_payload = xcodec.encode_for_signing(
    {k: v for k, v in tx.items() if k != "TxnSignature"})
case("SH-15", "Hook signing fields from Xahau profile flags "
              "[definitions digest check + xahau-py]",
     flags + [payload.upper() == "PAYLOAD " + want_payload])

# SH-16: emitted-transaction fields excluded from the signing
# set. The profile's generated table marks the signature
# carriers (TxnSignature, Signers, Signature, MasterSignature)
# as non-signing, and an EmittedTxn field cannot enter a
# prepared SetHook at all: stage 2 refuses it, so it can never
# reach a signing payload. (The pinned definitions flag the
# EmittedTxn field itself isSigningField true; the exclusion
# proven here is at the prepare layer, and the README says so.)
flags = []
for name in ("TxnSignature", "Signers", "Signature", "MasterSignature"):
    flags.append(run(["signflag", "xahau", name]) == "SIGNING 0")
tx = sethook([hook(HookHash=HASH)],
             EmittedTxn={"EmittedTxnID": "EF" * 32})
case("SH-16", "signature carriers non-signing; EmittedTxn field "
              "refused in a prepared SetHook [definitions digest check]",
     flags + [refused_p("xahau", xahau_ref.encode_tx(tx))])

# SH-17: a SetHook blob carrying NetworkID 21338, judged under
# the XRPL profile — refusal (decode and prepare sides).
tx = sethook([hook(HookHash=HASH)], NetworkID=21338)
blob = xcodec.encode(tx)
case("SH-17", "SetHook with NetworkID 21338 under XRPL, refusal "
              "[both profiles]",
     [refused_p("xrpl", blob),
      run(["decode-p", "xrpl", blob]) == "REFUSED"])

# SH-18: a SetHook carrying NetworkID 21337 prepared against
# the 21338 config — refusal (agreement check).
tx = sethook([hook(HookHash=HASH)], NetworkID=21337)
blob = xcodec.encode(tx)
lines = run(["fillblob", "xahau", "xahau", blob,
             "100", "12", "200000", "5000", "0"])
case("SH-18", "SetHook NetworkID 21337 vs 21338 config, refusal "
              "[profile + config]",
     [lines.splitlines()[-1] == "REFUSED"])

# SH-19: SetHook under the XRPL profile refuses by unassigned
# code 22 — construction side (decode side proven in D.1).
case("SH-19", "SetHook under XRPL refuses by unassigned code 22 "
              "[XRPL definitions]",
     [run(["bagnew", "xrpl", "SetHook"]) == "REFUSED",
      run(["txp", "xrpl", "SetHook", "Account", "acct", ACCT,
           "Fee", "drops", "10", "Sequence", "u", "7",
           "SigningPubKey", "hex", ""]).splitlines()[-1] == "REFUSED"])

# SH-20: a Grant-bearing Hook object with a HookGrant array —
# xahau-py.
tx = sethook([hook(HookHash=HASH,
                   HookGrants=[{"HookGrant": {"HookHash": "12" * 32,
                                              "Authorize": DEST}}])])
blob = xcodec.encode(tx)
case("SH-20", "Grant-bearing Hook with HookGrant array [xahau-py]",
     [valid_p("xahau", blob) == blob])

print()
total_checks = sum(c for _l, _ok, c in results.values())
passed_cases = sum(1 for _l, ok, _c in results.values() if ok)
print(f"sethook evidence package: {passed_cases}/20 cases pass, "
      f"{total_checks} checks counted per case above")
for cid, (label, ok, _c) in results.items():
    if not ok:
        print(f"FAILED {cid}: {label}")
sys.exit(0 if passed_cases == 20 else 1)
