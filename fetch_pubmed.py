#!/usr/bin/env python3
"""Fetch all PubMed records for the configured journals in a date window.

Usage:
    python3 fetch_pubmed.py 2025/12/01 2026/11/28 out/candidates.json

Writes a JSON list of {pmid, journal, tier, date, title, abstract, doi, pmcid, pubtypes, url}.
Standard library only.
"""
import json
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception:
            time.sleep(2 + attempt * 3)
    raise RuntimeError(url)


def search(ta, start, end):
    term = f'"{ta}"[ta] AND {start}:{end}[dp]'
    q = urllib.parse.urlencode({"db": "pubmed", "term": term, "retmode": "json", "retmax": 2000})
    return json.loads(get(BASE + "esearch.fcgi?" + q))["esearchresult"]["idlist"]


def fetch(ids):
    out = []
    for i in range(0, len(ids), 150):
        q = urllib.parse.urlencode({"db": "pubmed", "id": ",".join(ids[i:i + 150]), "retmode": "xml"})
        root = ET.fromstring(get(BASE + "efetch.fcgi?" + q))
        for art in root.findall(".//PubmedArticle"):
            pmid = art.findtext(".//PMID")
            title = "".join(art.find(".//ArticleTitle").itertext()) if art.find(".//ArticleTitle") is not None else ""
            abstract = " ".join(
                ((a.get("Label") + ": ") if a.get("Label") else "") + "".join(a.itertext())
                for a in art.findall(".//Abstract/AbstractText")
            )
            # Only the article's own IDs (PubmedData/ArticleIdList), not those in its reference list.
            ids_ = {x.get("IdType"): x.text for x in art.findall("./PubmedData/ArticleIdList/ArticleId")}
            pd = art.find(".//JournalIssue/PubDate")
            date = " ".join(filter(None, [pd.findtext("Year"), pd.findtext("Month")])) if pd is not None else ""
            if not date and pd is not None:
                date = pd.findtext("MedlineDate") or ""
            out.append({
                "pmid": pmid,
                "date": date,
                "title": title,
                "abstract": abstract,
                "doi": ids_.get("doi"),
                "pmcid": ids_.get("pmc"),
                "pubtypes": [p.text for p in art.findall(".//PublicationType")],
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            })
        time.sleep(0.4)
    return out


def main():
    start, end, dest = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    rows = []
    for tier in ("tier_1", "tier_2"):
        for j in cfg["sources"][tier]:
            if not j.get("pubmed_ta"):
                continue
            ids = search(j["pubmed_ta"], start, end)
            recs = fetch(ids) if ids else []
            for r in recs:
                r["journal"], r["tier"] = j["name"], tier
            rows.extend(recs)
            print(f"{j['name']}: {len(recs)}", file=sys.stderr)
            time.sleep(0.4)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"total {len(rows)} -> {dest}", file=sys.stderr)


if __name__ == "__main__":
    main()
