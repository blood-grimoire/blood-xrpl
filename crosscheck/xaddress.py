#!/usr/bin/env python3
"""Independent cross-check for Batch A item 6: the X-address codec.

xrpl-py 5.2.0 is the oracle. The corpus covers both fixture
accounts, both networks, and the tag edge cases: no tag, tag 0,
tag 1, a mid tag, and the maximum tag. Tag 0 and no tag must stay
distinct in both implementations. The refusal corpus covers a
corrupted checksum, a classic address handed to the X decoder, a
payload with an unknown version, and a payload with a reserved
flag byte; the last two are built by hand here and the oracle
refuses them too.

Usage: python3 xaddress.py [path-to-driver-binary]
Needs xrpl-py on PYTHONPATH (the user site-packages on this VM).
"""
import subprocess
import sys

DRIVER = sys.argv[1] if len(sys.argv) > 1 else "crosscheck/driver-bin"

A = "rGMTQpyhaDwWTqmw4dcYHj5NPJhtWNhtRW"
B = "r9zRhGr7b6xPekLvT6wP4qNdWMryaumZS7"
TAGS = [None, 0, 1, 12345, 4294967295]


def blood(args):
    out = subprocess.run([DRIVER] + args, capture_output=True, text=True,
                         check=True)
    result = {}
    for line in out.stdout.strip().splitlines():
        k, _, v = line.partition(" ")
        result[k] = v
    return result


def main():
    import base58
    from xrpl.core.addresscodec import (
        classic_address_to_xaddress, xaddress_to_classic_address,
        is_valid_xaddress)
    from xrpl.core.addresscodec.codec import decode_classic_address
    from xrpl.core.addresscodec.utils import XRPL_ALPHABET

    def hand_encode(payload):
        return base58.b58encode_check(payload, alphabet=XRPL_ALPHABET
                                      ).decode("utf-8")

    agree = 0
    total = 0
    failures = []

    def compare(case, field, want, got):
        nonlocal agree, total
        total += 1
        if want == got:
            agree += 1
        else:
            failures.append(f"{case} {field}: xrpl-py={want} blood={got}")

    cases = 0
    for classic in (A, B):
        for tag in TAGS:
            for testnet in (False, True):
                cases += 1
                want_x = classic_address_to_xaddress(classic, tag, testnet)
                got = blood(["xencode", classic,
                             "-1" if tag is None else str(tag),
                             "1" if testnet else "0"])
                compare(f"{classic[:6]} tag={tag} test={testnet}",
                        "XADDR", want_x, got.get("XADDR", "REFUSED"))
                w_classic, w_tag, w_test = xaddress_to_classic_address(want_x)
                got = blood(["xdecode", want_x])
                compare(f"decode {want_x[:8]}", "CLASSIC", w_classic,
                        got.get("CLASSIC", "REFUSED"))
                compare(f"decode {want_x[:8]}", "TAG",
                        "NONE" if w_tag is None else str(w_tag),
                        got.get("TAG"))
                compare(f"decode {want_x[:8]}", "TESTNET",
                        "1" if w_test else "0", got.get("TESTNET"))

    # Hand-built payloads: the oracle's acceptance rules, probed
    # against xrpl-py directly. A flag-1 payload reads its tag from
    # the low 4 bytes and ignores everything past them, at any
    # length from 27 bytes up. A flag-0 payload needs its whole
    # 8-byte tag field zero.
    account_id = decode_classic_address(A)
    tag_12345 = bytes([1, 0x39, 0x30, 0, 0])
    edge_accepts = [
        ("27-byte flag 1", bytes([0x05, 0x44]) + account_id + tag_12345),
        ("31-byte flag 1 nonzero tail",
         bytes([0x05, 0x44]) + account_id + tag_12345 + bytes([9, 9, 9, 9])),
        ("35-byte flag 1 junk tail",
         bytes([0x05, 0x44]) + account_id + tag_12345
         + bytes([9, 9, 9, 9, 8, 8, 8, 8])),
    ]
    for label, payload in edge_accepts:
        x = hand_encode(payload)
        w_classic, w_tag, w_test = xaddress_to_classic_address(x)
        got = blood(["xdecode", x])
        compare(label, "CLASSIC", w_classic, got.get("CLASSIC", "REFUSED"))
        compare(label, "TAG", str(w_tag), got.get("TAG"))
        compare(label, "TESTNET", "1" if w_test else "0",
                got.get("TESTNET"))

    # Refusals: both sides refuse.
    bad_version = hand_encode(
        bytes([0x01, 0x02]) + account_id + bytes([0]) + bytes(8))
    bad_flag = hand_encode(
        bytes([0x05, 0x44]) + account_id + bytes([2]) + bytes(8))
    flag0_dirty = hand_encode(
        bytes([0x05, 0x44]) + account_id + bytes([0])
        + bytes([1, 0, 0, 0, 0, 0, 0, 0]))
    refusals = [
        "XVK2QZwgpmxgWPnuExsA1CF7cWJ4DjmNf81x2f1EuYdEqJx",  # bad checksum
        A,                                                   # classic, not X
        bad_version,                                         # unknown version
        bad_flag,                                            # reserved flag 2
        flag0_dirty,                                         # flag 0, dirty field
        "not-an-address",
        "",
    ]
    for bad in refusals:
        oracle_ok = is_valid_xaddress(bad)
        got = blood(["xdecode", bad])
        compare(f"refuse {bad[:12]!r}", "ORACLE", "False", str(oracle_ok))
        compare(f"refuse {bad[:12]!r}", "BLOOD", "REFUSED",
                "REFUSED" if "CLASSIC" not in got else got["CLASSIC"])

    for f in failures:
        print("MISMATCH", f)
    print(f"xaddress cross-check: {agree}/{total} fields agree across "
          f"{cases} encode cases, {len(edge_accepts)} edge accepts, and "
          f"{len(refusals)} refusals (xrpl-py == Blood)")
    return 0 if agree == total else 1


if __name__ == "__main__":
    sys.exit(main())
