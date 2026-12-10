"""Customer record helpers.

A record is a dict: {"id": int, "email": str, "name": str, "spent": float}

find_duplicates(records) -> list of [email, [ids...]] for every email (compared case-insensitively, surrounding
                            spaces ignored) used by more than one record; ids in input order; the list sorted by email
top_spenders(records, k) -> the k records with the highest "spent" (ties: smaller id first), highest first
merge(records)           -> one record per normalized email: the first record's id and name, "spent" summed,
                            email normalized; result in order of first appearance
"""


def _norm(email):
    return email.strip().lower()


def find_duplicates(records):
    out = []
    seen = []
    for r in records:
        e = _norm(r["email"])
        if e in seen:
            continue
        ids = [x["id"] for x in records if _norm(x["email"]) == e]
        if len(ids) > 1:
            out.append([e, ids])
        seen.append(e)
    return sorted(out)


def top_spenders(records, k):
    rs = list(records)
    result = []
    for _ in range(min(k, len(rs))):
        best = None
        for r in rs:
            if best is None or r["spent"] > best["spent"] or (r["spent"] == best["spent"] and r["id"] < best["id"]):
                best = r
        result.append(best)
        rs.remove(best)
    return result


def merge(records):
    out = []
    for r in records:
        e = _norm(r["email"])
        found = None
        for m in out:
            if m["email"] == e:
                found = m
        if found:
            found["spent"] = found["spent"] + r["spent"]
        else:
            out.append({"id": r["id"], "email": e, "name": r["name"], "spent": r["spent"]})
    return out
