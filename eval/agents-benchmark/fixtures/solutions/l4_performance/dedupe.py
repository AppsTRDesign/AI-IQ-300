"""Customer record helpers.

A record is a dict: {"id": int, "email": str, "name": str, "spent": float}

find_duplicates(records) -> list of [email, [ids...]] for every email (compared case-insensitively, surrounding
                            spaces ignored) used by more than one record; ids in input order; the list sorted by email
top_spenders(records, k) -> the k records with the highest "spent" (ties: smaller id first), highest first
merge(records)           -> one record per normalized email: the first record's id and name, "spent" summed,
                            email normalized; result in order of first appearance
"""
import heapq


def _norm(email):
    return email.strip().lower()


def find_duplicates(records):
    groups = {}
    for r in records:
        groups.setdefault(_norm(r["email"]), []).append(r["id"])
    return sorted([e, ids] for e, ids in groups.items() if len(ids) > 1)


def top_spenders(records, k):
    return heapq.nsmallest(k, records, key=lambda r: (-r["spent"], r["id"]))


def merge(records):
    out = {}
    for r in records:
        e = _norm(r["email"])
        if e in out:
            out[e]["spent"] = out[e]["spent"] + r["spent"]
        else:
            out[e] = {"id": r["id"], "email": e, "name": r["name"], "spent": r["spent"]}
    return list(out.values())
