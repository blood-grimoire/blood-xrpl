#!/usr/bin/env python3
"""Independent cross-check for Batch A item 1: binary decoding.

Each fixture blob comes from xrpl-py 5.2.0 (the oracle) or from the
package's own capstone record. The oracle decodes the blob with
`xrpl.core.binarycodec.decode`; this script renders that dict into
the same canonical lines the Blood renderer produces, and the two
line sets must match whole, line by line. The Blood re-encode of
the decoded fields must also return the input blob byte for byte.

The render contract (both sides): one line per field,
`<path> <type name> <value>`; object and array fields render as
OBJECT and ARRAY with their children under dotted and [index]
paths; an IOU amount renders `value|currency|issuer`; hashes and
blobs render uppercase hex; a UInt64 renders its uppercase hex
string; a PathSet renders its steps as `bits:account:currency:
issuer` with `-` for an absent part, steps joined by `>`, paths
by `|`.

Usage: python3 decode.py [path-to-driver-binary]
Needs xrpl-py on PYTHONPATH (the user site-packages on this VM).
"""
import subprocess
import sys

DRIVER = sys.argv[1] if len(sys.argv) > 1 else "crosscheck/driver-bin"
CAPSTONE_DIR = "/home/hatch/workspace/blood-deep-dive/crypto-spike"

A = "rGMTQpyhaDwWTqmw4dcYHj5NPJhtWNhtRW"
B = "r9zRhGr7b6xPekLvT6wP4qNdWMryaumZS7"
ED_PUB = "ED25D815A2F32D680CC24AF5E2A33AFB45D87CBCB8B8284822F9ECC424E36A4789"
SECP_PUB = "0330E7F085B7E635637334CDC0BDA88C07BB0B79F5D9E30C0B1C0B1C0B1C0B1C0B1"


def fixtures(encode):
    base = {
        "TransactionType": "Payment",
        "Account": A,
        "Destination": B,
        "Amount": "1000000",
        "Fee": "10",
        "Sequence": 792278,
        "Flags": 2147483648,
        "SigningPubKey": "",
    }
    out = {}
    out["plain payment"] = encode(base)
    full = dict(base)
    full.update({"LastLedgerSequence": 800000, "DestinationTag": 12345,
                 "SourceTag": 7, "InvoiceID": "AB" * 32})
    out["payment all optionals + invoice id"] = encode(full)
    iou = dict(base)
    iou["Amount"] = {"value": "123.45", "currency": "USD", "issuer": A}
    out["iou payment"] = encode(iou)
    iou_neg = dict(base)
    iou_neg["Amount"] = {"value": "-0.001", "currency": "EUR", "issuer": B}
    out["iou payment negative small"] = encode(iou_neg)
    trust = {
        "TransactionType": "TrustSet", "Account": A, "Fee": "10",
        "Sequence": 55, "Flags": 2147483648, "SigningPubKey": "",
        "LimitAmount": {"value": "1000", "currency": "USD", "issuer": B},
    }
    out["trustset iou limit"] = encode(trust)
    offer = {
        "TransactionType": "OfferCreate", "Account": A, "Fee": "10",
        "Sequence": 56, "Flags": 2147483648, "SigningPubKey": "",
        "TakerPays": {"value": "50.5", "currency": "USD", "issuer": B},
        "TakerGets": "2000000",
    }
    out["offercreate iou pays"] = encode(offer)
    memo1 = dict(base)
    memo1["Memos"] = [{"Memo": {"MemoType": "74797065",
                                "MemoData": "68656C6C6F",
                                "MemoFormat": "74657874"}},
                      {"Memo": {"MemoData": "776F726C64"}}]
    out["payment two memos"] = encode(memo1)
    memo2 = dict(base)
    memo2["Memos"] = [{"Memo": {"MemoData": "00FF10"}}]
    out["payment data-only memo"] = encode(memo2)
    memo3 = dict(base)
    memo3["Memos"] = [{"Memo": {}}]
    out["payment empty memo"] = encode(memo3)
    paths = dict(base)
    paths["Amount"] = {"value": "10", "currency": "USD", "issuer": A}
    paths["SendMax"] = "20000000"
    paths["Paths"] = [[{"account": B}],
                      [{"currency": "USD", "issuer": A},
                       {"account": A, "currency": "EUR", "issuer": B}]]
    out["payment with paths"] = encode(paths)
    signed = dict(base)
    signed["SigningPubKey"] = ED_PUB
    signed["TxnSignature"] = "AB" * 64
    out["payment with signature fields"] = encode(signed)
    acct_set = {
        "TransactionType": "AccountSet", "Account": A, "Fee": "10",
        "Sequence": 9, "SigningPubKey": "",
        "Domain": "6578616D706C652E636F6D",
        "SetFlag": 5,
    }
    out["accountset domain blob + uint8"] = encode(acct_set)
    acct_root = {
        "LedgerEntryType": "AccountRoot",
        "Account": A,
        "Balance": "98999990",
        "Flags": 0,
        "OwnerCount": 0,
        "PreviousTxnID": "AB" * 32,
        "PreviousTxnLgrSeq": 792431,
        "Sequence": 792138,
    }
    out["accountroot ledger entry"] = encode(acct_root)
    # BG-02 fixtures: a top-level Vector256 field (Hashes, type
    # 19). The re-encoder once dropped its length prefix. Zero,
    # one, three, and seven entries; seven takes the two-byte
    # prefix form. The Amendments entry carries its Vector256 at
    # top level beside fixed-length fields.
    h1, h2, h3 = "AB" * 32, "CD" * 32, "01" * 32
    out["vector256 zero entries"] = encode({"Hashes": []})
    out["vector256 one entry"] = encode({"Hashes": [h1]})
    out["vector256 three entries"] = encode({"Hashes": [h1, h2, h3]})
    out["vector256 seven entries"] = encode({"Hashes": [h1] * 7})
    out["amendments entry vector256"] = encode({
        "LedgerEntryType": "Amendments",
        "Amendments": [h1, h2],
        "Flags": 0,
    })
    return out


def refusals():
    """Hand-built malformed Vector256 blobs (Level 2). The Blood
    decoder must refuse each one whole. The oracle is not asked:
    these bytes stand outside the oracle's grammar by design."""
    h1 = "ab" * 32
    return {
        # Prefix claims 64 bytes, only 32 follow.
        "vector256 truncated value": "021340" + h1,
        # Prefix claims 96 bytes, only 32 follow.
        "vector256 over-claimed length": "021360" + h1,
        # Length 16 is not a multiple of 32.
        "vector256 ragged length": "021310" + "ab" * 16,
        # The two-byte length prefix is itself truncated.
        "vector256 truncated prefix": "0213c1",
        # A good field first, then a truncated Vector256: the
        # whole blob refuses.
        "vector256 bad tail after good field": "120000021340" + h1,
    }


def render_oracle(decode, fields_def):
    def value_str(tname, name, value):
        if tname == "UInt16":
            return str(value)
        if tname in ("UInt32", "UInt8", "Int32"):
            return str(value)
        if tname == "UInt64":
            return str(value).upper()
        if tname in ("Hash128", "Hash192", "Hash256", "Hash160", "Blob"):
            return str(value).upper()
        if tname == "Amount":
            if isinstance(value, dict):
                return "%s|%s|%s" % (value["value"], value["currency"],
                                     value["issuer"])
            return str(value)
        if tname == "PathSet":
            paths = []
            for path in value:
                steps = []
                for step in path:
                    bits = 0
                    if "account" in step:
                        bits |= 1
                    if "currency" in step:
                        bits |= 16
                    if "issuer" in step:
                        bits |= 32
                    steps.append("%d:%s:%s:%s" % (
                        bits, step.get("account", "-"),
                        step.get("currency", "-"),
                        step.get("issuer", "-")))
                paths.append(">".join(steps))
            return "|".join(paths)
        if tname == "Vector256":
            return ",".join(str(v).upper() for v in value)
        return str(value)

    def walk(obj, prefix, lines):
        for name, value in obj.items():
            tname = fields_def[name]["type"]
            path = f"{prefix}.{name}" if prefix else name
            if tname == "STObject":
                lines.append(f"{path} STObject OBJECT")
                walk(value, path, lines)
            elif tname == "STArray":
                lines.append(f"{path} STArray ARRAY")
                for i, el in enumerate(value):
                    (el_name, el_obj), = el.items()
                    el_path = f"{path}[{i}].{el_name}"
                    lines.append(f"{el_path} STObject OBJECT")
                    walk(el_obj, el_path, lines)
            else:
                lines.append(f"{path} {tname} {value_str(tname, name, value)}")

    def render(blob_hex):
        lines = []
        walk(decode(blob_hex), "", lines)
        return lines

    return render


def blood_decode(blob_hex):
    out = subprocess.run([DRIVER, "decode", blob_hex], capture_output=True,
                         text=True, check=True)
    lines = out.stdout.strip().splitlines()
    if lines == ["REFUSED"]:
        return None, None
    reenc = None
    if lines and lines[-1].startswith("REENC "):
        reenc = lines[-1][len("REENC "):]
        lines = lines[:-1]
    return lines, reenc


def main():
    from xrpl.core.binarycodec import decode, encode
    from xrpl.core.binarycodec.definitions.definitions import \
        _DEFINITIONS as D

    render = render_oracle(decode, D["FIELDS"])
    cases = fixtures(encode)
    for label, path in [("capstone ed25519", "capstone-ed-blob.txt"),
                        ("capstone secp256k1", "capstone-secp-blob.txt")]:
        with open(f"{CAPSTONE_DIR}/{path}") as fh:
            cases[label] = fh.read().strip()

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

    for name, blob in cases.items():
        want_lines = render(blob)
        got_lines, reenc = blood_decode(blob)
        if got_lines is None:
            compare(name, "DECODE", "lines", "REFUSED")
            continue
        compare(name, "LINECOUNT", str(len(want_lines)),
                str(len(got_lines)))
        for i, (w, g) in enumerate(zip(want_lines, got_lines)):
            compare(name, f"line {i}", w, g)
        compare(name, "REENC", blob.lower(), reenc)

    refused = 0
    refusal_cases = refusals()
    for name, blob in refusal_cases.items():
        got_lines, _ = blood_decode(blob)
        if got_lines is None:
            refused += 1
        else:
            failures.append(f"{name} REFUSAL: xrpl-py=n/a "
                            f"blood=DECODED")

    for f in failures:
        print("MISMATCH", f)
    print(f"decode cross-check: {agree}/{total} fields agree across "
          f"{len(cases)} fixture blobs (xrpl-py == Blood)")
    print(f"adversarial refusals: {refused}/{len(refusal_cases)} "
          f"malformed blobs refused whole")
    return 0 if agree == total and refused == len(refusal_cases) else 1


if __name__ == "__main__":
    sys.exit(main())
