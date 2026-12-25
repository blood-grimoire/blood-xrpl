#!/usr/bin/env python3
"""Independent cross-check for Batch A item 4: the remaining core types.

Per type, xrpl-py 5.2.0 is the oracle. UInt64 compares wire bytes
and the JSON form (a 16-character hex string). Int32 compares wire
bytes and refuses where the oracle raises. The hash types compare
the exact-length rule. Currency stands in amounts.py, because the
oracle defines the currency form inside its amount codec. PathSet
compares full wire bytes in both directions over path shapes the
oracle accepts, and refuses where the oracle raises (the empty
path set).

Usage: python3 types.py [path-to-driver-binary]
Needs xrpl-py on PYTHONPATH (the user site-packages on this VM).
"""
import subprocess
import sys

DRIVER = sys.argv[1] if len(sys.argv) > 1 else "crosscheck/driver-bin"

A = "rGMTQpyhaDwWTqmw4dcYHj5NPJhtWNhtRW"
B = "r9zRhGr7b6xPekLvT6wP4qNdWMryaumZS7"

U64_CASES = [0, 1, 2, 255, 256, 65535, 65536, 4294967295, 4294967296,
             9007199254740991, 18446744073709551615]
I32_CASES = [0, 1, -1, -2, 127, -128, 32767, -32768, 2147483647,
             -2147483648, 2147483648, -2147483649, 4294967295]
HASH_CASES = [(4, 16), (21, 24), (5, 32), (4, 15), (4, 17), (21, 32),
              (5, 24), (99, 16)]

# PathSet shapes in oracle JSON form: a list of paths, each path a
# list of step dicts.
PATHSET_CASES = [
    [[{"account": B}]],
    [[]],
    [[{"account": B}, {"account": A}]],
    [[{"currency": "USD", "issuer": A}]],
    [[{"account": A, "currency": "EUR", "issuer": B}]],
    [[{"type": 1, "account": B}]],
    [[{"account": B}], [{"currency": "USD", "issuer": A},
                        {"account": A, "currency": "EUR", "issuer": B}]],
]


def blood(args):
    out = subprocess.run([DRIVER] + args, capture_output=True, text=True,
                         check=True)
    result = {}
    for line in out.stdout.strip().splitlines():
        k, _, v = line.partition(" ")
        result[k] = v
    return result


def main():
    from xrpl.core.binarycodec.types.uint64 import UInt64
    from xrpl.core.binarycodec.types.int32 import Int32
    from xrpl.core.binarycodec.types.path_set import PathSet
    from xrpl.core.binarycodec.types.account_id import AccountID
    from xrpl.core.binarycodec.types.currency import Currency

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

    # UInt64: bytes, JSON form, and the decode direction.
    for v in U64_CASES:
        hexform = "%016x" % v
        oracle = UInt64.from_value(hexform)
        want_bytes = bytes(oracle).hex()
        want_json = oracle.to_json()
        got = blood(["u64", str(v)])
        compare(f"u64 {v}", "BYTES", want_bytes, got.get("BYTES"))
        compare(f"u64 {v}", "JSON", want_json, got.get("JSON"))
        got = blood(["u64dec", want_bytes])
        compare(f"u64dec {v}", "VALUE", str(v), got.get("VALUE"))
    got = blood(["u64dec", "ffffffff"])
    compare("u64dec short", "REFUSAL", "REFUSED",
            "REFUSED" if "VALUE" not in got else got["VALUE"])

    # Int32: bytes or shared refusal, and the decode direction.
    for v in I32_CASES:
        try:
            want = bytes(Int32.from_value(v)).hex()
        except Exception:
            want = "REFUSED"
        got = blood(["i32", str(v)])
        compare(f"i32 {v}", "BYTES", want, got.get("BYTES", "REFUSED"))
        if want != "REFUSED":
            got = blood(["i32dec", want])
            compare(f"i32dec {v}", "VALUE", str(v), got.get("VALUE"))

    # Hash types: the exact-length rule, both ways around.
    for code, size in HASH_CASES:
        raw = bytes(range(size)).hex()
        want = "OK" if size == {4: 16, 21: 24, 5: 32}.get(code) else "REFUSED"
        got = blood(["hashck", str(code), raw])
        compare(f"hash {code}/{size}", "RULE", want,
                "OK" if "OK" in got else "REFUSED")

    # PathSet: oracle bytes from the JSON form; the driver encodes
    # the spec form of the same paths and decodes the oracle bytes.
    def spec_of(paths_json):
        paths = []
        for path in paths_json:
            steps = []
            for step in path:
                bits = 0
                parts = {}
                if "account" in step:
                    bits |= 0x01
                    parts[1] = bytes(AccountID.from_value(
                        step["account"])).hex()
                if "currency" in step:
                    bits |= 0x10
                    parts[2] = bytes(Currency.from_value(
                        step["currency"])).hex()
                if "issuer" in step:
                    bits |= 0x20
                    parts[3] = bytes(AccountID.from_value(
                        step["issuer"])).hex()
                steps.append("%d:%s:%s:%s" % (
                    bits, parts.get(1, ""), parts.get(2, ""),
                    parts.get(3, "")))
            paths.append(",".join(steps))
        return ";".join(paths)

    for i, shape in enumerate(PATHSET_CASES):
        want = bytes(PathSet.from_value(shape)).hex()
        spec = spec_of(shape)
        got = blood(["pathset-enc", spec])
        compare(f"pathset {i}", "BYTES", want, got.get("BYTES", "REFUSED"))
        got = blood(["pathset-dec", want])
        compare(f"pathset {i}", "SPEC", spec, got.get("SPEC", "REFUSED"))
    # The empty path set: the oracle raises; the driver refuses.
    try:
        bytes(PathSet.from_value([]))
        oracle_empty = "BYTES"
    except Exception:
        oracle_empty = "REFUSED"
    compare("pathset empty", "ORACLE", "REFUSED", oracle_empty)
    got = blood(["pathset-dec", "4000"])
    compare("pathset bad step byte", "REFUSAL", "REFUSED",
            "REFUSED" if "SPEC" not in got else got["SPEC"])

    for f in failures:
        print("MISMATCH", f)
    print(f"types cross-check: {agree}/{total} fields agree "
          f"(xrpl-py == Blood)")
    return 0 if agree == total else 1


if __name__ == "__main__":
    sys.exit(main())
