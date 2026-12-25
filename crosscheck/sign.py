#!/usr/bin/env python3
"""Independent cross-check for piece 4: Ed25519 signing glue.

For a corpus of entropies x Payments, xrpl-py 5.2.2 derives the
keypair, builds the signing payload, and signs it. Ed25519 is
deterministic, so the Blood signature must match the xrpl-py signature
byte for byte, and the fully signed blobs must match too.

Usage: python3 sign.py [path-to-driver-binary]
Needs the court venv (xrpl-py).
"""
import hashlib
import subprocess
import sys

DRIVER = sys.argv[1] if len(sys.argv) > 1 else "crosscheck/driver-bin"

DEST_ADDR = "r9zRhGr7b6xPekLvT6wP4qNdWMryaumZS7"
DEST_ID = bytes.fromhex("629CCC144AC8464561F11D8870A57DC376A0D191")

ENTROPIES = [
    bytes(range(16)),
    bytes.fromhex("da0e947fe97f0e8587f5254a30bc764c"),
]
CASES = [
    dict(amount=1000000, fee=10, sequence=792278, flags=0x80000000,
         lls=None, dtag=None, stag=None),
    dict(amount=250000, fee=12, sequence=41, flags=0x80000000,
         lls=792400, dtag=777, stag=None),
    dict(amount=1, fee=10, sequence=0, flags=0,
         lls=None, dtag=None, stag=9),
]


def oracle(ent: bytes, c: dict) -> dict:
    from xrpl.wallet import Wallet
    from xrpl.constants import CryptoAlgorithm
    from xrpl.core import addresscodec
    from xrpl.core.binarycodec import encode, encode_for_signing
    from xrpl.core.keypairs import sign

    seed = addresscodec.encode_seed(ent, CryptoAlgorithm.ED25519)
    w = Wallet.from_seed(seed)
    tx = {
        "TransactionType": "Payment",
        "Account": w.classic_address,
        "Destination": DEST_ADDR,
        "Amount": str(c["amount"]),
        "Fee": str(c["fee"]),
        "Sequence": c["sequence"],
        "Flags": c["flags"],
        "SigningPubKey": w.public_key,
    }
    if c["lls"] is not None:
        tx["LastLedgerSequence"] = c["lls"]
    if c["dtag"] is not None:
        tx["DestinationTag"] = c["dtag"]
    if c["stag"] is not None:
        tx["SourceTag"] = c["stag"]
    payload = encode_for_signing(tx)
    sig = sign(payload, w.private_key)
    tx["TxnSignature"] = sig
    pub_bytes = bytes.fromhex(w.public_key)
    acct_id = hashlib.new("ripemd160", hashlib.sha256(pub_bytes).digest()).digest()
    return {
        "PUBLIC_KEY": w.public_key.lower(),
        "SIGNATURE": sig.lower(),
        "SIGNED_BLOB": encode(tx).lower(),
        "ACCOUNT_ID": acct_id,
        "ADDRESS": w.classic_address,
    }


def blood(ent: bytes, c: dict, acct_id: bytes) -> dict:
    def opt(v):
        return "-1" if v is None else str(v)

    out = subprocess.run(
        [DRIVER, "sign-ed", ent.hex(), acct_id.hex(), DEST_ID.hex(),
         str(c["amount"]), str(c["fee"]), str(c["sequence"]),
         str(c["flags"]), opt(c["lls"]), opt(c["dtag"]), opt(c["stag"]), ""],
        capture_output=True, text=True, check=True)
    result = {}
    for line in out.stdout.strip().splitlines():
        k, _, v = line.partition(" ")
        result[k] = v
    return result


def main() -> int:
    agree = 0
    total = 0
    for ent in ENTROPIES:
        for i, c in enumerate(CASES):
            want = oracle(ent, c)
            got = blood(ent, c, want["ACCOUNT_ID"])
            keys = ["PUBLIC_KEY", "SIGNATURE", "SIGNED_BLOB"]
            bad = [k for k in keys if want[k] != got.get(k)]
            total += len(keys)
            agree += len(keys) - len(bad)
            print(f"{'AGREE' if not bad else 'MISMATCH'} entropy={ent.hex()[:12]}... "
                  f"case {i + 1} from {want['ADDRESS']}"
                  + (f" bad={bad}" if bad else ""))
            for k in bad:
                print(f"  {k}:\n    xrpl-py={want[k]}\n    blood  ={got.get(k)}")
    print(f"sign cross-check: {agree}/{total} fields agree "
          f"(signatures and blobs byte for byte, xrpl-py == Blood)")
    return 0 if agree == total else 1


if __name__ == "__main__":
    sys.exit(main())
