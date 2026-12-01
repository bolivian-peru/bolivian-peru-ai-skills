#!/usr/bin/env python3
"""Replace identifier columns of a CSV with keyed hashes (HMAC-SHA256) before any analysis.

Usage:
  DRD_HASH_KEY=<secret, 16+ characters> python3 -I scripts/hash_ids.py --in raw.csv --out hashed.csv \
      --columns account_id,attempt_id,card_fingerprint,ip_hash,device_hash

Reads one CSV, never calls a network and writes only --out. The key comes from the environment and is never
written or printed; keep it outside the work folder. Use the same key for every table of one export so joins still
work, and a new key for the next export if outputs may leave the team. Empty values stay empty.
Exit codes: 0 done, 1 usage (no key, same path), 2 data contract (missing column).
"""
import argparse
import csv
import importlib.util
import os
import sys

sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location(
    "drd_common", os.path.join(os.path.dirname(os.path.abspath(__file__)), "drd_common.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--in", dest="src", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--columns", required=True, help="comma list of columns to hash")
    p.add_argument("--key-env", default="DRD_HASH_KEY", help="environment variable that holds the key")
    a = p.parse_args(argv)
    key = os.environ.get(a.key_env, "")
    if len(key) < 16:
        print("set %s to a secret of at least 16 characters" % a.key_env, file=sys.stderr)
        return C.EXIT_USAGE
    if os.path.abspath(a.src) == os.path.abspath(a.out):
        print("--out must differ from --in", file=sys.stderr)
        return C.EXIT_USAGE
    columns = [c.strip() for c in a.columns.split(",") if c.strip()]
    with open(a.src, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        missing = [c for c in columns if c not in fields]
        if missing:
            print("data contract: missing column(s) %s" % ", ".join(missing), file=sys.stderr)
            return C.EXIT_CONTRACT
        rows = [dict(r, **{c: C.hmac_id(r[c], key) for c in columns}) for r in reader]
    with open(a.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("hashed %d row(s), column(s): %s" % (len(rows), ", ".join(columns)))
    return C.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
