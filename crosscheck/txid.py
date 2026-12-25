#!/usr/bin/env python3
"""Independent cross-check for Batch A item 5: the transaction ID.

The first two fixtures are the package capstone blobs. Their
expected IDs stand in the ledger record of the capstone runs: the
transactions the network accepted carry these hashes. The rest are
signed in this script with xrpl-py keypairs, and the expected ID
comes from the oracle's own `Transaction.get_hash()`, after a
sanity check that the model's serialization equals the blob the
driver hashes.

Usage: python3 txid.py [path-to-driver-binary]
Needs xrpl-py on PYTHONPATH (the user site-packages on this VM).
"""
import subprocess
import sys

DRIVER = sys.argv[1] if len(sys.argv) > 1 else "crosscheck/driver-bin"
CAPSTONE_DIR = "/home/hatch/workspace/blood-deep-dive/crypto-spike"

CAPSTONES = [
    ("capstone-ed-blob.txt",
     "EBEB9BD78C3AD57A2B6A114AC1508637F3476A7F1FD027AC21FCD329E7594763"),
    ("capstone-secp-blob.txt",
     "718C5F1309E210CFDE5A7D606657A9E8CCA8E34568E577039650DC2A1641D291"),
]

A = "rGMTQpyhaDwWTqmw4dcYHj5NPJhtWNhtRW"
B = "r9zRhGr7b6xPekLvT6wP4qNdWMryaumZS7"


def blood_txid(blob_hex):
    out = subprocess.run([DRIVER, "txid", blob_hex], capture_output=True,
                         text=True, check=True)
    for line in out.stdout.strip().splitlines():
        k, _, v = line.partition(" ")
        if k == "TXID":
            return v.upper()
    return None


def signed_fixtures():
    """(label, blob, expected) triples signed with xrpl-py here."""
    from xrpl.core import keypairs
    from xrpl.core.binarycodec import encode, encode_for_signing
    from xrpl.models.transactions import Payment

    out = []
    for label, algo in [("ed25519", "ed25519"), ("secp256k1", "secp256k1")]:
        seed = keypairs.generate_seed(algorithm=algo)
        pub, priv = keypairs.derive_keypair(seed)
        account = keypairs.derive_classic_address(pub)
        tx = {
            "TransactionType": "Payment",
            "Account": account,
            "Destination": B,
            "Amount": "2500000",
            "Fee": "12",
            "Sequence": 4242,
            "Flags": 2147483648,
            "SigningPubKey": pub,
        }
        if label == "ed25519":
            tx["Memos"] = [{"Memo": {"MemoData": "74786964"}}]
        signing = encode_for_signing(tx)
        tx["TxnSignature"] = keypairs.sign(bytes.fromhex(signing), priv)
        blob = encode(tx)
        model = Payment.from_xrpl(tx)
        assert encode(model.to_xrpl()) == blob
        out.append((f"signed payment {label}", blob, model.get_hash()))
    return out


def main():
    cases = []
    for path, expected in CAPSTONES:
        with open(f"{CAPSTONE_DIR}/{path}") as fh:
            cases.append((f"capstone {path}", fh.read().strip(), expected))
    cases.extend(signed_fixtures())

    agree = 0
    total = 0
    failures = []
    for label, blob, expected in cases:
        total += 1
        got = blood_txid(blob)
        if got == expected:
            agree += 1
        else:
            failures.append(f"{label}: xrpl-py={expected} blood={got}")

    for f in failures:
        print("MISMATCH", f)
    print(f"txid cross-check: {agree}/{total} transaction IDs agree "
          f"(xrpl-py and the ledger record == Blood)")
    return 0 if agree == total else 1


if __name__ == "__main__":
    sys.exit(main())
