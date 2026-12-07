# 언론사명 정규화 — 네이버 뉴스 URL·HTML·원문 링크 (SH_datanew_crawling 과 동일)

from __future__ import annotations

import re
from urllib.parse import urlparse

PRESS_CODE_MAP: dict[str, str] = {
    "001": "연합뉴스",
    "002": "연합뉴스",
    "003": "뉴시스",
    "005": "국민일보",
    "008": "머니투데이",
    "009": "매일경제",
    "011": "서울경제",
    "014": "파이낸셜뉴스",
    "015": "한국경제",
    "016": "헤럴드경제",
    "018": "이데일리",
    "020": "동아일보",
    "021": "경향신문",
    "022": "세계일보",
    "023": "중앙일보",
    "025": "한국일보",
    "028": "한겨레",
    "030": "전자신문",
    "031": "머니투데이",
    "032": "매일경제",
    "033": "한국경제",
    "037": "파이낸셜뉴스",
    "044": "코리아헤럴드",
    "056": "KBS",
    "057": "MBN",
    "079": "노컷뉴스",
    "081": "서울신문",
    "092": "지디넷코리아",
    "214": "매일신문",
    "277": "아시아경제",
    "293": "블로터",
    "296": "디지털타임스",
    "366": "조선비즈",
    "421": "문화일보",
    "437": "이데일리",
    "469": "한국경제TV",
    "648": "비즈워치",
    "662": "뉴스1",
}

HOST_PRESS: list[tuple[str, str]] = [
    ("yna.co.kr", "연합뉴스"),
    ("yonhapnews.co.kr", "연합뉴스"),
    ("newsis.com", "뉴시스"),
    ("news1.kr", "뉴스1"),
    ("mk.co.kr", "매일경제"),
    ("hankyung.com", "한국경제"),
    ("mt.co.kr", "머니투데이"),
    ("edaily.co.kr", "이데일리"),
    ("fnnews.com", "파이낸셜뉴스"),
    ("asiae.co.kr", "아시아경제"),
    ("sedaily.com", "서울경제"),
    ("heraldcorp.com", "헤럴드경제"),
    ("bizwatch.co.kr", "비즈워치"),
    ("chosunbiz.com", "조선비즈"),
    ("khan.co.kr", "경향신문"),
    ("kmib.co.kr", "국민일보"),
    ("donga.com", "동아일보"),
    ("munhwa.com", "문화일보"),
    ("seoul.co.kr", "서울신문"),
    ("segye.com", "세계일보"),
    ("chosun.com", "조선일보"),
    ("joongang.co.kr", "중앙일보"),
    ("hani.co.kr", "한겨레"),
    ("hankookilbo.com", "한국일보"),
    ("dt.co.kr", "디지털타임스"),
    ("etnews.com", "전자신문"),
    ("bloter.net", "블로터"),
    ("nocutnews.co.kr", "노컷뉴스"),
    ("joseilbo.com", "조선비즈"),
    ("datanews.co.kr", "데이터뉴스"),
]

_GENERIC_SUBSTRINGS = (
    "네이버뉴스",
    "네이버 뉴스",
    "naver news",
    "news.naver",
)


def is_generic_press(name: str) -> bool:
    if not name:
        return True
    n = name.strip().lower().replace(" ", "")
    if n in {"naver", "news", "navernews"}:
        return True
    raw = name.strip()
    for g in _GENERIC_SUBSTRINGS:
        if g.lower().replace(" ", "") in n or g in raw:
            return True
    return False


def press_code_from_url(url: str) -> str:
    if not url:
        return ""
    m = re.search(r"/article/(\d{3})/", url)
    return m.group(1) if m else ""


def press_from_url(url: str) -> str:
    if not url:
        return ""
    code = press_code_from_url(url)
    if code and code in PRESS_CODE_MAP:
        return PRESS_CODE_MAP[code]
    try:
        host = urlparse(url).netloc.lower()
        if host.startswith("www."):
            host = host[4:]
        for domain, name in HOST_PRESS:
            if host == domain or host.endswith(f".{domain}"):
                return name
    except Exception:
        pass
    return ""


def press_from_soup(soup, url: str) -> str:
    candidates: list[str] = []

    if "news.naver.com" in (url or ""):
        candidates.append(press_from_url(url))

    for sel in (
        ".media_end_head_top_logo img[alt]",
        "a.media_end_head_top_logo img[alt]",
        ".media_end_head_top_logo_text",
        'meta[name="og:article:author"]',
        'meta[name="source"]',
        ".article_info .press",
    ):
        el = soup.select_one(sel)
        if not el:
            continue
        name = (el.get("content") or el.get("alt") or el.get_text(strip=True) or "").strip()
        if name:
            candidates.append(name)

    og = soup.select_one('meta[property="og:site_name"]')
    if og and og.get("content"):
        candidates.append(og.get("content", "").strip())

    if not candidates and url:
        code = press_code_from_url(url)
        mapped = PRESS_CODE_MAP.get(code, "")
        if mapped:
            candidates.append(mapped)

    for name in candidates:
        name = name.strip()
        if name and not is_generic_press(name):
            return name
    return press_from_url(url)


def resolve_press_name(
    article_url: str,
    *,
    page_source: str = "",
    naver_original: str = "",
    existing: str = "",
) -> str:
    ordered: list[str] = []
    for v in (existing, press_from_url(article_url), page_source, press_from_url(naver_original)):
        v = (v or "").strip()
        if v and v not in ordered:
            ordered.append(v)

    for name in ordered:
        if not is_generic_press(name):
            return name

    for name in ordered:
        if name:
            return name
    return ""