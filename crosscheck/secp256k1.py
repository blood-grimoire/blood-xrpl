#!/usr/bin/env python3
"""Independent cross-check for piece 5: secp256k1 signing.

For a corpus of entropies x Payments, xrpl-py 5.2.2 derives the
secp256k1 keypair (its two-pass SHA-512Half search), builds the
signing payload, and signs it with ecpy's RFC 6979. The Blood side
derives through libsecp256k1 FFI and signs with the library default
nonce function, also RFC 6979. Both are deterministic, so the
account secrets, public keys, addresses, family seeds, signatures,
and fully signed blobs must match byte for byte.

Usage: python3 secp256k1.py [path-to-driver-binary]
Needs the court venv (xrpl-py) and a driver built and run with
LIBRARY_PATH / LD_LIBRARY_PATH naming the libsecp256k1 install.
"""
import hashlib
import subprocess
import sys

DRIVER = sys.argv[1] if len(sys.argv) > 1 else "crosscheck/driver-bin"

DEST_ADDR = "r9zRhGr7b6xPekLvT6wP4qNdWMryaumZS7"
DEST_ID = bytes.fromhex("629CCC144AC8464561F11D8870A57DC376A0D191")

ENTROPIES = [
    bytes(range(16)),
    bytes(16),
    bytes([0xFF] * 16),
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


def fields(out: str) -> dict:
    got = {}
    for line in out.strip().splitlines():
        parts = line.split(" ", 1)
        if len(parts) == 2:
            got[parts[0]] = parts[1]
    return got


def oracle(ent: bytes, c: dict) -> dict:
    from xrpl.wallet import Wallet
    from xrpl.constants import CryptoAlgorithm
    from xrpl.core import addresscodec
    from xrpl.core.binarycodec import encode, encode_for_signing
    from xrpl.core.keypairs import sign

    seed = addresscodec.encode_seed(ent, CryptoAlgorithm.SECP256K1)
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
        "PRIVATE": w.private_key[2:].lower(),
        "PUBLIC_KEY": w.public_key.lower(),
        "SIGNED_BLOB": encode(tx).lower(),
        "ACCOUNT_ID": acct_id,
        "ADDRESS": w.classic_address,
        "SEED_FAMILY": seed,
    }


def opt(v):
    return "-1" if v is None else str(v)


def main() -> int:
    checked = 0
    failures = []
    for ent in ENTROPIES:
        first = oracle(ent, CASES[0])
        out = subprocess.run(
            [DRIVER, "derive-secp", ent.hex()],
            capture_output=True, text=True, check=True,
        ).stdout
        got = fields(out)
        for label, key in [("PRIVATE", "PRIVATE"), ("PUBLIC", "PUBLIC_KEY"),
                           ("ADDRESS", "ADDRESS"), ("SEED_FAMILY", "SEED_FAMILY")]:
            checked += 1
            if got.get(label) != first[key]:
                failures.append(
                    f"entropy {ent.hex()[:8]}.. {label}: "
                    f"blood={got.get(label)} xrpl={first[key]}"
                )
        for c in CASES:
            want = oracle(ent, c)
            out = subprocess.run(
                [DRIVER, "sign-secp", ent.hex(), want["ACCOUNT_ID"].hex(),
                 DEST_ID.hex(), str(c["amount"]), str(c["fee"]),
                 str(c["sequence"]), str(c["flags"]), opt(c["lls"]),
                 opt(c["dtag"]), opt(c["stag"]), ""],
                capture_output=True, text=True, check=True,
            ).stdout
            got = fields(out)
            for label in ["PUBLIC_KEY", "SIGNED_BLOB"]:
                checked += 1
                if got.get(label) != want[label]:
                    failures.append(
                        f"entropy {ent.hex()[:8]}.. amount {c['amount']} {label}: "
                        f"blood={got.get(label)} xrpl={want[label]}"
                    )
    if failures:
        print(f"DISAGREE: {len(failures)} of {checked} fields differ")
        for failure in failures:
            print(" -", failure)
        return 1
    print(f"AGREE: {checked}/{checked} fields agree (piece 5, secp256k1 signing)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
