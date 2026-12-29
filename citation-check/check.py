#!/usr/bin/env python3
"""引用硬校验：纯确定性代码，不调用大模型。
输入 JSON 列表，每条 {id?, doi, title, first_author, year}，doi 可空。
输出判决 通过/拒绝/待人工 + 五道门证据。
门1 存在 / 门2 一致 / 门3 未撤稿（自动）；门4 支持论断 / 门5 人读过（留人工字段）。
"""
import argparse, difflib, hashlib, json, re, sys, time, unicodedata
import urllib.parse, urllib.request, urllib.error
from pathlib import Path

BASE = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent)
CACHE = BASE / "cache"
# Windows consoles may default to cp1252/GBK and crash on Chinese output.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
MAILTO = "admin@liudianbee.com"
UA = f"citation-check/1.0 (mailto:{MAILTO})"

def fetch(url):
    CACHE.mkdir(exist_ok=True)
    key = hashlib.sha256(url.encode()).hexdigest()[:24]
    f = CACHE / f"{key}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    time.sleep(0.25)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode())
        out = {"status": 200, "data": data}
    except urllib.error.HTTPError as e:
        out = {"status": e.code, "data": None}
    except Exception as e:
        out = {"status": 0, "data": None, "error": str(e)}
    f.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out

def fetch_text(url):
    CACHE.mkdir(exist_ok=True)
    key = hashlib.sha256(url.encode()).hexdigest()[:24]
    f = CACHE / f"{key}.txt"
    if f.exists():
        return f.read_text(encoding="utf-8")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    time.sleep(0.25)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            txt = r.read().decode(errors="replace")
    except Exception as e:
        txt = f"ERROR: {e}"
    f.write_text(txt, encoding="utf-8")
    return txt

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("ł", "l").replace("’", "'")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def surname_norm(s):
    return norm(s).replace(" ", "")

def crossref_doi(doi):
    return fetch(f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='')}?mailto={MAILTO}")

def openalex_doi(doi):
    return fetch(f"https://api.openalex.org/works/https://doi.org/{urllib.parse.quote(doi, safe='/')}?mailto={MAILTO}")

def crossref_title(title):
    q = urllib.parse.urlencode({"query.bibliographic": title, "rows": 5, "mailto": MAILTO})
    return fetch(f"https://api.crossref.org/works?{q}")

def openalex_title(title):
    q = urllib.parse.urlencode({"search": title, "per-page": 5, "mailto": MAILTO})
    return fetch(f"https://api.openalex.org/works?{q}")

def arxiv_lookup(aid):
    txt = fetch_text(f"https://export.arxiv.org/api/query?id_list={urllib.parse.quote(aid)}")
    if txt.startswith("ERROR") or "<entry>" not in txt:
        return None
    title = re.search(r"<entry>.*?<title>(.*?)</title>", txt, re.S)
    author = re.search(r"<author>\s*<name>(.*?)</name>", txt, re.S)
    published = re.search(r"<published>(\d{4})", txt)
    return {
        "title": re.sub(r"\s+", " ", title.group(1)).strip() if title else "",
        "first_author": author.group(1).strip().split()[-1] if author else "",
        "year": int(published.group(1)) if published else None,
    }

def cr_fields(msg):
    titles = msg.get("title") or [""]
    authors = msg.get("author") or []
    first = ""
    if authors:
        first = authors[0].get("family") or (authors[0].get("name") or "").split()[-1:] and (authors[0].get("name") or "").split()[-1] or ""
    years = []
    for k in ("published", "published-online", "published-print", "issued"):
        try:
            years.append(msg[k]["date-parts"][0][0])
        except Exception:
            pass
    retracted = False
    for u in msg.get("update-to") or []:
        if "retract" in (u.get("type") or ""):
            retracted = True
    rel = msg.get("relation") or {}
    if rel.get("is-retracted-by"):
        retracted = True
    return {"title": titles[0], "first_author": first, "years": sorted(set(years)), "retracted": retracted}

def oa_fields(w):
    authors = w.get("authorships") or []
    first = ""
    if authors:
        name = (authors[0].get("author") or {}).get("display_name") or ""
        # OpenAlex 有时是「姓, 名」格式
        first = name.split(",")[0].strip() if "," in name else (name.split()[-1] if name else "")
    return {"title": w.get("title") or w.get("display_name") or "",
            "first_author": first,
            "years": [w["publication_year"]] if w.get("publication_year") else [],
            "retracted": bool(w.get("is_retracted"))}

def check_one(item):
    doi = (item.get("doi") or "").strip()
    title = item.get("title") or ""
    author = item.get("first_author") or ""
    year = item.get("year")
    gates = {}
    found = None; source = ""

    # 门1 存在
    if doi.lower().startswith("arxiv:"):
        found = arxiv_lookup(doi.split(":", 1)[1])
        if found:
            found = {"title": found["title"], "first_author": found["first_author"],
                     "years": [found["year"]] if found["year"] else [], "retracted": False}
            source = "arXiv API"
    elif doi:
        r = crossref_doi(doi)
        if r["status"] == 200 and r["data"]:
            found = cr_fields(r["data"]["message"]); source = "CrossRef"
        else:
            r2 = openalex_doi(doi)
            if r2["status"] == 200 and r2["data"]:
                found = oa_fields(r2["data"]); source = "OpenAlex（CrossRef 无此 DOI）"
    else:
        # 无 DOI：标题双库
        best = None
        r = crossref_title(title)
        if r["status"] == 200 and r["data"]:
            for it in r["data"]["message"].get("items", []):
                f = cr_fields(it)
                sim = difflib.SequenceMatcher(None, norm(title), norm(f["title"])).ratio()
                if best is None or sim > best[0]:
                    best = (sim, f, "CrossRef 标题检索")
        r = openalex_title(title)
        if r["status"] == 200 and r["data"]:
            for w in r["data"].get("results", []):
                f = oa_fields(w)
                sim = difflib.SequenceMatcher(None, norm(title), norm(f["title"])).ratio()
                if best is None or sim > best[0]:
                    best = (sim, f, "OpenAlex 标题检索")
        if best and best[0] >= 0.9:
            found = best[1]; source = best[2]
        gates["title_search_best_similarity"] = round(best[0], 3) if best else None

    if not found:
        gates["gate1_existence"] = "双库均无匹配" if not doi else f"DOI 在 CrossRef/OpenAlex 均未解析"
        return verdict(item, "待人工", gates, "查不到不能判虚构，转人工核查（查知网/万方/出版社页）")

    gates["gate1_existence"] = f"{source} 解析成功：{found['title'][:120]}"

    # 门3 撤稿（先于一致性，撤稿直接拒绝）
    retracted = found.get("retracted", False)
    if doi and not doi.lower().startswith("arxiv:"):
        r2 = openalex_doi(doi)
        if r2["status"] == 200 and r2["data"] and r2["data"].get("is_retracted"):
            retracted = True
    gates["gate3_retraction"] = "已撤稿" if retracted else "未见撤稿标记"
    if retracted:
        return verdict(item, "拒绝", gates, "该文献已被撤稿，不得引用")

    # 门2 一致
    sim = difflib.SequenceMatcher(None, norm(title), norm(found["title"])).ratio()
    # 引用时省副标题是正常著录：期望题名是实际题名的前缀/子串也算一致
    nt, nf = norm(title), norm(found["title"])
    containment = len(nt) >= 8 and (nf.startswith(nt) or nt in nf)
    title_ok = sim >= 0.9 or containment
    author_ok = surname_norm(author) == surname_norm(found["first_author"]) if author and found["first_author"] else False
    year_ok = any(abs(y - year) <= 1 for y in found["years"]) if year and found["years"] else False
    gates["gate2_consistency"] = {
        "title_similarity": round(sim, 3), "title_ok": title_ok,
        "expected_author": author, "found_author": found["first_author"], "author_ok": author_ok,
        "expected_year": year, "found_years": found["years"], "year_ok": year_ok,
    }
    if title_ok and author_ok and year_ok:
        return verdict(item, "通过", gates, "前3道门全过；门4证据片段、门5阅读签名待人工补")
    bad = [n for n, ok in (("题名", title_ok), ("第一作者", author_ok), ("年份", year_ok)) if not ok]
    return verdict(item, "拒绝", gates, f"DOI 能解析但{'/'.join(bad)}对不上（张冠李戴或著录错误）")

def verdict(item, v, gates, note):
    return {"id": item.get("id"), "doi": item.get("doi"), "title": item.get("title"),
            "verdict": v, "gates": gates,
            "gate4_evidence_snippet": "", "gate5_read_signature": "",
            "gate45_status": "待人工", "note": note}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="输入 JSON（列表）")
    ap.add_argument("-o", "--output", default=str(BASE / "results.json"))
    args = ap.parse_args()
    items = json.loads(Path(args.input).read_text(encoding="utf-8"))
    results = []
    for it in items:
        r = check_one(it)
        results.append(r)
        print(f"{r['id']}: {r['verdict']} — {r['note']}")
    Path(args.output).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    from collections import Counter
    print(Counter(r["verdict"] for r in results))

if __name__ == "__main__":
    main()
