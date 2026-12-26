#!/usr/bin/env python3
"""Diffs two XRPL definitions sources.

The Batch D Xahau delta arrives as a definitions swap. This tool
is the swap's measuring instrument: it compares two definitions
sources and reports added, removed, and changed types, fields,
transaction types, and ledger entry types.

Source A is the xrpl-py built-in definitions (the package's
current source). Source B is a definitions.json file in the
format the JS codec ships: FIELDS as a list of [name, info]
pairs. The xrpl-py in-memory shape (FIELDS as a dict) is also
accepted for source B.

Usage: python3 gen_diff.py <definitions-b.json>
Needs xrpl-py on PYTHONPATH (the user site-packages on this VM).
"""
import json
import sys


def load_builtin():
    from xrpl.core.binarycodec.definitions.definitions import \
        _DEFINITIONS as D
    return normalize(D)


def load_file(path):
    with open(path) as fh:
        return normalize(json.load(fh))


def normalize(d):
    fields = {}
    raw = d["FIELDS"]
    items = raw.items() if isinstance(raw, dict) else raw
    for name, info in items:
        fields[name] = (info["type"], info["nth"],
                        bool(info.get("isSerialized")))
    return {
        "TYPES": dict(d["TYPES"]),
        "FIELDS": fields,
        "TRANSACTION_TYPES": dict(d["TRANSACTION_TYPES"]),
        "LEDGER_ENTRY_TYPES": dict(d["LEDGER_ENTRY_TYPES"]),
    }


def diff_maps(label, a, b, out):
    for name in sorted(set(b) - set(a)):
        out.append(f"ADDED {label} {name} = {b[name]}")
    for name in sorted(set(a) - set(b)):
        out.append(f"REMOVED {label} {name} (was {a[name]})")
    for name in sorted(set(a) & set(b)):
        if a[name] != b[name]:
            out.append(f"CHANGED {label} {name}: {a[name]} -> {b[name]}")


def main():
    if len(sys.argv) != 2:
        print("usage: gen_diff.py <definitions-b.json>")
        return 2
    a = load_builtin()
    b = load_file(sys.argv[1])
    out = []
    diff_maps("type", a["TYPES"], b["TYPES"], out)
    diff_maps("field", a["FIELDS"], b["FIELDS"], out)
    diff_maps("transaction_type", a["TRANSACTION_TYPES"],
              b["TRANSACTION_TYPES"], out)
    diff_maps("ledger_entry_type", a["LEDGER_ENTRY_TYPES"],
              b["LEDGER_ENTRY_TYPES"], out)
    for line in out:
        print(line)
    print(f"definitions diff: {len(out)} differences "
          f"(types {len(a['TYPES'])}->{len(b['TYPES'])}, "
          f"fields {len(a['FIELDS'])}->{len(b['FIELDS'])}, "
          f"transaction types {len(a['TRANSACTION_TYPES'])}"
          f"->{len(b['TRANSACTION_TYPES'])}, "
          f"ledger entry types {len(a['LEDGER_ENTRY_TYPES'])}"
          f"->{len(b['LEDGER_ENTRY_TYPES'])})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
