#!/usr/bin/env python3
"""Independent cross-check for Batch A item 2: the IOU amount form.

Encode direction: xrpl-py 5.2.0 builds each amount (the ground-truth
oracle); the Blood driver's `amount-iou` mode must produce the same
48 bytes, or refuse exactly where the oracle raises.

Decode direction: the driver reads oracle bytes back through
`amount-decode`. The rendered value, currency, and issuer come from
the oracle's own to_json. The sign, mantissa, and exponent come from
the documented wire formula, recomputed here from the raw bytes.
One deliberate non-canonical word (a 17-digit mantissa) renders no
value in the oracle at all -- its to_json raises on precision -- so
that case compares the wire fields only.

Usage: python3 amounts.py [path-to-driver-binary]
Needs xrpl-py on PYTHONPATH (the user site-packages on this VM).
"""
import subprocess
import sys

DRIVER = sys.argv[1] if len(sys.argv) > 1 else "crosscheck/driver-bin"

ISSUER = "rGMTQpyhaDwWTqmw4dcYHj5NPJhtWNhtRW"
ISSUER2 = "r9zRhGr7b6xPekLvT6wP4qNdWMryaumZS7"
HEXCUR = "0123456789ABCDEF0123456789ABCDEF01234567"

# (value, currency, issuer)
ENCODE_CASES = [
    ("0", "USD", ISSUER), ("0.00", "USD", ISSUER), ("-0", "USD", ISSUER),
    ("1", "USD", ISSUER), ("1.5", "USD", ISSUER), ("-2.75", "USD", ISSUER),
    ("0.1", "USD", ISSUER), ("100", "USD", ISSUER), ("+42.5", "USD", ISSUER),
    (".5", "USD", ISSUER), ("5.", "USD", ISSUER), ("1_000", "USD", ISSUER),
    ("0.000000000000001", "USD", ISSUER),
    ("0.00000000000000000000000001", "USD", ISSUER),
    ("1000000000000000", "USD", ISSUER),
    ("9999999999999999", "USD", ISSUER),
    ("10000000000000000", "USD", ISSUER),
    ("1500", "USD", ISSUER), ("1.5e3", "USD", ISSUER),
    ("1234567890.123456", "USD", ISSUER),
    ("1234567890123456", "USD", ISSUER),
    ("1e-90", "USD", ISSUER), ("1e-96", "USD", ISSUER),
    ("5e-95", "USD", ISSUER),
    ("3.25", "EUR", ISSUER2), ("7", "usd", ISSUER), ("9.99", "US$", ISSUER),
    ("1", "XRP", ISSUER), ("2.5", HEXCUR, ISSUER2),
    # Refusals: the oracle raises on each of these.
    ("12345678901234567", "USD", ISSUER),
    ("1234567890123456.7", "USD", ISSUER),
    ("9876543210987654.321", "USD", ISSUER),
    ("1e100", "USD", ISSUER), ("1e-100", "USD", ISSUER),
    ("1e96", "USD", ISSUER), ("2.5e-97", "USD", ISSUER),
    ("abc", "USD", ISSUER), ("", "USD", ISSUER), ("1.2.3", "USD", ISSUER),
    ("--1", "USD", ISSUER), ("1e", "USD", ISSUER), ("e5", "USD", ISSUER),
    (".", "USD", ISSUER),
]

# Extra decode-only words: (hex, compare_value). The last word is
# the non-canonical 17-digit mantissa; compare_value stands False.
DECODE_EXTRA = [
    ("40000000000f4240", True),    # native +1000000
    ("00000000000f4240", True),    # native -1000000
    ("d840000000000005", False),   # iou mantissa 5, exponent 0, value "5"
    ("d83fffffffffffff", False),   # iou mantissa 2^54 - 1 (17 digits)
]


def oracle_encode(value, currency, issuer):
    from xrpl.core.binarycodec.types.amount import Amount
    try:
        return bytes(Amount.from_value(
            {"value": value, "currency": currency, "issuer": issuer})).hex()
    except Exception:
        return "REFUSED"


def blood(args):
    out = subprocess.run([DRIVER] + args, capture_output=True, text=True,
                         check=True)
    result = {}
    for line in out.stdout.strip().splitlines():
        k, _, v = line.partition(" ")
        result[k] = v
    return result


def formula_fields(raw):
    """The documented wire formula, recomputed from raw bytes."""
    bits = int.from_bytes(raw, "big")
    return {
        "NEGATIVE": "0" if bits & (1 << 62) else "1",
        "MANTISSA": str(bits & 0x003FFFFFFFFFFFFF),
        "EXPONENT": str(((bits >> 54) & 0xFF) - 97),
    }


def main():
    from xrpl.core.binarycodec.types.amount import Amount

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

    # Encode direction, byte for byte, refusals included.
    decode_words = []
    for value, currency, issuer in ENCODE_CASES:
        case = f"encode {value!r}/{currency}"
        want = oracle_encode(value, currency, issuer)
        got = blood(["amount-iou", value, currency, issuer])
        compare(case, "BYTES", want, got.get("BYTES", "REFUSED"))
        if want != "REFUSED":
            decode_words.append(bytes.fromhex(want))

    # Decode direction over every word the oracle produced, plus
    # the hand-built extras. An extra that holds only the 8 value
    # bytes of an IOU word grows the USD currency and issuer tail of
    # a known oracle word, so the driver sees a full 48-byte amount.
    tail = bytes.fromhex(oracle_encode("1", "USD", ISSUER))[8:48]
    words = [(w, True) for w in decode_words]
    for h, cv in DECODE_EXTRA:
        raw = bytes.fromhex(h)
        if len(raw) == 8 and (raw[0] & 0x80):
            raw = raw + tail
        words.append((raw, cv))
    for raw, compare_value in words:
        case = f"decode {raw.hex()}"
        got = blood(["amount-decode", raw.hex()])
        if len(raw) == 8 and not (raw[0] & 0x80):
            rendered = Amount(raw).to_json()
            compare(case, "KIND", "NATIVE", got.get("KIND"))
            compare(case, "DROPS", rendered.lstrip("-"), got.get("DROPS"))
            compare(case, "NEGATIVE", "1" if rendered.startswith("-") else "0",
                    got.get("NEGATIVE"))
            compare(case, "CONSUMED", "8", got.get("CONSUMED"))
            continue
        rendered = None
        try:
            rendered = Amount(raw).to_json()
        except Exception:
            rendered = None
        want = formula_fields(raw[:8])
        compare(case, "KIND", "IOU", got.get("KIND"))
        for field in ["NEGATIVE", "MANTISSA", "EXPONENT"]:
            compare(case, field, want[field], got.get(field))
        if rendered is not None and compare_value:
            compare(case, "VALUE", rendered["value"], got.get("VALUE"))
            compare(case, "CURRENCY", rendered["currency"],
                    got.get("CURRENCY"))
            compare(case, "ISSUER", rendered["issuer"], got.get("ISSUER"))
        compare(case, "CONSUMED", "48", got.get("CONSUMED"))

    for f in failures:
        print("MISMATCH", f)
    print(f"amounts cross-check: {agree}/{total} fields agree across "
          f"{len(ENCODE_CASES)} encode cases and {len(words)} decode words "
          f"(xrpl-py == Blood)")
    return 0 if agree == total else 1


if __name__ == "__main__":
    sys.exit(main())
