#!/usr/bin/env python3
"""Second-oracle cross-check: the xrpl.js fixture vectors.

Batch B ruling: xrpl.js fixture vectors stand as a second oracle
beside xrpl-py. This check runs the vendored ripple-binary-codec
data-driven fixtures (crosscheck/fixtures-js/, provenance filed
there) three ways over each of the 18 whole_objects:

  A. oracle against oracle: xrpl-py encodes the fixture's
     transaction JSON; the bytes must equal the fixture's
     blob_with_no_signing, which the JavaScript codec produced.
  B. Blood against xrpl-py: the Blood driver decodes the fixture
     blob; the rendered lines must equal the xrpl-py render of
     the same blob, line for line (the decode.py renderer).
  C. Blood re-encode of the decoded blob must return the fixture
     blob byte for byte.

A disagreement in A is an oracle disagreement and is reported as
one. It does not get silently resolved here.

Usage: python3 jsfixtures.py [path-to-driver-binary]
Needs xrpl-py on PYTHONPATH (the user site-packages on this VM).
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DRIVER = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "driver-bin")
FIXTURES = os.path.join(HERE, "fixtures-js", "data-driven-tests.json")

spec = importlib.util.spec_from_file_location(
    "decode_check", os.path.join(HERE, "decode.py"))
decode_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decode_check)


def main():
    from xrpl.core.binarycodec import decode, encode
    from xrpl.core.binarycodec.definitions.definitions import \
        _DEFINITIONS as D

    with open(FIXTURES) as fh:
        data = json.load(fh)
    objects = data["whole_objects"]
    render = decode_check.render_oracle(decode, D["FIELDS"])

    a_agree = 0
    b_agree = 0
    b_total = 0
    c_agree = 0
    failures = []

    for i, obj in enumerate(objects):
        txj = obj["tx_json"]
        blob = obj["blob_with_no_signing"].lower()
        label = f"whole_objects[{i}] {txj.get('TransactionType')}"

        # A: the two oracles against each other.
        try:
            py_blob = encode(txj).lower()
        except Exception as exc:  # oracle cannot encode: report it
            py_blob = f"ENCODE_ERROR {exc}"
        if py_blob == blob:
            a_agree += 1
        else:
            failures.append(
                f"ORACLE DISAGREEMENT {label}: xrpl-py encode != "
                f"xrpl.js fixture blob")

        # B and C: Blood against the fixture blob.
        want_lines = render(blob)
        got_lines, reenc = decode_check.blood_decode(blob)
        if got_lines is None:
            failures.append(f"{label}: Blood REFUSED the fixture blob")
            b_total += 1
            continue
        b_total += len(want_lines) + 1
        if len(want_lines) == len(got_lines):
            b_agree += 1
        for w, g in zip(want_lines, got_lines):
            if w == g:
                b_agree += 1
            else:
                failures.append(f"{label}: xrpl-py={w} blood={g}")
        if reenc == blob:
            c_agree += 1
        else:
            failures.append(f"{label}: re-encode differs from fixture blob")

    for f in failures:
        print("MISMATCH", f)
    print(f"jsfixtures cross-check: oracle agreement {a_agree}/{len(objects)} "
          f"encodes; Blood render {b_agree}/{b_total} lines; "
          f"re-encode {c_agree}/{len(objects)} blobs "
          f"(xrpl.js fixtures as second oracle)")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
