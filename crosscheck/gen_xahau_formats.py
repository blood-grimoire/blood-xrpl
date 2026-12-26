#!/usr/bin/env python3
"""Q2 derivation: Xahau transaction formats from xahau-py 3.0.0.

The pinned Xahau definitions (xahau.js head 5b8e3904) carry no
TRANSACTION_FORMATS table, so required-field and permitted-field
validation for the Xahau profile needs a formats source from
elsewhere. This script derives that source from the transaction
models of xahau-py 3.0.0 (PyPI, 2024-10-09): for each model class,
the dataclass fields give the permitted field set, and the fields
carrying no default give the required set (the base Transaction
fields are handled by prepare itself; `account` is the one base
field every type requires).

xahau-py is an oracle, never a runtime dependency. It also cannot
share a site-packages with xrpl-py 5.2.0 (websockets >=15 versus
xahau-py's websockets <12), so run this script with the dedicated
venv interpreter:

    ~/workspace/tools/xahau-venv/bin/python gen_xahau_formats.py

Outputs (both checked in):
- crosscheck/xahau_formats.json  — the derivation record.
- formats_xahau.blood            — the generated Blood table that
  prepare.blood consults for stage-2 validation under Xahau.

Field-name mapping: a model field name (snake_case) maps to the
definitions field name whose lowercase, underscore-free form is
equal (hook_parameters -> HookParameters). A model field with no
definitions counterpart stops the script loudly.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# This directory holds a types.py (a cross-check script) that
# shadows the stdlib types module when the script directory
# stands on sys.path. Remove it before importing anything else.
sys.path = [p for p in sys.path
            if os.path.abspath(p or ".") != HERE]

import dataclasses
import importlib
import json
import pkgutil

import xahau.models.transactions as txpkg
from xahau.core.binarycodec.definitions import _TRANSACTION_TYPES  # noqa: F401 (recorded in the JSON)
from xahau.models.transactions.transaction import Transaction

DEFS = json.load(open(os.path.join(HERE, "definitions-xahau.json")))
FIELD_BY_NORM = {}
for name, _info in DEFS["FIELDS"]:
    FIELD_BY_NORM[name.lower().replace("_", "")] = name

# Modules that are not transaction types.
SKIP = {"transaction", "types", "metadata"}


def main():
    covered = {}
    for mod in pkgutil.iter_modules(txpkg.__path__):
        if mod.name in SKIP:
            continue
        module = importlib.import_module(f"xahau.models.transactions.{mod.name}")
        for _name, cls in vars(module).items():
            if not (isinstance(cls, type) and issubclass(cls, Transaction)
                    and cls is not Transaction):
                continue
            fields = dataclasses.fields(cls)
            tt_field = [f for f in fields if f.name == "transaction_type"]
            if not tt_field or tt_field[0].default is dataclasses.MISSING:
                continue
            tx_name = tt_field[0].default.name.title().replace("_", "")
            # The enum member name is SNAKE_CASE; recover the
            # definitions spelling via the codec type map.
            tx_name = _TYPE_NAME_BY_ENUM.get(tt_field[0].default.name,
                                             tx_name)
            if tx_name not in DEFS["TRANSACTION_TYPES"]:
                # A model for a type the Xahau definitions do not
                # carry (XRPL-only pseudo-transactions such as
                # EnableAmendment ride xahau-py's XRPL heritage).
                # Not a formats source for this profile.
                continue
            permitted, required = [], []
            for f in fields:
                if f.name == "transaction_type":
                    continue
                if f.name.startswith("tf_") or f.name.startswith("tf"):
                    # Model-side flag convenience aliases of the
                    # pseudo-transaction models. They are not wire
                    # fields and stand in no definitions table.
                    continue
                norm = f.name.lower().replace("_", "")
                if norm not in FIELD_BY_NORM:
                    print(f"STOP: model field {f.name} of {tx_name} has "
                          f"no Xahau definitions counterpart")
                    return 1
                fname = FIELD_BY_NORM[norm]
                permitted.append(fname)
                # xahau-py marks a required field with a bare
                # object() sentinel as its dataclass default (the
                # models' REQUIRED marker); optional fields carry
                # None, a concrete default, or a factory.
                if type(f.default) is object:
                    required.append(fname)
            covered[tx_name] = {
                "permitted": sorted(set(permitted)),
                "required": sorted(set(required)),
                "model_module": mod.name,
            }
    xahau_types = set(DEFS["TRANSACTION_TYPES"].keys())
    record = {
        "source": "xahau-py 3.0.0 transaction models (PyPI, 2024-10-09)",
        "oracle_only": True,
        "covered_count": len(covered),
        "xahau_definitions_tx_types": len(xahau_types),
        "covered": covered,
        "not_covered": sorted(xahau_types - set(covered)),
    }
    with open(os.path.join(HERE, "xahau_formats.json"), "w") as fh:
        json.dump(record, fh, indent=1, sort_keys=True)
        fh.write("\n")
    lines = []
    lines.append("/// GENERATED by crosscheck/gen_xahau_formats.py from")
    lines.append("/// the xahau-py 3.0.0 transaction models. Do not edit")
    lines.append("/// by hand. Rerun the generator (with the xahau venv")
    lines.append("/// interpreter; see that script's header) when the")
    lines.append("/// formats source changes.")
    lines.append("///")
    lines.append("/// Batch D.2, open question Q2 (interim derivation): the")
    lines.append("/// pinned Xahau definitions carry no TRANSACTION_FORMATS,")
    lines.append("/// so stage-2 required-field and permitted-field validation")
    lines.append("/// under the Xahau profile derives from these models for")
    lines.append(f"/// the {len(covered)} types they cover. A type this file does")
    lines.append("/// not name carries stage-1 wire validation plus profile")
    lines.append("/// type and field existence only; the Q2 limitation stands")
    lines.append("/// named beside those types in the README. Q2 stays OPEN")
    lines.append("/// for SOL; this derivation is the interim answer, not a")
    lines.append("/// silent decision.")
    lines.append("namespace xrpl;")
    lines.append("")
    lines.append("/// True when the xahau-py model set carries this type.")
    lines.append("pub fn xahau_format_covers(tx_name: str) -> bool {")
    for name in sorted(covered):
        lines.append(f'    if tx_name == "{name}" {{ return true }}')
    lines.append("    false")
    lines.append("}")
    lines.append("")
    lines.append("/// The required fields of a covered type, as one")
    lines.append("/// semicolon-joined string (the empty string when the")
    lines.append("/// type is not covered). Account stands required for")
    lines.append("/// every type and stands in every list.")
    lines.append("pub fn xahau_required_fields(tx_name: str) -> str {")
    for name in sorted(covered):
        req = ";".join(covered[name]["required"])
        lines.append(f'    if tx_name == "{name}" {{ return "{req}" }}')
    lines.append('    ""')
    lines.append("}")
    lines.append("")
    lines.append("/// The permitted fields of a covered type (its model")
    lines.append("/// fields), as one semicolon-joined string.")
    lines.append("pub fn xahau_permitted_fields(tx_name: str) -> str {")
    for name in sorted(covered):
        per = ";".join(covered[name]["permitted"])
        lines.append(f'    if tx_name == "{name}" {{ return "{per}" }}')
    lines.append('    ""')
    lines.append("}")
    lines.append("")
    with open(os.path.join(ROOT, "formats_xahau.blood"), "w") as fh:
        fh.write("\n".join(lines))
    print(f"covered {len(covered)} types; not covered: "
          f"{len(record['not_covered'])}")
    print("not covered:", ", ".join(record["not_covered"]))
    return 0


# Enum member name -> definitions transaction type name, for the
# members whose .title() form would misspell the definitions name.
_TYPE_NAME_BY_ENUM = {}


def _build_enum_map():
    import xahau.models.requests as _rq  # noqa: F401  (import order)
    from xahau.models.transactions.transaction import TransactionType
    defs = {n.lower().replace("_", ""): n
            for n in DEFS["TRANSACTION_TYPES"]}
    for member in TransactionType:
        key = member.name.lower().replace("_", "")
        if key in defs:
            _TYPE_NAME_BY_ENUM[member.name] = defs[key]


_build_enum_map()

if __name__ == "__main__":
    sys.exit(main())
