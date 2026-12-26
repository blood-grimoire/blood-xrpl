#!/usr/bin/env python3
"""Sampled property sweep for Batch C preparation.

Two properties, sampled over seeded pseudo-random cases:

1. Agreement under generation. Random Payments, TrustSets, and
   OfferCreates built by the Blood bag and by the xrpl-py codec
   agree byte for byte.
2. Order freedom. The same field set inserted in a shuffled
   order serializes to the same canonical blob.

This is sampled evidence. It is not a formal proof, and the
chapter says so in those words. pkg/verify stands in the
court's toolkit for the day a property must be proved rather
than sampled. This sweep exists because the bag's input space
is wide and the fixed corpus in prepare.py is narrow.

Usage: python3 prepare_sweep.py [count] [path-to-driver-binary]
Needs the court venv (xrpl-py) on PYTHONPATH.
"""
import random
import subprocess
import sys

COUNT = int(sys.argv[1]) if len(sys.argv) > 1 else 200
DRIVER = sys.argv[2] if len(sys.argv) > 2 else "crosscheck/driver-bin"

from xrpl.core import addresscodec, binarycodec

rng = random.Random(20261225)

IDS = [bytes(rng.randrange(256) for _ in range(20)) for _ in range(6)]
ADDRS = [addresscodec.encode_classic_address(i) for i in IDS]


def run(args):
    out = subprocess.run([DRIVER] + args, capture_output=True, text=True)
    return out.stdout.strip()


def blob_of(args):
    line = run(args)
    return line[5:].upper() if line.startswith("BLOB ") else None


def drops():
    return rng.choice([0, 1, 10, rng.randrange(0, 10**12),
                       rng.randrange(0, 10**17)])


def amount_spec():
    if rng.random() < 0.5:
        v = drops()
        return (["Amount", "drops", str(v)], str(v))
    cur = rng.choice(["USD", "EUR", "JPY", "XAU"])
    val = "%d.%02d" % (rng.randrange(0, 100000), rng.randrange(0, 100))
    iss = rng.choice(ADDRS)
    return (["Amount", "iou", val, cur, iss],
            {"currency": cur, "value": val, "issuer": iss})


failed = 0
checked = 0
for n in range(COUNT):
    kind = rng.choice(["Payment", "TrustSet", "OfferCreate"])
    acct = rng.choice(ADDRS)
    dest = rng.choice(ADDRS)
    seq = rng.randrange(0, 2**31)
    fee = rng.choice([10, 12, 100, 100000])
    spec = ["Account", "acct", acct, "Fee", "drops", str(fee),
            "Sequence", "u", str(seq), "SigningPubKey", "hex", ""]
    tx = {"TransactionType": kind, "Account": acct, "Fee": str(fee),
          "Sequence": seq, "SigningPubKey": ""}
    if kind == "Payment":
        aspec, aval = amount_spec()
        spec += ["Destination", "acct", dest] + aspec
        tx.update({"Destination": dest, "Amount": aval})
        if rng.random() < 0.3:
            tag = rng.randrange(0, 2**32)
            spec += ["DestinationTag", "u", str(tag)]
            tx["DestinationTag"] = tag
    elif kind == "TrustSet":
        cur = rng.choice(["USD", "EUR"])
        val = str(rng.randrange(0, 10**9))
        spec += ["LimitAmount", "iou", val, cur, dest]
        tx["LimitAmount"] = {"currency": cur, "value": val,
                             "issuer": dest}
    else:
        g = drops()
        cur = rng.choice(["USD", "EUR"])
        val = "%d.%d" % (rng.randrange(0, 10000), rng.randrange(0, 10))
        spec += ["TakerGets", "drops", str(g),
                 "TakerPays", "iou", val, cur, dest]
        tx.update({"TakerGets": str(g),
                   "TakerPays": {"currency": cur, "value": val,
                                 "issuer": dest}})
    want = binarycodec.encode(tx)
    got = blob_of(["tx", kind] + spec)
    checked += 1
    if got != want:
        failed += 1
        print("FAIL generate", kind, n)
        continue
    # Order freedom: shuffle the triples (each triple is a
    # fixed-size group; all kinds here use 3-word groups except
    # iou at 5 — rebuild groups carefully).
    groups = []
    i = 0
    while i < len(spec):
        name, k = spec[i], spec[i + 1]
        size = 5 if k == "iou" else 3
        groups.append(spec[i:i + size])
        i += size
    rng.shuffle(groups)
    shuffled = [w for g in groups for w in g]
    got2 = blob_of(["tx", kind] + shuffled)
    checked += 1
    if got2 != want:
        failed += 1
        print("FAIL order", kind, n)

print("prepare sweep: %d sampled checks, %d failed" % (checked, failed))
print("sampled evidence only — not a proof")
sys.exit(1 if failed else 0)
