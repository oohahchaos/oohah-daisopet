# -*- coding: utf-8 -*-
"""다이소 멍냥템(애개·애묘) 주간 자동 빌드.

1. 다이소몰 공식 검색(SearchGoods)에서 반려동물 용품·완구 키워드로 신상품을 찾는다.
   - 대분류 '반려동물' · newPdYn=Y(신상) · 판매중 · 5,000원 이하 · 숫자 품번
   - data/catalog.json 에 없는 품번이고, 같은 이름이 이미 없어야 한다
   - 사료·간식·영양제 등 식품과 용품이 아닌 카테고리는 제외
   - 의류는 기존 281종에서 대표 26종만 선별한 카테고리라 자동 추가에서 제외
2. 새 품목마다 다이소 CDN 사진을 받아 140×140 WebP Base64 썸네일을 만들어 data/thumbs.json 에 넣는다.
3. 종·목적 태그·행동 3단계 라벨·생애주기 참고 신호·팁을 붙여 data/catalog.json 에 추가하고
   site/index.html 을 다시 빌드한다(scripts/build_site.py).

사용: python3 scripts/weekly_update.py [--dry-run] [--max-new N]
"""
import base64
import io
import json
import os
import re
import sys
import time

import requests
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import build_site  # noqa: E402
import classify_pet  # noqa: E402

CATALOG = os.path.join(ROOT, "data", "catalog.json")
THUMBS = os.path.join(ROOT, "data", "thumbs.json")

SEARCH_URL = "https://www.daisomall.co.kr/ssn/search/SearchGoods"
CDN_BASE = "https://cdn.daisomall.co.kr"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S928N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36")
HEADERS = {
    "User-Agent": UA,
    "Referer": "https://www.daisomall.co.kr/",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
}
IMG_HEADERS = {
    "User-Agent": UA,
    "Referer": "https://www.daisomall.co.kr/",
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
}

PAGE_SIZE = 100
PAGES_NORMAL = 1
PAGES_BROAD = 3
MAX_NEW = 40
THUMB_SIZE = 140
THUMB_QUALITY = 50
SLEEP_BETWEEN = 0.15

# 용품 카테고리(중분류는 강아지/고양이/공통, 소분류는 아래만 받는다)
# 의류는 기존 281종에서 대표 26종만 선별해 둔 카테고리라 주간 자동 추가에서는 뺀다(사이즈 중복 방지).
ALLOWED_SMALL = {
    "완구", "미용케어", "액세서리", "배변위생",
    "리빙용품", "식기/급수기", "야외용품",
}

# 주간 신상 조회 키워드 (반려동물 완구·용품 중심)
KEYWORDS = [
    "강아지", "고양이", "강아지 장난감", "고양이 장난감", "강아지 완구", "고양이 완구",
    "반려동물", "반려견", "반려묘", "펫용품",
    "스크래처", "스크래쳐", "캣타워", "고양이 하우스", "터널",
    "낚시대", "낚싯대", "터그", "삑삑이", "노즈워크", "퍼즐", "간식 퍼즐",
    "배변패드", "배변봉투", "배변 매트", "고양이 모래", "두부 모래", "벤토나이트",
    "하네스", "리드줄", "목줄", "카시트", "포대기",
    "미용", "브러시", "빗", "슬리커", "발톱", "칫솔", "귀 세정",
    "식기", "급수기", "슬로우 식기", "방석", "쿠션", "매트",
    "의류", "우비", "신발", "양말", "모자", "목도리", "액세서리",
    "장난감", "완구", "펫",
]
BROAD_KEYWORDS = {"강아지", "고양이", "반려동물", "펫용품", "장난감", "완구", "펫", "미용"}


def norm_name(s):
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def cdn_url(img):
    img = (img or "").strip()
    if not img:
        return ""
    if re.match(r"^https?://", img):
        return img.replace("//img.daisomall.co.kr", "//cdn.daisomall.co.kr")
    if img.startswith("//"):
        return "https:" + img.replace("//img.daisomall.co.kr", "//cdn.daisomall.co.kr")
    return CDN_BASE + (img if img.startswith("/") else "/" + img)


def search(session, keyword, page):
    """SearchGoods 1페이지 → (totalSize, docs). 실패 시 예외."""
    r = session.post(
        SEARCH_URL,
        params={"searchTerm": keyword, "cntPerPage": PAGE_SIZE, "pageNum": page},
        headers=HEADERS,
        timeout=30,
    )
    if r.status_code != 200:
        raise RuntimeError("HTTP %s" % r.status_code)
    j = r.json()
    result = ((j or {}).get("resultSet") or {}).get("result") or []
    for g in result:
        docs = g.get("resultDocuments")
        if docs is not None:
            total = g.get("totalSize")
            try:
                total = int(total)
            except (TypeError, ValueError):
                total = len(docs)
            return total, docs
    return 0, []


def pick_candidate(d, existing_ids, existing_names):
    """검색 결과 1건이 새로 추가할 만한 멍냥템인지 판정."""
    pid = str(d.get("pdNo") or "").strip()
    if not pid or not pid.isdigit():          # B… 대용량/박스 품번 제외
        return None
    if pid in existing_ids:
        return None
    if d.get("soldOutYn") == "Y":
        return None
    if d.get("exhLargeCtgrNm") != "반려동물":
        return None
    if d.get("newPdYn") != "Y":                # 신상품만
        return None
    small = (d.get("exhSmallCtgrNm") or "").strip()
    if small not in ALLOWED_SMALL:
        return None
    try:
        price = int(d.get("pdPrc") or 0)
    except (TypeError, ValueError):
        return None
    if price <= 0 or price > 5000:
        return None
    name = (d.get("exhPdNm") or d.get("pdNm") or "").strip()
    if not name or norm_name(name) in existing_names:
        return None
    if classify_pet.EXCLUDE_FOOD.search(name):
        return None
    img = d.get("pdImgUrl") or ""
    if not img:
        return None
    mid = (d.get("exhMiddleCtgrNm") or "").strip()
    kw = d.get("keywdCn") or ""
    info = classify_pet.classify_new(name, kw, mid, small)
    try:
        rev = int(d.get("revwCnt") or 0)
    except (TypeError, ValueError):
        rev = 0
    try:
        rate = float(d.get("avgStscVal") or 0)
    except (TypeError, ValueError):
        rate = 0.0
    return {
        "id": pid,
        "name": name,
        "price": price,
        "cdn": cdn_url(img),
        "sp": info["sp"],
        "tags": info["tags"],
        "label": info["label"],
        "life": info["life"],
        "note": info["note"],
        "tip": info["tip"],
        "rev": rev,
        "rate": rate,
        "cls": small,
    }


def make_thumb(raw):
    """원본 이미지 바이트 → 140×140 흰 배경 WebP 바이트."""
    im = Image.open(io.BytesIO(raw))
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    im.thumbnail((THUMB_SIZE, THUMB_SIZE), Image.LANCZOS)
    canvas = Image.new("RGB", (THUMB_SIZE, THUMB_SIZE), (255, 255, 255))
    canvas.paste(im, ((THUMB_SIZE - im.width) // 2, (THUMB_SIZE - im.height) // 2))
    buf = io.BytesIO()
    canvas.save(buf, "WEBP", quality=THUMB_QUALITY, method=6)
    return buf.getvalue()


def fetch_thumb(session, url):
    r = session.get(url, headers=IMG_HEADERS, timeout=30)
    if r.status_code != 200 or len(r.content) < 800:
        raise RuntimeError("image HTTP %s (%d bytes)" % (r.status_code, len(r.content)))
    return make_thumb(r.content)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    dry_run = "--dry-run" in argv
    max_new = MAX_NEW
    if "--max-new" in argv:
        max_new = int(argv[argv.index("--max-new") + 1])

    data = json.load(open(CATALOG, encoding="utf-8"))
    items = data.setdefault("items", [])
    thumbs = json.load(open(THUMBS, encoding="utf-8")) if os.path.exists(THUMBS) else {}
    existing_ids = {str(it["id"]) for it in items}
    existing_names = {norm_name(it.get("name")) for it in items}

    sess = requests.Session()
    sess.headers.update(HEADERS)

    candidates = []
    seen = set()
    requests_ok = 0
    requests_err = 0
    errors = []
    for kw in KEYWORDS:
        pages = PAGES_BROAD if kw in BROAD_KEYWORDS else PAGES_NORMAL
        for page in range(1, pages + 1):
            try:
                total, docs = search(sess, kw, page)
                requests_ok += 1
            except Exception as e:  # 한 키워드 실패해도 나머지 계속
                requests_err += 1
                errors.append("search %s p%d: %s" % (kw, page, e))
                break
            for d in docs:
                cand = pick_candidate(d, existing_ids, existing_names)
                if not cand:
                    continue
                if cand["id"] in seen:
                    continue
                seen.add(cand["id"])
                cand["kw"] = kw
                candidates.append(cand)
            time.sleep(SLEEP_BETWEEN)
            if total <= page * PAGE_SIZE:
                break
        if len(candidates) >= max_new * 2:
            break

    added = []
    skipped_thumb = []
    for cand in candidates:
        if len(added) >= max_new:
            break
        pid = cand["id"]
        try:
            thumb = fetch_thumb(sess, cand["cdn"])
        except Exception as e:
            skipped_thumb.append({"id": pid, "name": cand["name"], "error": str(e)})
            continue
        if not dry_run:
            thumbs[pid] = base64.b64encode(thumb).decode("ascii")
        item = {
            "id": pid,
            "name": cand["name"],
            "price": cand["price"],
            "cdn": cand["cdn"],
            "sp": cand["sp"],
            "tags": cand["tags"],
            "label": cand["label"],
            "life": cand["life"],
            "note": cand["note"],
            "tip": cand["tip"],
            "rev": cand["rev"],
            "rate": cand["rate"],
            "cls": cand["cls"],
        }
        added.append(item)
        existing_ids.add(pid)
        existing_names.add(norm_name(cand["name"]))
        time.sleep(SLEEP_BETWEEN)

    if added and not dry_run:
        # 신규가 생긴 날짜(KST)로 builtAt 갱신
        kst_now = time.gmtime(time.time() + 9 * 3600)
        items.extend(added)
        data["builtAt"] = time.strftime("%Y-%m-%d", kst_now)
        with open(CATALOG, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
        with open(THUMBS, "w", encoding="utf-8") as f:
            json.dump(thumbs, f, ensure_ascii=False, indent=1)
            f.write("\n")

    build_info = None
    if not dry_run:
        build_info = build_site.build()

    summary = {
        "ok": requests_ok > 0,
        "dry_run": dry_run,
        "requests_ok": requests_ok,
        "requests_err": requests_err,
        "candidates": len(candidates),
        "added": len(added),
        "added_items": [
            {"id": it["id"], "name": it["name"], "price": it["price"],
             "sp": it["sp"], "tags": it["tags"], "label": it["label"], "life": it["life"]}
            for it in added
        ],
        "skipped_thumb": skipped_thumb,
        "total_items": len(items),
        "builtAt": data.get("builtAt"),
        "build": build_info,
        "errors": errors[:10],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0 if requests_ok > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
