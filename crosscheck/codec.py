#!/usr/bin/env python3
"""Independent cross-check for piece 3: XRPL serialization, v1 scope.

Builds a corpus of fixed Payments with xrpl-py 5.2.2 (the ground-truth
oracle), then runs the Blood driver's `payment` mode over the same
corpus and compares byte for byte: the full serialization, the
signing payload from encode_for_signing, and SHA-512Half of it.

Usage: python3 codec.py [path-to-driver-binary]
Needs the court venv (xrpl-py).
"""
import hashlib
import subprocess
import sys

DRIVER = sys.argv[1] if len(sys.argv) > 1 else "crosscheck/driver-bin"

ACCT = bytes.fromhex("A8683DC013F856ACCDD629E0730E9FBB707D0D1B")
DEST = bytes.fromhex("629CCC144AC8464561F11D8870A57DC376A0D191")
ACCT_ADDR = "rGMTQpyhaDwWTqmw4dcYHj5NPJhtWNhtRW"
DEST_ADDR = "r9zRhGr7b6xPekLvT6wP4qNdWMryaumZS7"

CASES = [
    dict(amount=1000000, fee=10, sequence=792278, flags=0x80000000,
         lls=None, dtag=None, stag=None),
    dict(amount=1000000, fee=10, sequence=792278, flags=0x80000000,
         lls=792400, dtag=12345, stag=678),
    dict(amount=1, fee=12, sequence=0, flags=0,
         lls=None, dtag=None, stag=None),
    dict(amount=99999999999999999, fee=100000, sequence=4294967295,
         flags=0x80000000, lls=None, dtag=4294967295, stag=None),
    dict(amount=100000000000000000, fee=10, sequence=1, flags=0,
         lls=2000000000, dtag=None, stag=4294967295),
]


def oracle(c: dict) -> dict:
    from xrpl.core.binarycodec import encode, encode_for_signing

    tx = {
        "TransactionType": "Payment",
        "Account": ACCT_ADDR,
        "Destination": DEST_ADDR,
        "Amount": str(c["amount"]),
        "Fee": str(c["fee"]),
        "Sequence": c["sequence"],
        "Flags": c["flags"],
        "SigningPubKey": "",
    }
    if c["lls"] is not None:
        tx["LastLedgerSequence"] = c["lls"]
    if c["dtag"] is not None:
        tx["DestinationTag"] = c["dtag"]
    if c["stag"] is not None:
        tx["SourceTag"] = c["stag"]
    payload = encode_for_signing(tx)
    # xrpl-py renders hex uppercase; Blood's hex_str renders lowercase.
    # The comparison is over bytes, so both sides normalize to lowercase.
    return {
        "SERIALIZED": encode(tx).lower(),
        "SIGNING_PAYLOAD": payload.lower(),
        "SIGNING_HASH": hashlib.sha512(bytes.fromhex(payload)).hexdigest()[:64],
    }


def blood(c: dict) -> dict:
    def opt(v):
        return "-1" if v is None else str(v)

    out = subprocess.run(
        [DRIVER, "payment", ACCT.hex(), DEST.hex(), str(c["amount"]),
         str(c["fee"]), str(c["sequence"]), str(c["flags"]), opt(c["lls"]),
         opt(c["dtag"]), opt(c["stag"]), ""],
        capture_output=True, text=True, check=True)
    result = {}
    for line in out.stdout.strip().splitlines():
        k, _, v = line.partition(" ")
        result[k] = v
    return result


def main() -> int:
    agree = 0
    total = 0
    for i, c in enumerate(CASES):
        want = oracle(c)
        got = blood(c)
        bad = [k for k in want if want[k] != got.get(k)]
        total += len(want)
        agree += len(want) - len(bad)
        print(f"{'AGREE' if not bad else 'MISMATCH'} case {i + 1}: "
              f"amount={c['amount']} seq={c['sequence']} flags={c['flags']:#x} "
              f"lls={c['lls']} dtag={c['dtag']} stag={c['stag']}"
              + (f" bad={bad}" if bad else ""))
        for k in bad:
            print(f"  {k}:\n    xrpl-py={want[k]}\n    blood  ={got.get(k)}")
    print(f"codec cross-check: {agree}/{total} fields agree across "
          f"{len(CASES)} payments (xrpl-py == Blood, byte for byte)")
    return 0 if agree == total else 1


if __name__ == "__main__":
    sys.exit(main())
