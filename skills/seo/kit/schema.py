"""Structured data (JSON-LD) made without a mistake, and what a page already has checked against what search results need.
Usage: make <kind> key=value ... [--into page.html]  |  check <http://address or file or folder>  |  kinds

make prints the <script> block, or puts it into the page's head with --into (an older block of the same kind is replaced). Lists: "a; b".
Deeper keys with a point: address.street=... offers.price=... Hours: hours="Mo-Fr 09:00-18:00; Sa 10:00-14:00". Questions: faq="Question? | Answer".
Only what is really on the page may stand here; ratings only from real, visible reviews.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

PLACE = (["name", "address"], ["telephone", "openingHoursSpecification", "geo", "url", "image", "priceRange"])
# kind: (needed for a richer result, good to have)
KINDS = {
    "LocalBusiness": PLACE, "Organization": (["name", "url"], ["logo", "sameAs", "contactPoint"]), "WebSite": (["name", "url"], ["alternateName"]),
    "Product": (["name", "image", "offers"], ["description", "brand", "sku", "gtin", "aggregateRating", "review"]),
    "Offer": (["price", "priceCurrency"], ["availability", "url"]),
    "Article": (["headline", "image", "datePublished", "author"], ["dateModified", "publisher"]), "BreadcrumbList": (["itemListElement"], []),
    "FAQPage": (["mainEntity"], []), "Event": (["name", "startDate", "location"], ["endDate", "offers", "image", "organizer", "eventStatus"]),
    "Recipe": (["name", "image"], ["recipeIngredient", "recipeInstructions", "totalTime", "recipeYield", "author"]),
    "JobPosting": (["title", "description", "datePosted", "hiringOrganization", "jobLocation"], ["validThrough", "employmentType", "baseSalary"]),
    "VideoObject": (["name", "thumbnailUrl", "uploadDate"], ["description", "duration", "contentUrl"]),
    "Course": (["name", "description"], ["provider"]), "SoftwareApplication": (["name", "offers"], ["applicationCategory", "operatingSystem", "aggregateRating"]),
    "Person": (["name"], ["jobTitle", "url", "sameAs", "worksFor"]), "Service": (["name", "provider"], ["areaServed", "offers"]),
}
LOCAL = ("Restaurant", "CafeOrCoffeeShop", "Bakery", "Store", "Florist", "Hotel", "Dentist", "MedicalClinic", "Physician", "BeautySalon", "HairSalon", "ExerciseGym", "RealEstateAgent",
         "LegalService", "Attorney", "AutoRepair", "Electrician", "Plumber", "VeterinaryCare", "TravelAgency", "AccountingService")
KINDS |= {k: PLACE for k in LOCAL} | {"NewsArticle": KINDS["Article"], "BlogPosting": KINDS["Article"]}
SHORT = {"phone": "telephone", "address.street": "address.streetAddress", "address.city": "address.addressLocality", "address.region": "address.addressRegion",
         "address.zip": "address.postalCode", "address.country": "address.addressCountry", "price": "offers.price", "currency": "offers.priceCurrency", "stock": "offers.availability",
         "lat": "geo.latitude", "lng": "geo.longitude", "social": "sameAs", "date": "datePublished", "updated": "dateModified", "start": "startDate", "end": "endDate",
         "ingredients": "recipeIngredient", "place": "location.name"}
INNER = {"address": "PostalAddress", "geo": "GeoCoordinates", "offers": "Offer", "location": "Place", "brand": "Brand", "publisher": "Organization", "provider": "Organization",
         "hiringOrganization": "Organization", "organizer": "Organization", "jobLocation": "Place", "contactPoint": "ContactPoint", "worksFor": "Organization"}
DAYS = dict(zip(("mo", "tu", "we", "th", "fr", "sa", "su"), ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")))


def hours(text: str) -> list[dict]:
    out, names = [], list(DAYS)
    for part in filter(None, (x.strip() for x in text.split(";"))):
        m = re.fullmatch(r"([A-Za-z]{2})(?:\s*-\s*([A-Za-z]{2}))?\s+(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", part)
        if not m or m[1].lower() not in names or (m[2] and m[2].lower() not in names):
            raise SystemExit(f'hours not understood: "{part}" (write "Mo-Fr 09:00-18:00"; days Mo Tu We Th Fr Sa Su)')
        a, b = names.index(m[1].lower()), names.index((m[2] or m[1]).lower())
        out.append({"@type": "OpeningHoursSpecification", "dayOfWeek": [DAYS[names[i % 7]] for i in range(a, (b if b >= a else b + 7) + 1)], "opens": m[3].zfill(5), "closes": m[4].zfill(5)})
    return out


def make(kind: str, pairs: list[str]) -> dict:
    real = next((k for k in KINDS if k.lower() == kind.lower()), "")
    if not real:
        raise SystemExit(f"unknown kind {kind}; known: {', '.join(KINDS)}")
    d: dict = {"@context": "https://schema.org", "@type": real}
    for pair in pairs:
        k, eq, v = pair.partition("=")
        if not eq:
            raise SystemExit(f'"{pair}" is no key=value')
        k, v = SHORT.get(k.strip(), k.strip()), v.strip()
        if k == "hours":
            d["openingHoursSpecification"] = hours(v)
        elif k == "faq":
            d.setdefault("mainEntity", []).append({"@type": "Question", "name": v.partition("|")[0].strip(), "acceptedAnswer": {"@type": "Answer", "text": v.partition("|")[2].strip()}})
        elif k in ("crumb", "crumbs"):  # "Home > https://x/; Menu > https://x/menu"
            for x in v.split(";"):
                n, _, u = x.partition(">")
                rows = d.setdefault("itemListElement", [])
                rows.append({"@type": "ListItem", "position": len(rows) + 1, "name": n.strip(), **({"item": u.strip()} if u.strip() else {})})
        elif k == "author":
            d[k] = {"@type": "Person", "name": v}
        elif k in ("brand", "publisher", "provider", "hiringOrganization", "organizer", "worksFor"):
            d[k] = {"@type": INNER[k], "name": v}
        elif k == "steps":
            d["recipeInstructions"] = [{"@type": "HowToStep", "text": x.strip()} for x in v.split(";") if x.strip()]
        else:
            at, *rest = k.split(".")
            if k == "offers.availability":
                v = "https://schema.org/" + ({"yes": "InStock", "no": "OutOfStock", "in": "InStock", "out": "OutOfStock"}.get(v.lower(), v.rsplit("/", 1)[-1]))
            val = [x.strip() for x in v.split(";") if x.strip()] if ";" in v or at in ("sameAs", "recipeIngredient") else v
            if rest:
                d.setdefault(at, {"@type": INNER.get(at, "Thing")})[".".join(rest)] = val
            else:
                d[at] = val
    return d


def wrong(d: dict, where: str = "") -> list[tuple[int, str]]:
    kind = d.get("@type")
    kind = kind[0] if isinstance(kind, list) and kind else kind
    out = []
    if not kind:
        return [(1, "no @type")]
    need, good = KINDS.get(str(kind), ([], []))
    out += [(1, f"{kind}: {k} is missing") for k in need if not d.get(k)]
    out += [(3, f"{kind}: {k} would help") for k in good if not d.get(k)]
    for k, v in d.items():
        for x in v if isinstance(v, list) else [v]:
            if isinstance(x, dict) and "@type" in x:
                out += wrong(x)
            if isinstance(x, str) and k in ("url", "image", "logo", "item", "thumbnailUrl", "contentUrl") and not re.match(r"https?://", x):
                out.append((1, f"{kind}: {k} must be a full address (https://...): {x[:50]}"))
            if isinstance(x, str) and (k.startswith("date") or k in ("startDate", "endDate", "uploadDate", "validThrough")) and not re.match(r"\d{4}-\d{2}-\d{2}", x):
                out.append((1, f"{kind}: {k} must be written 2026-12-31 or 2026-12-31T19:00+03:00: {x}"))
            if k == "price" and not re.fullmatch(r"\d+(\.\d+)?", str(x)):
                out.append((1, f"{kind}: price is a bare number with a point: {x}"))
            if k == "priceCurrency" and not re.fullmatch(r"[A-Z]{3}", str(x)):
                out.append((1, f"{kind}: currency in three letters (TRY, EUR, USD): {x}"))
            if k == "telephone" and not str(x).startswith("+"):
                out.append((3, f"{kind}: telephone with the country code (+90 ...)"))
    if isinstance(r := d.get("aggregateRating"), dict) and not (r.get("ratingValue") and (r.get("ratingCount") or r.get("reviewCount"))):
        out.append((1, f"{kind}: aggregateRating needs ratingValue and ratingCount"))
    return list(dict.fromkeys(out))


def block(d: dict) -> str:
    return '<script type="application/ld+json">\n' + json.dumps(d, ensure_ascii=False, indent=2).replace("</", "<\\/") + "\n</script>"


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain or plain[0] not in ("make", "check", "kinds") or len(plain) < 2 and plain[0] != "kinds":
        print(__doc__)
        raise SystemExit(2)
    if plain[0] == "kinds":
        for k, (need, good) in KINDS.items():
            print(f"{k}: needs {', '.join(need)}" + (f"; good: {', '.join(good)}" if good else ""))
        return
    if plain[0] == "check":
        rows = []
        for p in wk.load(plain[1], int(o.get("max", 40))):
            rows += [(1, f"cannot be read: {e}", f"{p.where}:{ln}", "broken JSON (a comma, a quote); make it again") for ln, e in p.ld_bad]
            for d in p.ld:
                if isinstance(d, dict):
                    rows += [(w, t, p.where, "add it when it is true and stands on the page") for w, t in wrong(d)]
                    print(f"{p.where}: {d.get('@type')}")
            if not p.ld and not p.ld_bad:
                print(f"{p.where}: none")
        wk.report(rows)
        print("\nnothing wrong" if not any(r[0] == 1 for r in rows) else "")
        return
    d = make(plain[1], plain[2:])
    if into := o.get("into"):
        f = Path(into)
        html = f.read_text(encoding="utf-8")
        old = [m for m in re.finditer(r'(?s)\s*<script type="application/ld\+json">(.*?)</script>', html) if f'"{d["@type"]}"' in m[1].split("\n  \"", 3)[-1] or re.search(rf'"@type":\s*"{d["@type"]}"', m[1][:200])]
        for m in reversed(old):
            html = html[:m.start()] + html[m.end():]
        if "</head>" not in html:
            raise SystemExit(f"{into} has no </head>")
        f.write_text(html.replace("</head>", block(d) + "\n</head>", 1), encoding="utf-8")
        print(f"{d['@type']} written into {into}" + (" (the older one replaced)" if old else ""))
    else:
        print(block(d))
    for w, t in wrong(d):
        print(("MISSING: " if w == 1 else "would help: ") + t)


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
