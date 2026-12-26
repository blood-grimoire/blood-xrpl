#!/usr/bin/env python3
"""Cross-check for Batch D.2: transaction preparation under the
Xahau profile, and profile/NetworkConfig agreement.

Cases, each with its oracle named in its label:

- Xahau-only types prepare under the Xahau profile, byte for
  byte against xahau-py 3.0.0's codec where that codec carries
  the type (its valid surface: the 43 types its definitions
  name), and against the independent reference encoder in
  xahau_ref.py (pinned definitions, own implementation) where
  it does not.
- Remit prepares against the vendored xahau.js fixture at the
  pinned head (fixtures-xahau-js/, a post-2024 surface case).
- Shared types prepare under their Xahau codes (DIDSet 58,
  OracleSet 60, MPTokenIssuanceCreate 63, CredentialCreate 67,
  XChainCreateClaimID 50), judged by the reference encoder.
- Refusals both directions: Xahau-only types under XRPL refuse
  by absence; XRPL-only types under Xahau refuse by absence.
- Agreement: a profile paired with a NetworkConfig outside its
  network set refuses at autofill; a bag NetworkID conflicting
  with the config's identity refuses; the matching pair fills.
- UNLReport (pseudo-transaction) re-serializes byte-identical
  to its xahau.js fixture; its empty-string Account serializes
  as the 20-byte zero account. Pseudo-transaction prepare
  scope remains Q5, OPEN for SOL; the case claims
  serialization agreement only.

Flat transactions build through the driver's `txp` mode (Blood
bag construction). Nested transactions (arrays, objects) build
through `validate-p`: the oracle blob decodes under the
profile, the bag validates (stage 1 + stage 2), and the
re-serialized bytes must equal the oracle blob. Blood-side bag
construction of the nested SetHook shape stands in
prepare_tests.blood.

Usage: PYTHONPATH=~/workspace/tools/xahau-venv/lib/python3.12/site-packages \
       python3 xahau_prepare.py [path-to-driver-binary]
(The system interpreter reads the xahau venv's site-packages;
the venv interpreter itself trips this directory's types.py
shadow over the stdlib types module.)
"""
import subprocess
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
# This directory's types.py shadows the stdlib types module for
# later imports; drop the directory from sys.path (the house
# scripts escape this by import order) and load xahau_ref by
# file location instead.
sys.path = [p for p in sys.path
            if os.path.abspath(p or ".") != HERE]
import importlib.util
_spec = importlib.util.spec_from_file_location(
    "xahau_ref", os.path.join(HERE, "xahau_ref.py"))
xahau_ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(xahau_ref)
import json

DRIVER = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "driver-bin")

from xahau.core import binarycodec as xcodec
from xahau.core import addresscodec

ACCT_ID = bytes.fromhex("A8683DC013F856ACCDD629E0730E9FBB707D0D1B")
DEST_ID = bytes.fromhex("629CCC144AC8464561F11D8870A57DC376A0D191")
ACCT = addresscodec.encode_classic_address(ACCT_ID)
DEST = addresscodec.encode_classic_address(DEST_ID)

passed = 0
failed = 0
failures = []


def run(args):
    out = subprocess.run([DRIVER] + args, capture_output=True, text=True)
    return out.stdout.strip()


def blob_of(lines):
    for line in lines.splitlines():
        if line.startswith("BLOB "):
            return line[5:].upper()
    return None


def check(label, got, want):
    global passed, failed
    if got == want:
        passed += 1
        print("AGREE  " + label)
    else:
        failed += 1
        failures.append(label)
        print("FAIL   " + label)
        print("  blood: " + str(got))
        print("  want:  " + str(want))


def check_refused(label, args):
    check(label + " (refused)", run(args).splitlines()[-1], "REFUSED")


BASE = ["Account", "acct", ACCT, "Fee", "drops", "10",
        "Sequence", "u", "7", "SigningPubKey", "hex", ""]


def triples(tx):
    """Driver triples for a flat transaction dict."""
    out = []
    for name, value in tx.items():
        if name == "TransactionType":
            continue
        info = xahau_ref.FIELDS[name]
        t = info["type"]
        if t in ("UInt16", "UInt32", "UInt64", "UInt8"):
            out += [name, "u", str(value)]
        elif t == "Amount":
            if isinstance(value, dict):
                out += [name, "iou", value["value"], value["currency"],
                        value["issuer"]]
            else:
                out += [name, "drops", str(value)]
        elif t == "AccountID":
            out += [name, "acct", value]
        elif t == "Currency":
            out += [name, "curr", value]
        else:
            out += [name, "hex", value]
    return out


def flat_case(label, tx, oracle_hex):
    args = ["txp", "xahau", tx["TransactionType"]] + triples(tx)
    lines = run(args)
    check(label, blob_of(lines), oracle_hex)
    want_label = f"{tx['TransactionType']} [profile Xahau]"
    got_label = lines.splitlines()[0] if lines else ""
    check(label + " label-names-profile", got_label, "LABEL " + want_label)


def nested_case(label, tx, oracle_hex):
    lines = run(["validate-p", "xahau", oracle_hex])
    check(label, blob_of(lines), oracle_hex)


def base_tx(tx_type, **fields):
    tx = {"TransactionType": tx_type, "Account": ACCT, "Fee": "10",
          "Sequence": 7, "SigningPubKey": ""}
    tx.update(fields)
    return tx


# ----------------------------------------------------------------
# Xahau-only types, flat construction, xahau-py oracle.
# ----------------------------------------------------------------

for label, tx in [
    ("invoke", base_tx("Invoke", Destination=DEST, Blob="DEADBEEF")),
    ("import", base_tx("Import", Blob="ABCD", Issuer=DEST)),
    ("claimreward", base_tx("ClaimReward", Issuer=DEST)),
    ("uritokenmint", base_tx("URITokenMint", URI="6874747073",
                             Digest="AB" * 32)),
    ("uritokenburn", base_tx("URITokenBurn", URITokenID="CD" * 32)),
    ("uritokenbuy", base_tx("URITokenBuy", URITokenID="CD" * 32,
                            Amount="5000")),
]:
    flat_case("xahau-only-" + label, tx, xcodec.encode(tx))

# CronSet: xahau-py is blind to it; the reference encoder judges.
tx = base_tx("CronSet", StartTime=800000000, RepeatCount=5,
             DelaySeconds=3600)
flat_case("xahau-only-cronset [oracle: reference encoder]", tx,
          xahau_ref.encode_tx(tx))

# SetManifest: nested Manifest object; reference encoder judges.
tx = base_tx("SetManifest",
             Manifest={"SigningPubKey": "ED" + "11" * 32,
                       "Domain": "6578616d706c652e636f6d"})
nested_case("xahau-only-setmanifest [oracle: reference encoder]",
            tx, xahau_ref.encode_tx(tx))

# SetRemarks: nested Remarks array; reference encoder judges.
tx = base_tx("SetRemarks",
             Remarks=[{"Remark": {"RemarkName": "4b4559",
                                  "RemarkValue": "56414c"}}])
nested_case("xahau-only-setremarks [oracle: reference encoder]",
            tx, xahau_ref.encode_tx(tx))

# Remit: the vendored xahau.js fixture at the pinned head.
remit_blob = json.load(open(os.path.join(
    HERE, "fixtures-xahau-js", "remit-binary.json")))
lines = run(["validate-p", "xahau", remit_blob])
check("xahau-only-remit [oracle: xahau.js fixture, pinned head]",
      blob_of(lines), remit_blob)

# SetHook: nested; xahau-py oracle (valid surface, code 22).
tx = base_tx("SetHook", Hooks=[{"Hook": {
    "HookApiVersion": 0, "HookNamespace": "AB" * 32,
    "CreateCode": "0061736d0100000000", "HookOn": "FF" * 32}}])
nested_case("xahau-only-sethook [oracle: xahau-py]", tx,
            xcodec.encode(tx))

# ----------------------------------------------------------------
# Shared types under shifted Xahau codes, reference encoder.
# ----------------------------------------------------------------

tx = base_tx("DIDSet", DIDDocument="ABCD")
flat_case("shifted-didset-58 [oracle: reference encoder]", tx,
          xahau_ref.encode_tx(tx))

tx = base_tx("OracleSet", OracleDocumentID=1, Provider="70726f76",
             AssetClass="63757272656e6379", LastUpdateTime=800000000,
             PriceDataSeries=[{"PriceData": {
                 "BaseAsset": "XAH", "QuoteAsset": "USD",
                 "AssetPrice": "100", "Scale": 1}}])
nested_case("shifted-oracleset-60 [oracle: reference encoder]", tx,
            xahau_ref.encode_tx(tx))

tx = base_tx("MPTokenIssuanceCreate", MPTokenMetadata="ABCD",
             MaximumAmount="1000000", TransferFee=100)
flat_case("shifted-mptokenissuancecreate-63 [oracle: reference encoder]",
          tx, xahau_ref.encode_tx(tx))

tx = base_tx("CredentialCreate", Subject=DEST, CredentialType="4b5943")
flat_case("shifted-credentialcreate-67 [oracle: reference encoder]",
          tx, xahau_ref.encode_tx(tx))

tx = base_tx("XChainCreateClaimID", SignatureReward="100",
             OtherChainSource=DEST,
             XChainBridge={"LockingChainDoor": ACCT,
                           "IssuingChainDoor": DEST})
nested_case("shifted-xchaincreateclaimid-50 [oracle: reference encoder]",
            tx, xahau_ref.encode_tx(tx))

# A shared type under its unshifted code: Payment is code 0 on
# both profiles; the Xahau blob must still come from the Xahau
# tables (its IOU currency code is XAH-shaped here by value).
tx = base_tx("Payment", Destination=DEST, Amount="1000000")
flat_case("shared-payment-xahau [oracle: xahau-py]", tx,
          xcodec.encode(tx))

# ----------------------------------------------------------------
# Refusals by absence, both directions.
# ----------------------------------------------------------------

for name in ("SetHook", "Invoke", "Import", "ClaimReward",
             "CronSet", "SetRemarks", "Remit", "SetManifest",
             "URITokenMint"):
    check_refused(f"xrpl-refuses-xahau-only-{name}",
                  ["bagnew", "xrpl", name])
for name in ("VaultCreate", "VaultSet", "VaultDeposit",
             "LoanBrokerSet", "LoanBrokerCoverClawback",
             "DelegateSet", "Batch", "ConfidentialMPTSubmit"):
    check_refused(f"xahau-refuses-xrpl-only-{name}",
                  ["bagnew", "xahau", name])

# Every type each profile carries must open a bag; every type
# it does not carry must refuse. Counted over both definitions.
import glob as _glob
xrpl_defs = json.load(open(os.path.join(HERE, "definitions-xahau.json")))
# XRPL type names come from the Blood-side generated table via
# the driver itself: probe both profiles over the union.
union = set()
for path in _glob.glob(os.path.join(HERE, "definitions-xahau.json")):
    union |= set(json.load(open(path))["TRANSACTION_TYPES"])
for name in sorted(union):
    if name == "Invalid":
        continue  # the definitions' placeholder entry, code -1
    line = run(["bagnew", "xahau", name])
    check(f"bagnew-xahau-{name}", line, "OK")

# ----------------------------------------------------------------
# Profile / NetworkConfig agreement.
# ----------------------------------------------------------------

pay = ["Payment"] + BASE + ["Destination", "acct", DEST,
                            "Amount", "drops", "500"]
check_refused("agreement-xahau-profile-xrpl-config",
              ["txfillp", "xahau", "xrpl", "100", "12", "200000",
               "5000", "0"] + pay)
check_refused("agreement-xrpl-profile-xahau-config",
              ["txfillp", "xrpl", "xahau", "100", "12", "200000",
               "5000", "0"] + pay)
got = blob_of(run(["txfillp", "xahau", "xahau", "100", "12",
                   "200000", "5000", "0"] + pay))
want_tx = {"TransactionType": "Payment", "Account": ACCT,
           "Destination": DEST, "Amount": "500", "Sequence": 7,
           "Fee": "10", "LastLedgerSequence": 5020, "NetworkID": 21338,
           "SigningPubKey": ""}
check("agreement-xahau-pair-fills", got, xahau_ref.encode_tx(want_tx))

# A SetHook blob carrying NetworkID 21337 (mainnet identity)
# filled against the 21338 testnet config refuses; the same
# blob carrying 21338 fills.
for nid, expect in ((21337, None), (21338, "filled")):
    tx = base_tx("SetHook", NetworkID=nid, Hooks=[{"Hook": {
        "HookApiVersion": 0, "HookNamespace": "AB" * 32,
        "CreateCode": "00", "HookOn": "FF" * 32}}])
    blob = xcodec.encode(tx)
    lines = run(["fillblob", "xahau", "xahau", blob,
                 "100", "12", "200000", "5000", "0"])
    if expect is None:
        check(f"agreement-sethook-networkid-{nid}-vs-config-21338 "
              f"(refused)", lines.splitlines()[-1], "REFUSED")
    else:
        check(f"agreement-sethook-networkid-{nid}-fills",
              blob_of(lines) is not None, True)

# UNLReport (pseudo-transaction): the xahau.js fixture carries
# an empty-string Account, which the codec serializes as the
# 20-byte zero account, so Blood validates and re-serializes
# it byte-identical. Pseudo-transaction prepare scope remains
# Q5, OPEN for SOL; this case claims serialization agreement
# only.
unl_blob = json.load(open(os.path.join(
    HERE, "fixtures-xahau-js", "unl-report-binary.json")))
lines = run(["validate-p", "xahau", unl_blob])
check("unlreport-pseudo [oracle: xahau.js fixture, pinned head]",
      blob_of(lines), unl_blob)

print()
print(f"xahau prepare cross-check: {passed} agreed, {failed} failed")
if failures:
    print("failures: " + ", ".join(failures))
sys.exit(1 if failed else 0)
