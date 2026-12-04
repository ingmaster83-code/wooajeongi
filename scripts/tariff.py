# -*- coding: utf-8 -*-
"""주택용 전기요금 계산 엔진 (한국전력 전기공급약관 요금표 2023.11.9 시행분).

요금 항목·단가를 바꿀 때는 이 파일만 고치면 사이트 전체가 다시 계산된다.
assets/js/calc.js 도 같은 값을 쓰므로 함께 고칠 것(build_site.py가 JS를 이 값으로 다시 쓴다).
"""
import math

TARIFF_DATE = "2023년 11월 9일"          # 주택용 요금표 시행일
ADJ_LABEL = "2026년 4분기"               # 연료비조정요금 적용 분기
CLIMATE = 9.0                            # 기후환경요금 원/kWh
FUEL = 5.0                               # 연료비조정요금 원/kWh (분기마다 고시)
FUND_RATE = 0.027                        # 전력산업기반기금 2.7% (2025.7.1~)
VAT_RATE = 0.10

# 전압별: (기본요금 3단계, 전력량요금 3단계, 슈퍼유저 단가)
RATES = {
    "low":  {"name": "저압", "base": (910, 1600, 7300), "energy": (120.0, 214.6, 307.3), "super": 736.2},
    "high": {"name": "고압", "base": (730, 1260, 6060), "energy": (105.0, 174.0, 242.3), "super": 593.3},
}
# 계절별 누진 구간 상한(1단계, 2단계)과 슈퍼유저 적용 여부
SEASONS = {
    "summer": {"name": "하계(7~8월)", "short": "여름", "bounds": (300, 450), "super": True},
    "winter": {"name": "동계(12~2월)", "short": "겨울", "bounds": (200, 400), "super": True},
    "other":  {"name": "기타계절(3~6·9~11월)", "short": "봄·가을", "bounds": (200, 400), "super": False},
}
SUPER_KWH = 1000

def month_season(m):
    if m in (7, 8): return "summer"
    if m in (12, 1, 2): return "winter"
    return "other"

def bill(kwh, volt="low", season="other"):
    """kwh(정수) → 항목별 금액 dict. 원 미만·10원 미만 처리는 한전 고지 방식."""
    r, s = RATES[volt], SEASONS[season]
    b1, b2 = s["bounds"]
    tier = 1 if kwh <= b1 else (2 if kwh <= b2 else 3)
    base = r["base"][tier - 1]
    e1, e2, e3 = r["energy"]
    parts = []
    u1 = min(kwh, b1); parts.append((1, u1, e1))
    u2 = max(0, min(kwh, b2) - b1); parts.append((2, u2, e2))
    if s["super"] and kwh > SUPER_KWH:
        u3 = SUPER_KWH - b2; u4 = kwh - SUPER_KWH
        parts.append((3, u3, e3)); parts.append((4, u4, r["super"]))
    else:
        parts.append((3, max(0, kwh - b2), e3))
    energy = sum(u * p for _, u, p in parts)
    energy = math.floor(energy + 1e-9)
    climate = math.floor(kwh * CLIMATE + 1e-9)
    fuel = math.floor(kwh * FUEL + 1e-9)
    sub = base + energy + climate + fuel                 # 전기요금계
    vat = int(math.floor(sub * VAT_RATE + 0.5))           # 부가세: 원 미만 반올림
    fund = int(math.floor(sub * FUND_RATE / 10.0 + 1e-9)) * 10   # 기금: 10원 미만 절사
    total = int(math.floor((sub + vat + fund) / 10.0 + 1e-9)) * 10  # 청구: 10원 미만 절사
    return {"kwh": kwh, "tier": tier, "base": base, "energy": energy, "parts": [p for p in parts if p[1] > 0],
            "climate": climate, "fuel": fuel, "sub": sub, "vat": vat, "fund": fund, "total": total}

def total(kwh, volt="low", season="other"):
    return bill(kwh, volt, season)["total"]

def js_constants():
    import json
    return json.dumps({"RATES": RATES, "SEASONS": {k: {"bounds": v["bounds"], "super": v["super"]} for k, v in SEASONS.items()},
                       "CLIMATE": CLIMATE, "FUEL": FUEL, "FUND": FUND_RATE, "VAT": VAT_RATE, "SUPER": SUPER_KWH}, ensure_ascii=False)

if __name__ == "__main__":
    for k in (100, 200, 300, 350, 400, 450, 500, 1200):
        print(k, total(k), total(k, "low", "summer"), total(k, "high"), bill(k)["sub"])
