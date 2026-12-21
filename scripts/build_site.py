# -*- coding: utf-8 -*-
"""data/catalog.json + data/thumbs.json → site/index.html

- templates/index.template.html 의 __CATALOG_JSON__ 자리에 카탈로그 JSON을 넣는다.
- 각 품목의 imageUrl 은 data/thumbs.json 의 {품번: base64 WebP} 를 Data URI 로 내장한다.
- builtAt 은 catalog.json 값을 그대로 반영한다.

사용: python3 scripts/build_site.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG = os.path.join(ROOT, "data", "catalog.json")
THUMBS = os.path.join(ROOT, "data", "thumbs.json")
TEMPLATE = os.path.join(ROOT, "templates", "index.template.html")
OUT = os.path.join(ROOT, "site", "index.html")
PLACEHOLDER = "__CATALOG_JSON__"


def build():
    data = json.load(open(CATALOG, encoding="utf-8"))
    thumbs = json.load(open(THUMBS, encoding="utf-8")) if os.path.exists(THUMBS) else {}
    items = data.get("items", [])
    out_items = []
    missing_thumbs = []
    for it in items:
        pid = str(it["id"])
        b64 = thumbs.get(pid, "")
        if b64:
            image_url = "data:image/webp;base64," + b64
        else:
            missing_thumbs.append(pid)
            image_url = it.get("cdn", "")
        out_items.append({
            "id": pid,
            "name": it["name"],
            "price": int(it["price"]),
            "imageUrl": image_url,
            "cdn": it.get("cdn", ""),
            "sp": it.get("sp", "both"),
            "tags": it.get("tags", []),
            "label": str(it.get("label", "1")),
            "note": it.get("note", ""),
            "tip": it.get("tip", ""),
            "life": it.get("life", ""),
            "rev": int(it.get("rev", 0) or 0),
            "rate": float(it.get("rate", 0) or 0),
            "cls": it.get("cls", ""),
        })
    catalog = {
        "builtAt": data.get("builtAt", ""),
        "count": len(out_items),
        "source": data.get("source", "https://www.daisomall.co.kr/ssn/search/SearchGoods"),
        "items": out_items,
    }
    payload = json.dumps(catalog, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    tpl = open(TEMPLATE, encoding="utf-8").read()
    if tpl.count(PLACEHOLDER) != 1:
        raise SystemExit("template placeholder count != 1: %d" % tpl.count(PLACEHOLDER))
    built_at = str(data.get("builtAt") or "").replace("-", ".")
    html = tpl.replace(PLACEHOLDER, payload).replace("__BUILT_AT__", built_at)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    return {
        "items": len(out_items),
        "payload_bytes": len(payload),
        "html_bytes": os.path.getsize(OUT),
        "missing_thumbs": missing_thumbs,
    }


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False))
