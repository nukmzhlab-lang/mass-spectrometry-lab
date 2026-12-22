"""Update data/publications.json from ORCID, enriched with Crossref metadata.

Papers listed in data/publications_manual.json that are not on ORCID are
kept, so an incomplete ORCID record never shrinks the list.

Run by GitHub Actions before each build and once a week.
If ORCID cannot be reached, the existing data/publications.json is kept,
so the site still builds.

Usage: python scripts/fetch_publications.py [ORCID_ID]
"""
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "publications.json"
MANUAL = ROOT / "data" / "publications_manual.json"
CONFIG = ROOT / "hugo.toml"
EXTRA = ROOT / "data" / "publications_extra.yaml"
UA = "nuk-ms-lab-website/1.0 (publication list updater)"


def get_json(url, accept="application/json"):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def orcid_id():
    if len(sys.argv) > 1:
        return sys.argv[1]
    m = re.search(r'orcid\s*=\s*"([0-9X-]+)"', CONFIG.read_text(encoding="utf-8"))
    return m.group(1)


def excluded_dois():
    # Minimal reader for the "exclude_dois" list in publications_extra.yaml
    text = EXTRA.read_text(encoding="utf-8")
    m = re.search(r"^exclude_dois:\s*\[(.*?)\]", text, re.M)
    if m:
        return {d.strip().strip("'\"").lower() for d in m.group(1).split(",") if d.strip()}
    block = re.search(r"^exclude_dois:\s*\n((?:\s+-.*\n)+)", text, re.M)
    if not block:
        return set()
    return {l.strip()[1:].strip().strip("'\"").lower() for l in block.group(1).splitlines()}


def initials(given):
    parts = re.split(r"[\s-]+", given.strip())
    return " ".join(p[0] + "." for p in parts if p)


def crossref(doi):
    try:
        msg = get_json("https://api.crossref.org/works/" + urllib.parse.quote(doi))["message"]
    except Exception as e:  # noqa: BLE001
        print(f"  crossref failed for {doi}: {e}")
        return {}
    authors = []
    for a in msg.get("author", []):
        if "family" in a:
            authors.append(f"{a['family']}, {initials(a.get('given', ''))}".strip(", "))
        elif "name" in a:
            authors.append(a["name"])
    journal = (msg.get("short-container-title") or msg.get("container-title") or [""])[0]
    return {
        "title": (msg.get("title") or [""])[0],
        "authors": "; ".join(authors),
        "journal": journal,
        "volume": msg.get("volume", ""),
        "pages": msg.get("page") or msg.get("article-number", ""),
    }


def norm(text):
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def merge_manual(items):
    """Add manual entries that do not match any ORCID item."""
    manual = json.loads(MANUAL.read_text(encoding="utf-8")).get("items", [])
    keys = []
    for it in items:
        keys.append((norm(it.get("title"))[:60], norm(str(it.get("pages", ""))), it.get("year")))
    extra = []
    for m in manual:
        c = norm(m.get("citation"))
        hit = False
        for title, pages, year in keys:
            if title and len(title) > 20 and title in c:
                hit = True
            elif pages and len(pages) >= 5 and pages in c and year == m.get("year"):
                hit = True
            if hit:
                break
        if not hit:
            extra.append(m)
    return items + extra


def write(items, source):
    items.sort(key=lambda x: (x.get("year") or 0), reverse=True)
    OUT.write_text(
        json.dumps(
            {"source": source, "updated": time.strftime("%Y-%m-%d"), "items": items},
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    print(f"wrote {len(items)} works to {OUT}")


def main():
    oid = orcid_id()
    try:
        works = get_json(f"https://pub.orcid.org/v3.0/{oid}/works")
    except Exception as e:  # noqa: BLE001
        print(f"ORCID not reachable ({e}); using the manual list only")
        write(merge_manual([]), "manual")
        return
    skip = excluded_dois()
    items, seen = [], set()
    for group in works.get("group", []):
        s = group["work-summary"][0]
        if s.get("type") not in (None, "journal-article", "review", "article"):
            continue
        doi = ""
        for ext in group.get("external-ids", {}).get("external-id", []):
            if ext.get("external-id-type") == "doi":
                doi = ext.get("external-id-value", "").lower().strip()
                break
        title = ((s.get("title") or {}).get("title") or {}).get("value", "")
        key = doi or title.lower()
        if not key or key in seen or doi in skip:
            continue
        seen.add(key)
        year = (((s.get("publication-date") or {}).get("year")) or {}).get("value")
        item = {
            "year": int(year) if year else None,
            "title": title,
            "journal": ((s.get("journal-title") or {}).get("value", "")),
            "doi": doi,
        }
        if doi:
            item.update({k: v for k, v in crossref(doi).items() if v})
            time.sleep(0.2)
        items.append(item)
    orcid_count = len(items)
    items = merge_manual(items)
    print(f"ORCID works: {orcid_count}; added from manual list: {len(items) - orcid_count}")
    write(items, f"ORCID {oid} + manual list")

if __name__ == "__main__":
    main()
