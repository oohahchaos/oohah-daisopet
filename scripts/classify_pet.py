# -*- coding: utf-8 -*-
"""다이소 멍냥템(애개·애묘) 분류 규칙.

- 종: dog(강아지) / cat(고양이) / both(공통) — 다이소몰 중분류(exhMiddleCtgrNm)
- 목적 태그(§2·§6-4 목적별 4칩):
    nose  혼자 놀기(노즈워크)
    chew  이갈이
    hunt  사냥놀이
    care  털·위생 케어
  산책·외출 용품(하네스·의류·액세서리·야외용품)은 목적 칩 없이 '전체'에만 노출한다.
- 행동 3단계 라벨(§6-1):
    1  상품 설명상 별도 주의 표시 없음
    2  보호자 감독하에 사용      — 봉제·파손 시 솜·내부 부품 확인 필요
    3  보관 분리 권장            — 분리 가능 부품 · 삼킴 위험
  '아기집 OK'·'안전' 같은 단정 표현은 쓰지 않는다.
- 생애주기 '참고 안내 모드'(§6-2): 거르지 않고 17종(281종 기준)에만 참고 표시.
    feather  방울·깃털 10종 (고양이 완구 7 + 공통 액세서리 3)
    catnip   캣닢 3종 (고양이)
    rope     로프·치실 4종 (강아지)
  생애주기 '참고'는 상품 표기가 아니라 상품명·재질 근거 + 일반 돌봄 기준이다.
"""
import re

LABELS = {
    "1": {
        "name": "상품 설명상 별도 주의 표시 없음",
        "short": "별도 주의 표시 없음",
        "evidence": "",
        "desc": "상품 설명에 별도 주의 표시가 없다는 뜻이에요. 인증이나 아기용 완구라는 뜻은 아니에요.",
    },
    "2": {
        "name": "보호자 감독하에 사용",
        "short": "보호자 감독",
        "evidence": "봉제·파손 시 솜·내부 부품 확인 필요",
        "desc": "봉제·파손 시 솜·내부 부품을 확인하고, 보호자가 지켜보는 자리에서 사용해요.",
    },
    "3": {
        "name": "보관 분리 권장",
        "short": "보관 분리 권장",
        "evidence": "분리 가능 부품 · 삼킴 위험",
        "desc": "방울·깃털·구슬·끈처럼 아기가 주워 먹거나 감길 수 있는 부품이 있어요. 놀이 후 분리 보관하세요.",
    },
}

# 목적 코드 → 칩 표시 이름
PURPOSES = [
    ("all", "전체"),
    ("nose", "혼자 놀기(노즈워크)"),
    ("chew", "이갈이"),
    ("hunt", "사냥놀이"),
    ("care", "털·위생 케어"),
]
PURPOSE_LABEL = {
    "nose": "혼자 놀기(노즈워크)",
    "chew": "이갈이",
    "hunt": "사냥놀이",
    "care": "털·위생 케어",
}

# 생애주기 참고 신호 → 표시 이름 / 안내
LIFE = {
    "feather": {
        "name": "방울·깃털",
        "note": "분리 가능 부품 · 삼킴 위험",
    },
    "catnip": {
        "name": "캣닢",
        "note": "어린 고양이는 아직 반응이 약할 수 있어요",
    },
    "rope": {
        "name": "로프·치실",
        "note": "🦷 유치 교체기엔 씹는 강도를 지켜봐 주세요 (일반 돌봄 메모)",
    },
}

# 281종 실측(§6-2, 2026-12-19 3자 확정) — 17종 품번
LIFE_BY_ID = {}
for _pid in ("10313261", "1070539", "10227291", "1070540"):
    LIFE_BY_ID[_pid] = "rope"
for _pid in ("1082747", "1082748", "1053939", "1060425", "1060423", "1052050",
             "10098761", "1060430", "1072861", "1052048"):
    LIFE_BY_ID[_pid] = "feather"
for _pid in ("1053703", "1053702", "1053700"):
    LIFE_BY_ID[_pid] = "catnip"

# ③ 보관 분리 권장 — 분리 가능한 부품/끈이 이름·설명에 있는 경우
SEP_RE = re.compile(
    r"방울|깃털|구슬|보석|참 장식|체인|고리|댕기|핀 장식|리본|로프|치실|실·끈|실이 풀리|"
    r"리필|나비|와이어|미끼"
)
# ② 보호자 감독하에 사용 — 봉제·솜, 발성 장치, 라텍스, 비닐, 작은 도구·작은 크기
SUP_RE = re.compile(
    r"봉제|솜|삑삑이|발성|라텍스|바스락|비닐|인형|통통|가위|칼날|칫솔|면봉|"
    r"워터 매트|작은 공|작은|미니|물놀이|미끄럼|미끄러"
)

# 주간 신상 수집에서 거르는 품목 (식품·영양제 등 용품이 아닌 것)
EXCLUDE_FOOD = re.compile(
    r"사료|간식|트릿|육포|덴탈껌|개껌|참치|북어|영양제|유산균|오메가|홍삼|"
    r"치약|샴푸|린스|컨디셔닝|향수|탈취제|방향제"
)


def species_from(mid):
    if mid == "강아지":
        return "dog"
    if mid == "고양이":
        return "cat"
    return "both"


def purposes_for(name, mid, small):
    """목적 태그 4종(없으면 빈 배열 = 산책·외출 또는 기타)."""
    if small == "완구":
        if mid == "고양이":
            if "스크래치 방지" in name:
                return ["care"]
            return ["hunt"]
        if "퍼즐" in name or "워터 매트" in name:
            return ["nose"]
        return ["chew"]
    if small in ("배변위생", "미용케어"):
        return ["care"]
    if small == "식기/급수기":
        if any(k in name for k in ("슬로우", "급체", "간식 패드")):
            return ["nose", "care"]
        return ["care"]
    if small == "리빙용품":
        return ["care"]
    if small == "액세서리":
        if "옷걸이" in name:
            return ["care"]
        return []
    if small in ("야외용품", "의류"):
        return []
    return ["care"]


def life_for(name, kw, sp, small):
    text = (name or "") + " " + (kw or "")
    if "캣닢" in text:
        return "catnip"
    if small == "완구" and sp in ("dog", "both") and ("치실" in name or "로프" in name):
        return "rope"
    if sp in ("cat", "both") and ("방울" in text or "깃털" in text):
        return "feather"
    return ""


def label_for(name, kw, life):
    """행동 3단계 라벨. 생애주기 방울·깃털/로프 신호는 ③으로 합친다(§5-2 중복 표기 방지)."""
    if life in ("feather", "rope"):
        return "3"
    if life == "catnip":
        return "2"
    text = (name or "") + " " + (kw or "")
    if SEP_RE.search(text):
        return "3"
    if SUP_RE.search(text):
        return "2"
    return "1"


def tip_for(name, small):
    """신상용 한 줄 팁. (기존 281종은 카탈로그에 이미 큐레이션 팁이 있음)"""
    if "퍼즐" in name:
        return "간식을 조금만 넣고 10분 안에 끝나게. 끝난 뒤 남은 간식은 치워 주세요."
    if "슬로우" in name or "급체" in name:
        return "평소보다 천천히 먹어 구토·위장 부담을 줄여요. 물에 불리지 말고 마른 사료로."
    if "간식 패드" in name:
        return "벽에 붙여 간식 흔적·노즈워크 놀이로. 떼어낸 자리는 한 번 닦아 주세요."
    if "치실" in name:
        return "양치가 어려운 아이의 보조용. 10~15분 안에 끝내고 남은 실·조각은 치워요."
    if "스크래처" in name or "스크래쳐" in name:
        return "긁는 자리가 안정되도록 벽·가구에 고정해 주세요. 종이 먼지는 진공청소기로."
    if "터널" in name:
        return "접어서 보관할 때는 먼지를 털어 주세요."
    if "캣닢" in name:
        return "10분 이상 계속 두지 말고 한 번에 소량만. 뿌린 자리는 한 번 청소해요."
    if "낚시" in name or "깃털" in name or "막대" in name or "나비" in name:
        return "하루 5~10분 짧게 놀아 주고, 끝나면 아이 손 닿지 않는 곳에 보관하세요."
    if "배변 봉투" in name or "배변비닐" in name or "풉백" in name:
        return "한 롤은 산책 가방·유모차에 비상용으로. 봉투 끝은 단단히 묶어요."
    if "배변 패드" in name or "배변패드" in name or "배변 매트" in name:
        return "강아지 몸길이보다 한 사이즈 크게. 배변 후 바로 교체해요."
    if "모래" in name:
        return "고양이 발에 붙은 모래는 매트로 털어 주세요. 아기 바닥 놀이 전에 한 번 청소."
    if "티슈" in name or "물티슈" in name or "소독" in name:
        return "사용 후 뚜껑을 꼭 닫아 건조를 막아요. 아기 손 닿지 않는 곳에 보관하세요."
    if "칫솔" in name:
        return "손가락 칫솔로 앞니부터 적응. 1~2개월마다 새것으로 바꿔요."
    if "샴푸" in name or "컨디셔닝" in name:
        return "목욕 후 충분히 헹구고 완전히 말려 주세요. 눈·귀에 들어가지 않게."
    if "발톱" in name or "가위" in name:
        return "발톱은 끝부분만 살짝. 자르기 전 혈관 위치를 꼭 확인하세요."
    if "브러시" in name or "빗" in name or "슬리커" in name:
        return "짧은 털 방향으로 부드럽게, 한 번에 5분 이내로."
    if "식기" in name or "급수" in name or "스쿱" in name:
        return "식기는 하루 한 번 씻어 완전히 말려 주세요. 물은 하루 2번 갈아 주세요."
    if "방석" in name or "매트" in name or "하우스" in name or "해먹" in name:
        return "세탁 가능 여부를 먼저 확인. 털이 날리면 돌돌이로 먼저 털어 주세요."
    if "하네스" in name or "리드" in name or "목줄" in name:
        return "가슴·목 둘레를 재고, 손가락 두 개 들어갈 여유로 조정하세요."
    if "카시트" in name:
        return "뒷좌석에 단단히 고정하고, 아기 카시트 옆에 두지 마세요."
    if "포대기" in name:
        return "앞발을 넣고 머리가 안정되게. 30분 이상은 무리예요."
    if "우비" in name:
        return "사이즈표의 등 길이를 재서 고르세요. 착용 후 그늘에 말려 주세요."
    if "양말" in name or "신발" in name:
        return "발에 익숙해지게 짧게 시작. 미끄럼 방지로 실내 소음도 줄여요."
    if "모자" in name or "목도리" in name or "두건" in name or "바라클라바" in name or "선글라스" in name:
        return "목 조임을 확인하고, 싫어하면 무리하지 마세요."
    if small in ("의류",):
        return "목·가슴 둘레와 등 길이를 재서 사이즈표와 비교하세요."
    if "수납함" in name:
        return "장난감·약·배변용품을 아기 손이 닿지 않는 높이에 분리 보관해요."
    if "롤클리너" in name:
        return "사용한 테이프는 바로 접어 버려 아기가 만지지 않게 하세요."
    return ""


def classify_new(name, kw, mid, small):
    """주간 신상 1종에 붙일 분류 묶음."""
    sp = species_from(mid)
    life = life_for(name, kw, sp, small)
    label = label_for(name, kw, life)
    return {
        "sp": sp,
        "tags": purposes_for(name, mid, small),
        "label": label,
        "life": life,
        "note": "",
        "tip": tip_for(name, small),
    }
