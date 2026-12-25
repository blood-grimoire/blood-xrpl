#!/usr/bin/env python3
"""Independent cross-check for piece 2: key derivation and account ID.

Regenerates the derivation chain from xrpl-py 5.2.2 (the ground-truth
oracle) over a corpus of fixed test entropies, then runs the Blood
driver's `derive` mode over the same corpus and compares every field:
private seed, public key, account ID, classic address, and both seed
string forms. The corpus also stands in keys_vectors.json.

The entropies here are published test fixtures. They guard no account.

Usage: python3 keys.py [path-to-driver-binary]
Needs the court venv (xrpl-py): set XRPL_VENV_PYTHON or run under it.
"""
import hashlib
import json
import os
import subprocess
import sys

DRIVER = sys.argv[1] if len(sys.argv) > 1 else "crosscheck/driver-bin"
HERE = os.path.dirname(os.path.abspath(__file__))

ENTROPIES = [
    bytes(range(16)),
    bytes(16),
    bytes([0xFF] * 16),
    hashlib.sha256(b"blood-xrpl test vector 1").digest()[:16],
    hashlib.sha256(b"blood-xrpl test vector 2").digest()[:16],
]


def oracle(ent: bytes) -> dict:
    from xrpl.wallet import Wallet
    from xrpl.constants import CryptoAlgorithm
    from xrpl.core.keypairs.helpers import sha512_first_half
    from xrpl.core import addresscodec

    seed_ed = addresscodec.encode_seed(ent, CryptoAlgorithm.ED25519)
    seed_fam = addresscodec.encode_seed(ent, CryptoAlgorithm.SECP256K1)
    w = Wallet.from_seed(seed_ed)
    pub = bytes.fromhex(w.public_key)
    acct = hashlib.new("ripemd160", hashlib.sha256(pub).digest()).hexdigest().upper()
    return {
        "PRIVATE_SEED": sha512_first_half(ent).hex(),
        "PUBLIC_KEY": w.public_key.lower(),
        "ACCOUNT_ID": acct.lower(),
        "ADDRESS": w.classic_address,
        "SEED_ED25519": seed_ed,
        "SEED_FAMILY": seed_fam,
    }


def blood(ent: bytes) -> dict:
    out = subprocess.run([DRIVER, "derive", ent.hex()],
                         capture_output=True, text=True, check=True)
    result = {}
    for line in out.stdout.strip().splitlines():
        k, _, v = line.partition(" ")
        result[k] = v
    return result


def main() -> int:
    agree = 0
    fields = 0
    for ent in ENTROPIES:
        want = oracle(ent)
        got = blood(ent)
        bad = [k for k in want if want[k] != got.get(k)]
        fields += len(want)
        agree += len(want) - len(bad)
        print(f"{'AGREE' if not bad else 'MISMATCH'} entropy={ent.hex()[:16]}... "
              f"address={want['ADDRESS']}" + (f" bad={bad}" if bad else ""))
        for k in bad:
            print(f"  {k}: xrpl-py={want[k]} blood={got.get(k)}")
    print(f"keys cross-check: {agree}/{fields} fields agree across "
          f"{len(ENTROPIES)} entropies (xrpl-py == Blood)")
    return 0 if agree == fields else 1


if __name__ == "__main__":
    sys.exit(main())
