#!/usr/bin/env python3
"""Generates the profile definition modules from pinned sources.

Batch B grew the generator from names to definitions. Batch D.1
grows it from one input to a manifest of protocol profiles
(`crosscheck/manifest.json`). Each manifest entry names a profile,
its source file, source repo, source revision, expected file
SHA-256, and expected embedded definitions hash. The generator
verifies both digests for every profile before it writes any
output and refuses (non-zero exit, loud message) on any mismatch.

The XRPL profile regenerates `fields.blood` from the xrpl-py
5.2.0 definitions. Stage 1 of Batch D.1 requires that output to
stay byte-identical to the frozen file: the manifest machinery
changes nothing for XRPL.

The Xahau profile generates `fields_xahau.blood` beside it from
the pinned Xahau definitions (`crosscheck/definitions-xahau.json`,
Xahau/xahau.js main-xahau head 5b8e3904). Q1 (head pin vs the
4.3.0 / codec 2.3.1 release) stands open for SOL; the manifest
records the head pin as directed.

The wire table is keyed by type name, because the definitions name
types. A type the definitions carry but the wire table does not
name stops the generator loudly, for either profile: a definitions
swap must surface new types at generation time, never as a silent
runtime surprise. The Xahau definitions lack Int32 and Int64, so
the Xahau module emits no wire entry for them.

Usage: python3 gen_fields.py [manifest-path]
Needs xrpl-py on PYTHONPATH (the user site-packages on this VM).
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DEFAULT_MANIFEST = os.path.join(HERE, "manifest.json")

# Wire classes, by type NAME as the definitions spell it.
#   1 fixed length (length in FIXED_LEN)
#   2 variable length (Blob, AccountID)
#   3 amount
#   4 STObject (nested field stream with end marker)
#   5 STArray
#   6 PathSet
#   7 Vector256 (variable length, multiple of 32)
# A type is VL-encoded on the wire when its class is 2 or 7.
# The generator emits that fact as `type_is_vlen`, so the codec
# asks the definitions instead of keeping a hand-grown list of
# type codes. BG-02 (the SOL audit) found the hand list: it named
# 7 and 8 and dropped the Vector256 length prefix on re-encode.
VLEN_CLASSES = (2, 7)
#   8 named, no wire reader in this codec: refuse. The Number type
#     stands here (the codec refuses it), the definitions' pseudo
#     types stand here (Done, LedgerEntry, Metadata, NotPresent,
#     Transaction, Unknown, Validation name structures, not wire
#     values), and the XChain pair stands here (Issue, XChainBridge:
#     the map rules the XChain family dead surface, not ported).
WIRE_CLASS = {
    "UInt8": 1, "UInt16": 1, "UInt32": 1, "Int32": 1, "UInt64": 1,
    "Int64": 1, "UInt96": 1, "UInt128": 1, "Hash128": 1, "Hash160": 1,
    "Hash192": 1, "UInt192": 1, "Hash256": 1, "Hash384": 1,
    "Hash512": 1, "Currency": 1,
    "Blob": 2, "AccountID": 2,
    "Amount": 3,
    "STObject": 4,
    "STArray": 5,
    "PathSet": 6,
    "Vector256": 7,
    "Number": 8, "Done": 8, "Issue": 8, "LedgerEntry": 8,
    "Metadata": 8, "NotPresent": 8, "Transaction": 8, "Unknown": 8,
    "Validation": 8, "XChainBridge": 8,
}
FIXED_LEN = {
    "UInt8": 1, "UInt16": 2, "UInt32": 4, "Int32": 4, "UInt64": 8,
    "Int64": 8, "UInt96": 12, "UInt128": 16, "Hash128": 16,
    "Hash160": 20, "Hash192": 24, "UInt192": 24, "Hash256": 32,
    "Hash384": 48, "Hash512": 64, "Currency": 20,
}


def refuse(msg):
    print("GENERATOR REFUSAL: " + msg)
    return 1


def load_definitions(path):
    """Reads a definitions JSON file into the dict shape the
    emitter consumes (FIELDS as a name -> info dict)."""
    with open(path) as fh:
        raw = json.load(fh)
    d = dict(raw)
    if isinstance(d.get("FIELDS"), list):
        d["FIELDS"] = {name: info for name, info in d["FIELDS"]}
    return d, raw


def verify(path, source, profile_name):
    """Checks the file SHA-256 and the embedded definitions hash
    against the manifest entry. Returns an error string or None."""
    with open(path, "rb") as fh:
        data = fh.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != source["file_sha256"]:
        return (f"profile {profile_name}: file SHA-256 mismatch for "
                f"{path}: manifest pins {source['file_sha256']}, "
                f"file hashes to {digest}")
    embedded = json.loads(data).get("hash")
    if embedded != source["embedded_hash"]:
        return (f"profile {profile_name}: embedded definitions hash "
                f"mismatch for {path}: manifest pins "
                f"{source['embedded_hash']}, file carries {embedded}")
    return None


def emit(d, suffix, header, post_namespace=()):
    types = d["TYPES"]  # name -> code
    unmapped = [n for n in types if n not in WIRE_CLASS]
    if unmapped:
        return None, ("definitions name types the wire "
                      "table does not: " + ", ".join(sorted(unmapped)))

    by_key = {}
    signing_by_key = {}
    collisions = 0
    for name, info in d["FIELDS"].items():
        if not info.get("isSerialized"):
            continue
        nth = info["nth"]
        tcode = types.get(info["type"], -1)
        if nth < 0 or tcode < 0 or nth > 255:
            continue
        key = (tcode, nth)
        if key in by_key:
            collisions += 1
            continue
        by_key[key] = name
        signing_by_key[key] = bool(info.get("isSigningField"))

    tx_by_code = {}
    for name, code in d["TRANSACTION_TYPES"].items():
        if code < 0:
            continue
        tx_by_code.setdefault(code, name)

    le_by_code = {}
    for name, code in d["LEDGER_ENTRY_TYPES"].items():
        if code < 0:
            continue
        le_by_code.setdefault(code, name)

    s = suffix
    lines = list(header)
    lines.append("namespace xrpl;")
    lines.extend(post_namespace)
    lines.append("")
    lines.append("/// The field name for a (type code, field code) pair, or the")
    lines.append("/// empty string when the definitions carry no such field.")
    lines.append(f"pub fn field_name{s}(type_code: u32, field_code: u32) -> str {{")
    lines.append("    let key: u32 = type_code * 256 + field_code")
    for (tcode, nth), name in sorted(by_key.items()):
        lines.append(f'    if key == {tcode * 256 + nth} {{ return "{name}" }}')
    lines.append('    ""')
    lines.append("}")
    lines.append("")
    lines.append("/// The type name for a type code, or the empty string when")
    lines.append("/// the definitions name no such type.")
    lines.append(f"pub fn type_name{s}(code: u32) -> str {{")
    for name, code in sorted(types.items(), key=lambda kv: kv[1]):
        if code < 0:
            continue
        lines.append(f'    if code == {code} {{ return "{name}" }}')
    lines.append('    ""')
    lines.append("}")
    lines.append("")
    lines.append("/// The wire class of a type code: 1 fixed length, 2 variable")
    lines.append("/// length, 3 amount, 4 STObject, 5 STArray, 6 PathSet,")
    lines.append("/// 7 Vector256, 8 named and refused. Zero means the")
    lines.append("/// definitions name no such type code.")
    lines.append(f"pub fn type_wire_class{s}(code: u32) -> u32 {{")
    for name, code in sorted(types.items(), key=lambda kv: kv[1]):
        if code < 0:
            continue
        lines.append(f"    if code == {code} {{ return {WIRE_CLASS[name]} }}")
    lines.append("    0")
    lines.append("}")
    lines.append("")
    lines.append("/// True when the type carries a variable length prefix on")
    lines.append("/// the wire. The VL-encoded classes are 2 (Blob,")
    lines.append("/// AccountID) and 7 (Vector256). Generated from the wire")
    lines.append("/// table, so a definitions swap updates this answer with")
    lines.append("/// the rest of the tables.")
    lines.append(f"pub fn type_is_vlen{s}(code: u32) -> bool {{")
    for name, code in sorted(types.items(), key=lambda kv: kv[1]):
        if code < 0:
            continue
        v = "true" if WIRE_CLASS[name] in VLEN_CLASSES else "false"
        lines.append(f"    if code == {code} {{ return {v} }}")
    lines.append("    false")
    lines.append("}")
    lines.append("")
    lines.append("/// The fixed wire length of a type code whose wire class is")
    lines.append("/// 1. Zero for every other class.")
    lines.append(f"pub fn type_fixed_len{s}(code: u32) -> u64 {{")
    for name, code in sorted(types.items(), key=lambda kv: kv[1]):
        if code < 0 or name not in FIXED_LEN:
            continue
        lines.append(f"    if code == {code} {{ return {FIXED_LEN[name]} }}")
    lines.append("    0")
    lines.append("}")
    lines.append("")
    lines.append("/// The transaction type name for a UInt16 transaction type")
    lines.append("/// code, or the empty string when the code is unnamed.")
    lines.append(f"pub fn tx_type_name{s}(code: u32) -> str {{")
    for code, name in sorted(tx_by_code.items()):
        lines.append(f'    if code == {code} {{ return "{name}" }}')
    lines.append('    ""')
    lines.append("}")
    lines.append("")
    lines.append("/// The ledger entry type name for a UInt16 ledger entry type")
    lines.append("/// code, or the empty string when the code is unnamed.")
    lines.append(f"pub fn ledger_entry_name{s}(code: u32) -> str {{")
    for code, name in sorted(le_by_code.items()):
        lines.append(f'    if code == {code} {{ return "{name}" }}')
    lines.append('    ""')
    lines.append("}")
    lines.append("")
    lines.append("/// Batch C: the reverse lookups. Prepare builds fields by")
    lines.append("/// name, so the definitions must answer name to codes as")
    lines.append("/// well as codes to name. A name the definitions do not")
    lines.append("/// carry answers zero, and zero is never a valid type code")
    lines.append("/// or field code in these tables, so the caller reads the")
    lines.append("/// zero as a refusal.")
    lines.append(f"pub fn field_type_of{s}(name: str) -> u32 {{")
    seen = {}
    for (tcode, nth), name in sorted(by_key.items()):
        seen.setdefault(name, (tcode, nth))
    for name, (tcode, nth) in sorted(seen.items()):
        lines.append(f'    if name == "{name}" {{ return {tcode} }}')
    lines.append("    0")
    lines.append("}")
    lines.append("")
    lines.append(f"pub fn field_code_of{s}(name: str) -> u32 {{")
    for name, (tcode, nth) in sorted(seen.items()):
        lines.append(f'    if name == "{name}" {{ return {nth} }}')
    lines.append("    0")
    lines.append("}")
    lines.append("")
    lines.append("/// The UInt16 transaction type code for a type name, or")
    lines.append("/// zero when the name is unnamed. Zero is a valid code")
    lines.append("/// (Payment), so the caller pairs this with a name check")
    lines.append("/// through tx_type_name.")
    lines.append(f"pub fn tx_type_code_of{s}(name: str) -> u32 {{")
    for code, name in sorted(tx_by_code.items()):
        lines.append(f'    if name == "{name}" {{ return {code} }}')
    lines.append("    0")
    lines.append("}")
    lines.append("")
    lines.append("/// Batch C.1: the signing-field table. The definitions mark")
    lines.append("/// each serialized field as a signing field or not. The")
    lines.append("/// signing form of a transaction carries the signing fields")
    lines.append("/// only. This table generates from the same definitions, so")
    lines.append("/// no hand-kept exclusion list exists anywhere in the")
    lines.append("/// package. TxnSignature and Signers are the best known")
    lines.append("/// non-signing fields. Both answer false here.")
    lines.append(f"pub fn field_is_signing{s}(type_code: u32, field_code: u32) -> bool {{")
    lines.append("    let key: u32 = type_code * 256 + field_code")
    for (tcode, nth), name in sorted(by_key.items()):
        v = "true" if signing_by_key[(tcode, nth)] else "false"
        lines.append(f"    if key == {tcode * 256 + nth} {{ return {v} }}")
    lines.append("    false")
    lines.append("}")
    lines.append("")

    summary = (f"{len(by_key)} field names, "
               f"{len(types)} types, {len(tx_by_code)} transaction types, "
               f"{len(le_by_code)} ledger entry types, "
               f"{collisions} collisions kept first-wins")
    return "\n".join(lines), summary


XRPL_HEADER = [
    "/// GENERATED by crosscheck/gen_fields.py from the xrpl-py",
    "/// definitions. Do not edit by hand. Rerun the generator",
    "/// when the oracle's definitions change.",
    "///",
    "/// Batch B: the tables here are the codec's definitions.",
    "/// Field names, type names, transaction and ledger entry",
    "/// type names, and the per-type wire tables all generate",
    "/// from the one definitions source. A network delta (the",
    "/// Xahau definitions in Batch D) lands as a regeneration",
    "/// of this file, not as a rewrite of the decoder.",
]


def xahau_header(source):
    refused = sorted(n for n, c in WIRE_CLASS.items() if c == 8)
    lines = [
        "/// GENERATED by crosscheck/gen_fields.py from the pinned",
        "/// Xahau definitions. Do not edit by hand. Rerun the",
        "/// generator when the manifest pin changes.",
        "///",
        "/// Batch D.1: the Xahau protocol profile. These tables are",
        "/// the Xahau twin of `fields.blood`: field names, type",
        "/// names, transaction and ledger entry type names, the",
        "/// per-type wire tables, and the signing-field table, all",
        "/// generated from the one pinned Xahau definitions source",
        "/// named by the constants below. The decoder dispatches",
        "/// into these tables when the caller names the Xahau",
        "/// profile (see `Profile` in `decode.blood`). No prepare",
        "/// path accepts this profile in Batch D.1; that is D.2.",
        "///",
        "/// Type classification for this profile: every type the",
        "/// Xahau definitions name stands in the shared wire table,",
        "/// so no type stopped the generator. The class-8 (named,",
        "/// refused on the wire) types in this profile are: "
        + ", ".join(n for n in refused
                    if n in ("Number", "Done", "Issue", "LedgerEntry",
                             "Metadata", "NotPresent", "Transaction",
                             "Unknown", "Validation", "XChainBridge"))
        + ".",
        "/// The Xahau definitions lack Int32 and Int64 and no Xahau",
        "/// field references them, so this module emits no wire",
        "/// entry for either type.",
        "///",
        "/// Q1 stands OPEN for SOL: this pin names the main-xahau",
        "/// head definitions, not the xahau@4.3.0 / codec 2.3.1",
        "/// release definitions. The pin changes only on a",
        "/// recorded ruling.",
    ]
    return lines


def xahau_consts(source):
    return [
        "",
        f"pub const XAHAU_SOURCE_REPO: str = \"{source['repo']}\"",
        f"pub const XAHAU_SOURCE_REVISION: str = \"{source['revision']}\"",
        f"pub const XAHAU_SOURCE_FILE_SHA256: str = \"{source['file_sha256']}\"",
        f"pub const XAHAU_EMBEDDED_HASH: str = \"{source['embedded_hash']}\"",
    ]


def main():
    manifest_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MANIFEST
    with open(manifest_path) as fh:
        manifest = json.load(fh)

    # Resolve and verify every profile before writing anything.
    jobs = []
    for entry in manifest["profiles"]:
        source = entry["source"]
        if source["kind"] == "xrpl-py-module":
            from xrpl.core.binarycodec.definitions import definitions as mod
            path = os.path.join(os.path.dirname(mod.__file__),
                                "definitions.json")
            err = verify(path, source, entry["name"])
            if err:
                return refuse(err)
            from xrpl.core.binarycodec.definitions.definitions import \
                _DEFINITIONS as d
        elif source["kind"] == "file":
            path = os.path.join(HERE, source["file"])
            err = verify(path, source, entry["name"])
            if err:
                return refuse(err)
            d, _raw = load_definitions(path)
        else:
            return refuse(f"profile {entry['name']}: unknown source "
                          f"kind {source['kind']}")
        jobs.append((entry, d))

    for entry, d in jobs:
        if entry["name"] == "xrpl":
            header = XRPL_HEADER
            post = ()
        else:
            header = xahau_header(entry["source"])
            post = xahau_consts(entry["source"])
        text, summary = emit(d, entry["fn_suffix"], header, post)
        if text is None:
            return refuse(f"profile {entry['name']}: {summary}")
        out = os.path.join(ROOT, entry["output"])
        with open(out, "w") as fh:
            fh.write(text)
        print(f"{entry['output']}: {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
