# -*- coding: utf-8 -*-
"""우아전기요금 정적 사이트 생성기 → _site/.  사용: python scripts/build_site.py"""
import sys, shutil, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *
from tariff import *

KWH_LIST = list(range(10, 1001, 10)) + list(range(1050, 2001, 50))
CONTACT = '<a href="https://wooahouse.com/">WooaHouse</a> 문의 창구'

def table(heads, rows, num=()):
    th = "".join('<th%s>%s</th>' % (' class="num"' if i in num else "", h) for i, h in enumerate(heads))
    body = "".join("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="num"' if i in num else "", v) for i, v in enumerate(r)) for r in rows)
    return '<div class="tbl-wrap"><table class="tbl"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, body)

def chips(items): return '<div class="chips">%s</div>' % "".join('<a class="chip" href="%s">%s</a>' % (u, esc(t)) for t, u in items)

def kpath(k): return "/kwh/%dkWh/" % k
def klink(k, label=None):
    return '<a href="%s">%s</a>' % (kpath(k), label or ("%skWh" % "{:,}".format(k))) if k in KWH_LIST else (label or "%skWh" % "{:,}".format(k))

def tier_text(k, season):
    b1, b2 = SEASONS[season]["bounds"]
    t = bill(k, "low", season)["tier"]
    if SEASONS[season]["super"] and k > SUPER_KWH: return "누진 3단계 + 슈퍼유저(1,000kWh 초과분)"
    return ["", "누진 1단계(%dkWh 이하)" % b1, "누진 2단계(%d~%dkWh)" % (b1 + 1, b2), "누진 3단계(%dkWh 초과)" % b2][t]

def breakdown(b):
    rows = [["기본요금", "%d단계 구간" % b["tier"], won(b["base"])]]
    names = {1: "1단계", 2: "2단계", 3: "3단계", 4: "슈퍼유저"}
    for t, u, p in b["parts"]:
        rows.append(["전력량요금 " + names[t], "%skWh × %s원" % ("{:,}".format(u), ("%g" % p)), won(u * p)])
    rows += [["기후환경요금", "%skWh × %g원" % ("{:,}".format(b["kwh"]), CLIMATE), won(b["climate"])],
             ["연료비조정요금", "%skWh × %g원 (%s)" % ("{:,}".format(b["kwh"]), FUEL, ADJ_LABEL), won(b["fuel"])],
             ["<b>전기요금계</b>", "원 미만 절사", "<b>%s</b>" % won(b["sub"])],
             ["부가가치세", "전기요금계 × 10%", won(b["vat"])],
             ["전력산업기반기금", "전기요금계 × 2.7% (10원 미만 절사)", won(b["fund"])],
             ["<b>청구금액</b>", "10원 미만 절사", "<b>%s원</b>" % won(b["total"])]]
    return table(["항목", "계산", "금액(원)"], rows, (2,))

XL = [("🏢 아파트 관리비·실거래가", "https://wooaapt.wooahouse.com/"), ("🧮 생활 계산기 모음", "https://calckit.wooahouse.com/")]

# ───────────────────────── 사용량별 ─────────────────────────
def page_kwh(k):
    path = kpath(k)
    lo = {s: bill(k, "low", s) for s in SEASONS}
    hi = {s: bill(k, "high", s) for s in SEASONS}
    main = lo["other"]
    i = KWH_LIST.index(k)
    nxt = KWH_LIST[i + 1] if i + 1 < len(KWH_LIST) else None
    step_note = ""
    if nxt:
        d = total(nxt) - total(k)
        step_note = f" 여기서 {nxt - k}kWh를 더 쓰면({klink(nxt)}) 요금은 약 {won(d)}원 늘어납니다."
    summer_diff = lo["other"]["total"] - lo["summer"]["total"]
    summer_txt = (f"여름(7~8월)에는 누진 구간이 300·450kWh로 넓어져 같은 {k}kWh라도 <b>{won(lo['summer']['total'])}원</b>으로 {won(summer_diff)}원 덜 나옵니다." if summer_diff > 0 else
                  (f"여름(7~8월)에도 {won(lo['summer']['total'])}원으로 같습니다." if summer_diff == 0 else f"여름(7~8월)에는 1,000kWh 초과분에 슈퍼유저 요금이 붙어 {won(lo['summer']['total'])}원입니다."))
    lead = (f"<p class=\"lead\">한 달에 전기를 <b>{'{:,}'.format(k)}kWh</b> 쓰면 주택용 저압(단독·다가구·일반 주택) 기준 봄·가을 전기요금은 <b>약 {won(main['total'])}원</b>입니다"
            f"({tier_text(k, 'other')}, 부가세·전력기반기금 포함).{step_note} {summer_txt} 아파트처럼 고압으로 공급받는 집은 <b>약 {won(hi['other']['total'])}원</b>입니다.</p>")
    rows = [[SEASONS[s]["name"], won(lo[s]["total"]) + "원", won(hi[s]["total"]) + "원", tier_text(k, s)] for s in ("other", "summer", "winter")]
    nb = [x for x in KWH_LIST if abs(KWH_LIST.index(x) - i) <= 5]
    nrows = [[('<b>%skWh</b>' % "{:,}".format(x)) if x == k else klink(x), won(total(x)), won(total(x, "low", "summer")), won(total(x, "high"))] for x in nb]
    per = main["total"] / k
    body = f"""
<div class="page-head"><h1>전기요금 {'{:,}'.format(k)}kWh 얼마? — 약 {won(main['total'])}원</h1><p>주택용 저압·고압 · 여름·겨울·봄가을 누진제 계산</p></div>
{lead}
<div class="stat-row"><div class="stat"><small>봄·가을 (저압)</small><b>{won(main['total'])}원</b></div><div class="stat"><small>여름 7~8월 (저압)</small><b>{won(lo['summer']['total'])}원</b></div><div class="stat"><small>아파트 고압</small><b>{won(hi['other']['total'])}원</b></div><div class="stat"><small>1kWh당 평균</small><b>{per:,.0f}원</b></div></div>
{ad()}
<h2 class="group-title">📅 계절·전압별 요금</h2>
{table(["계절", "주택용 저압", "주택용 고압(아파트)", "누진 구간(저압)"], rows, (1, 2))}
<h2 class="group-title">🧾 요금 계산 내역 (저압 · 봄·가을)</h2>
{breakdown(main)}
<h2 class="group-title">🔁 비슷한 사용량</h2>
{table(["사용량", "봄·가을", "여름", "고압"], nrows, (1, 2, 3))}
<h2 class="group-title">💡 {'{:,}'.format(k)}kWh는 어느 정도일까</h2>
<ul class="lead" style="margin-left:20px"><li>하루 평균 약 {k / 30:,.1f}kWh를 쓴 셈입니다. 1kW짜리 가전을 하루 {k / 30:,.1f}시간 켠 것과 같습니다.</li>
<li>누진제 때문에 사용량이 구간 경계(봄·가을 200·400kWh, 여름 300·450kWh)를 넘는 순간 단가와 기본요금이 함께 올라갑니다. 경계 바로 위라면 조금만 줄여도 요금이 크게 내려갑니다.</li>
<li>에어컨·전기난방 기기처럼 소비전력이 큰 가전이 사용량을 좌우합니다. <a href="/appliance/">가전제품별 전기요금</a>에서 얼마나 늘어나는지 확인해 보세요.</li></ul>
{chips([("사용량별 요금표", "/kwh/"), ("누진제 구간", "/nujin/"), ("7월 전기요금", "/month/7월/"), ("1월 전기요금", "/month/1월/")] + XL)}
"""
    faq = [(f"전기 {k}kWh 쓰면 요금이 얼마인가요?", f"주택용 저압 기준 봄·가을 약 {won(main['total'])}원, 여름(7~8월) 약 {won(lo['summer']['total'])}원입니다. 부가세 10%와 전력산업기반기금 2.7%를 포함한 금액입니다."),
           (f"아파트에서 {k}kWh를 쓰면 얼마인가요?", f"고압으로 공급받는 아파트라면 봄·가을 약 {won(hi['other']['total'])}원입니다. 단지가 단일계약이면 관리비에 포함된 금액은 이와 다를 수 있습니다."),
           (f"{k}kWh는 누진 몇 단계인가요?", f"봄·가을 기준 {tier_text(k, 'other')}, 여름 기준 {tier_text(k, 'summer')}입니다.")]
    title = f"전기요금 {'{:,}'.format(k)}kWh 얼마? 약 {won(main['total'])}원 (여름·아파트 비교)"
    desc = f"한 달 {k}kWh 전기요금: 봄·가을 {won(main['total'])}원, 여름 {won(lo['summer']['total'])}원, 아파트 고압 {won(hi['other']['total'])}원. 누진 구간과 항목별 계산 내역."
    write(path, layout(path, title, desc, body, faq, [("홈", "/"), ("사용량별 요금", "/kwh/"), (f"{k}kWh", path)]), "0.8" if k % 50 == 0 else "0.6")

def hub_kwh():
    rows = [[klink(k), won(total(k)), won(total(k, "low", "summer")), won(total(k, "low", "winter")), won(total(k, "high"))] for k in KWH_LIST]
    body = f"""
<div class="page-head"><h1>전기 사용량별 요금표 — 10kWh~2,000kWh</h1><p>주택용 저압·고압, 계절별 청구 예상 금액</p></div>
<p class="lead">한 달 전기 사용량(kWh)에 따른 주택용 전기요금 예상 금액입니다. 부가세와 전력산업기반기금을 포함한 <b>청구금액</b> 기준이며, 사용량을 누르면 항목별 계산 내역을 볼 수 있습니다.</p>
{ad()}
{table(["사용량", "봄·가을(저압)", "여름(저압)", "겨울(저압)", "봄·가을(고압)"], rows, (1, 2, 3, 4))}
{chips([("누진제 구간 설명", "/nujin/"), ("전기요금 계산기", "/")])}
"""
    faq = [("전기요금표의 금액은 무엇을 포함하나요?", "기본요금, 누진 전력량요금, 기후환경요금, 연료비조정요금, 부가세 10%, 전력산업기반기금 2.7%를 모두 더한 청구금액(10원 미만 절사)입니다."),
           ("저압과 고압은 어떻게 구분하나요?", "단독주택·다가구·빌라 대부분은 저압, 변압기를 통해 전기를 받는 아파트 단지는 대부분 고압입니다. 고지서의 계약종별에서 확인할 수 있습니다.")]
    write("/kwh/", layout("/kwh/", "전기 사용량별 요금표 (10~2,000kWh) — 주택용 누진제", "전기 사용량 10kWh부터 2,000kWh까지 주택용 저압·고압, 여름·겨울·봄가을 전기요금 예상 금액표.", body, faq, [("홈", "/"), ("사용량별 요금", "/kwh/")], coupang=True), "0.9")

# ───────────────────────── 가전제품별 ─────────────────────────
# (slug, 이름, 대표 소비전력 W, 시간 목록, 메모, 계절)  — 소비전력은 흔한 제품의 대략값
AP = [
    ("벽걸이-에어컨", "벽걸이 에어컨", 750, [1, 2, 3, 4, 5, 6, 8, 10, 12, 24], "6~7평형 벽걸이 기준 냉방 정격 약 0.7~0.8kW. 인버터 제품은 설정 온도에 도달하면 소비전력이 크게 줄어듭니다.", "summer"),
    ("스탠드-에어컨", "스탠드 에어컨", 1800, [1, 2, 3, 4, 5, 6, 8, 10, 12, 24], "15~18평형 스탠드 기준 냉방 정격 약 1.6~2.0kW. 인버터 제품은 실제 평균 소비전력이 정격보다 낮습니다.", "summer"),
    ("시스템-에어컨", "시스템 에어컨(1대)", 1200, [1, 2, 4, 6, 8, 10, 12, 24], "천장형 1대 기준 대략값입니다. 실외기 1대에 여러 대가 연결되면 동시 가동 대수만큼 늘어납니다.", "summer"),
    ("선풍기", "선풍기", 40, [2, 4, 6, 8, 10, 12, 24], "일반 선풍기 30~50W. DC 모터 선풍기는 20W 안팎입니다.", "summer"),
    ("서큘레이터", "서큘레이터", 30, [2, 4, 8, 12, 24], "소형 서큘레이터 20~40W.", "summer"),
    ("제습기", "제습기", 300, [2, 4, 6, 8, 10, 12, 24], "가정용 10~20L 제습기 약 200~400W.", "summer"),
    ("전기장판", "전기장판", 150, [2, 4, 6, 8, 10, 12], "2인용 전기장판 약 150~200W(최고 온도 기준). 온도를 낮추면 실제 사용량은 더 적습니다.", "winter"),
    ("온수매트", "온수매트", 300, [2, 4, 6, 8, 10, 12], "2인용 온수매트 가열 시 약 250~350W. 보온 상태에서는 가동이 끊겼다 이어져 평균은 더 낮습니다.", "winter"),
    ("전기히터", "전기히터(팬히터)", 1500, [1, 2, 3, 4, 5, 6, 8, 10], "가정용 팬히터·세라믹히터 약 1.0~2.0kW.", "winter"),
    ("전기-라디에이터", "전기 라디에이터", 2000, [1, 2, 3, 4, 5, 6, 8, 10], "오일 라디에이터 최대 출력 약 1.5~2.5kW. 온도 유지 중에는 꺼졌다 켜집니다.", "winter"),
    ("카본-히터", "카본·할로겐 히터", 900, [1, 2, 3, 4, 6, 8], "소형 카본·할로겐 히터 약 0.6~1.2kW.", "winter"),
    ("가열식-가습기", "가열식 가습기", 300, [4, 8, 12, 24], "가열식 가습기 약 250~400W. 초음파식은 30W 안팎으로 훨씬 적습니다.", "winter"),
    ("초음파-가습기", "초음파 가습기", 30, [8, 12, 24], "초음파 가습기 약 20~40W.", "winter"),
    ("냉장고", "냉장고", 55, [24], "양문형 냉장고 월 약 35~45kWh(평균 약 55W). 에너지효율등급 라벨의 월간 소비전력량을 확인하세요.", "other"),
    ("김치냉장고", "김치냉장고", 35, [24], "스탠드형 김치냉장고 월 약 20~30kWh.", "other"),
    ("세탁기", "세탁기", 500, [1, 2], "드럼세탁기 1회(약 1시간) 약 0.3~0.8kWh. 온수 세탁은 더 많이 씁니다.", "other"),
    ("건조기", "의류건조기", 800, [1, 2, 3], "히트펌프 건조기 1회 약 0.8~1.5kWh(평균 약 800W).", "other"),
    ("식기세척기", "식기세척기", 1200, [1, 2], "12인용 1회(표준 코스) 약 0.8~1.2kWh.", "other"),
    ("전자레인지", "전자레인지", 1000, [1], "소비전력 약 1.0~1.3kW. 하루 사용 시간이 10~20분 정도라 1시간 기준 표는 넉넉한 계산입니다.", "other"),
    ("에어프라이어", "에어프라이어", 1400, [1, 2], "5L 안팎 제품 약 1.3~1.8kW.", "other"),
    ("인덕션", "인덕션(화구 1개)", 1800, [1, 2, 3], "화구 1개 최대 약 1.5~2.0kW. 여러 화구를 함께 쓰면 늘어납니다.", "other"),
    ("전기밥솥", "전기밥솥(보온)", 50, [12, 24], "보온 중 약 30~60W. 취사할 때는 1kW 안팎을 20~40분 사용합니다.", "other"),
    ("전기포트", "전기포트", 1500, [1], "약 1.5~2.0kW. 실제로는 한 번에 3~5분만 켜집니다.", "other"),
    ("tv", "TV(55인치)", 120, [2, 4, 6, 8, 12], "55인치 LED TV 약 100~150W. 화면 밝기가 높으면 더 씁니다.", "other"),
    ("컴퓨터", "데스크톱 컴퓨터", 250, [2, 4, 6, 8, 10, 12, 24], "사무용 약 100W, 게임용은 300~500W 이상.", "other"),
    ("노트북", "노트북", 50, [4, 8, 12, 24], "노트북 약 30~65W.", "other"),
    ("게임기", "게임기(콘솔)", 200, [2, 4, 6, 8], "최신 콘솔 게임 중 약 150~220W.", "other"),
    ("공기청정기", "공기청정기", 40, [8, 12, 24], "거실용 공기청정기 약 30~60W(강풍 기준).", "other"),
    ("헤어드라이어", "헤어드라이어", 1500, [1], "약 1.2~2.0kW. 하루 10~20분 사용이 보통입니다.", "other"),
    ("로봇청소기", "로봇청소기", 30, [2, 4, 24], "충전 포함 평균 약 20~40W.", "other"),
    ("비데", "비데", 40, [24], "온수·변좌 보온 포함 평균 약 30~50W.", "other"),
    ("led-조명", "LED 거실 조명", 50, [4, 6, 8, 12], "거실 LED 등 약 40~60W.", "other"),
]
BASES = (150, 250, 350, 450)

def ap_add(w, h, base, season):
    add = round(w / 1000.0 * h * 30)
    return add, total(base + add, "low", season) - total(base, "low", season)

def hours_path(slug, h): return "/appliance/%s/%d시간/" % (slug, h)

def page_appliance(a):
    slug, name, w, hours, memo, s2 = a
    path = "/appliance/%s/" % slug
    rows = []
    for h in hours:
        add = round(w / 1000.0 * h * 30)
        rows.append([('<a href="%s">하루 %d시간</a>' % (hours_path(slug, h), h)) if len(hours) > 1 else "하루 %d시간" % h, "%skWh" % "{:,}".format(add),
                     won(ap_add(w, h, 250, s2)[1]) + "원", won(ap_add(w, h, 350, s2)[1]) + "원"])
    h0 = hours[len(hours) // 2]
    add0, c0 = ap_add(w, h0, 250, s2)
    lead = (f"<p class=\"lead\">{name}의 소비전력을 약 <b>{'{:,}'.format(w)}W</b>로 잡으면 하루 {h0}시간씩 한 달(30일) 쓸 때 <b>{add0}kWh</b>를 더 쓰게 되고, "
            f"원래 한 달에 250kWh 쓰던 집({SEASONS[s2]['short']} 기준) 전기요금은 <b>약 {won(c0)}원</b> 늘어납니다. {memo}</p>")
    body = f"""
<div class="page-head"><h1>{name} 전기요금 — 하루 시간별 한 달 요금</h1><p>소비전력 약 {'{:,}'.format(w)}W 기준 · 누진제 반영</p></div>
{lead}
{ad()}
<h2 class="group-title">⏱️ 사용 시간별 한 달 추가 요금 ({SEASONS[s2]['name']})</h2>
{table(["사용 시간", "한 달 추가 사용량", "기존 250kWh 집", "기존 350kWh 집"], rows, (1, 2, 3))}
<p class="note">같은 사용량이라도 원래 쓰던 전기가 많을수록 누진 단가가 높아져 추가 요금이 커집니다. 실제 소비전력은 제품 라벨(정격 소비전력·월간 소비전력량)을 확인하세요.</p>
<h2 class="group-title">💡 전기 아끼는 법</h2>
<ul class="lead" style="margin-left:20px"><li>에너지효율 1등급 제품은 같은 일을 하면서도 소비전력이 낮습니다. 라벨의 월간 소비전력량(kWh)을 비교해 보세요.</li>
<li>누진 구간 경계(봄·가을 200·400kWh, 여름 300·450kWh) 근처라면 사용 시간을 조금 줄이는 것만으로 요금이 크게 내려갈 수 있습니다.</li>
<li>대기전력이 있는 기기는 멀티탭으로 전원을 끄면 한 달 수 kWh를 줄일 수 있습니다.</li></ul>
{chips([("가전제품별 전기요금", "/appliance/"), ("사용량별 요금표", "/kwh/"), ("누진제 구간", "/nujin/")] + XL)}
"""
    faq = [(f"{name} 하루 {h0}시간 쓰면 전기요금이 얼마나 나오나요?", f"소비전력 약 {w}W 기준 한 달 {add0}kWh가 늘고, 원래 250kWh 쓰던 집이라면 약 {won(c0)}원 늘어납니다. 원래 사용량이 많을수록 더 늘어납니다."),
           (f"{name} 소비전력은 얼마인가요?", memo)]
    write(path, layout(path, f"{name} 전기요금 — 하루 시간별 한 달 요금 계산", f"{name}(약 {w}W)을 하루 {hours[0]}~{hours[-1]}시간 쓸 때 한 달 전기요금이 얼마나 늘어나는지 누진제로 계산.", body, faq, [("홈", "/"), ("가전제품별", "/appliance/"), (name, path)]), "0.7")
    if len(hours) > 1:
        for h in hours: page_ap_hours(a, h)

def page_ap_hours(a, h):
    slug, name, w, hours, memo, s2 = a
    path = hours_path(slug, h)
    add = round(w / 1000.0 * h * 30)
    rows = [["원래 %dkWh" % b, "%dkWh" % (b + add), won(ap_add(w, h, b, "other")[1]) + "원", won(ap_add(w, h, b, "summer")[1]) + "원", won(ap_add(w, h, b, "winter")[1]) + "원"] for b in BASES]
    _, c = ap_add(w, h, 250, s2)
    day_kwh = w / 1000.0 * h
    others = [x for x in hours if x != h]
    lead = (f"<p class=\"lead\">{name}(약 {'{:,}'.format(w)}W)을 <b>하루 {h}시간</b> 쓰면 하루 {day_kwh:,.2f}kWh, 한 달(30일) <b>{add}kWh</b>입니다. "
            f"평소 250kWh를 쓰던 집이라면 {SEASONS[s2]['short']} 전기요금이 <b>약 {won(c)}원</b> 늘어납니다. 누진제 때문에 원래 쓰던 양에 따라 늘어나는 금액이 달라지므로 아래 표에서 우리 집 사용량에 가까운 줄을 확인하세요.</p>")
    body = f"""
<div class="page-head"><h1>{name} 하루 {h}시간 전기요금 — 한 달 약 {won(c)}원 추가</h1><p>{'{:,}'.format(w)}W × {h}시간 × 30일 = {add}kWh</p></div>
{lead}
<div class="stat-row"><div class="stat"><small>하루 사용량</small><b>{day_kwh:,.2f}kWh</b></div><div class="stat"><small>한 달 사용량</small><b>{add}kWh</b></div><div class="stat"><small>250kWh 집 추가 요금</small><b>{won(c)}원</b></div></div>
{ad()}
<h2 class="group-title">📊 원래 사용량·계절별 추가 요금 (저압)</h2>
{table(["원래 사용량", "합계 사용량", "봄·가을", "여름", "겨울"], rows, (1, 2, 3, 4))}
<p class="note">{esc(memo)}</p>
<h2 class="group-title">⏱️ 다른 사용 시간</h2>
{chips([("하루 %d시간" % x, hours_path(slug, x)) for x in others] + [(name + " 전기요금 전체", "/appliance/%s/" % slug)])}
{chips([("사용량별 요금표", "/kwh/"), ("가전제품별 전기요금", "/appliance/")])}
"""
    faq = [(f"{name} 하루 {h}시간이면 한 달 몇 kWh인가요?", f"약 {w}W 기준 하루 {day_kwh:,.2f}kWh, 30일이면 {add}kWh입니다."),
           (f"{name} 하루 {h}시간 쓰면 전기요금이 얼마나 늘어나나요?", f"원래 250kWh를 쓰던 집 기준 {SEASONS[s2]['short']}에 약 {won(c)}원 늘어납니다. 원래 사용량이 많으면 누진 단가가 높아 더 늘어납니다.")]
    write(path, layout(path, f"{name} 하루 {h}시간 전기요금 — 한 달 {add}kWh, 약 {won(c)}원", f"{name}(약 {w}W)을 하루 {h}시간 쓰면 한 달 {add}kWh. 원래 사용량·계절별로 전기요금이 얼마나 늘어나는지 계산.", body, faq, [("홈", "/"), ("가전제품별", "/appliance/"), (name, "/appliance/%s/" % slug), (f"{h}시간", path)]), "0.5")

def hub_appliance():
    html_ = ""
    for t, s in [("☀️ 여름 냉방", "summer"), ("❄️ 겨울 난방", "winter"), ("🏠 생활 가전", "other")]:
        rows = []
        for a in AP:
            if a[5] != s: continue
            h = a[3][len(a[3]) // 2]
            add, c = ap_add(a[2], h, 250, s)
            rows.append(['<a href="/appliance/%s/">%s</a>' % (a[0], a[1]), "{:,}W".format(a[2]), "하루 %d시간 · %dkWh" % (h, add), won(c) + "원"])
        html_ += '<h2 class="group-title">%s</h2>' % t + table(["가전", "소비전력(약)", "사용 예", "한 달 추가 요금"], rows, (1, 3))
    body = f"""
<div class="page-head"><h1>가전제품별 전기요금 — 에어컨·전기장판·히터</h1><p>하루 사용 시간에 따라 한 달 전기요금이 얼마나 늘어날까</p></div>
<p class="lead">에어컨, 전기장판, 전기히터, 제습기처럼 많이 쓰는 가전의 한 달 전기요금 증가분을 누진제로 계산했습니다. 추가 요금은 <b>원래 한 달 250kWh를 쓰던 집</b> 기준이며, 가전을 누르면 사용 시간별·원래 사용량별 표를 볼 수 있습니다.</p>
{ad()}
{html_}
<p class="note">소비전력은 흔한 제품의 대략값입니다. 정확한 값은 제품 라벨의 정격 소비전력이나 월간 소비전력량을 확인하세요.</p>
"""
    faq = [("에어컨 하루 8시간 켜면 전기요금이 얼마나 나오나요?", "벽걸이(약 750W)는 한 달 약 180kWh, 스탠드(약 1.8kW)는 약 432kWh가 늘어납니다. 원래 사용량이 많을수록 누진 단가가 높아져 추가 요금이 커집니다."),
           ("전기장판과 온수매트 중 어느 쪽이 전기를 덜 쓰나요?", "일반적으로 전기장판(약 150~200W)이 온수매트(가열 시 약 250~350W)보다 소비전력이 낮습니다. 다만 온도 설정과 보온 상태에 따라 실제 사용량은 달라집니다.")]
    write("/appliance/", layout("/appliance/", "가전제품별 전기요금 — 에어컨·전기장판·히터·제습기 한 달 요금", "에어컨·전기장판·온수매트·전기히터·제습기 등 가전을 하루 몇 시간 쓰면 한 달 전기요금이 얼마나 늘어나는지 누진제로 계산.", body, faq, [("홈", "/"), ("가전제품별", "/appliance/")], coupang=True), "0.9")

# ───────────────────────── 월별 ─────────────────────────
MONTH_NOTE = {1: "난방 가전 사용이 많아 연중 사용량이 높은 달입니다.", 2: "겨울 난방이 이어지고 슈퍼유저 요금이 적용되는 마지막 달입니다.", 3: "봄 구간이 시작돼 슈퍼유저 요금이 적용되지 않습니다.",
              4: "냉난방이 적어 연중 사용량이 낮은 편입니다.", 5: "냉난방이 거의 없어 사용량이 가장 낮은 달 중 하나입니다.", 6: "더위가 시작되지만 누진 구간은 아직 200·400kWh입니다. 에어컨을 일찍 켜면 6월 요금이 크게 오를 수 있습니다.",
              7: "하계 누진 구간(300·450kWh)이 적용돼 같은 사용량이라도 요금이 덜 나옵니다.", 8: "하계 구간이 적용되는 마지막 달로 에어컨 사용이 가장 많습니다.", 9: "다시 200·400kWh 구간으로 돌아오는데 늦더위로 에어컨을 쓰면 요금이 크게 오를 수 있습니다.",
              10: "냉난방이 적어 사용량이 낮은 편입니다.", 11: "난방 가전 사용이 시작됩니다.", 12: "동계 슈퍼유저 요금(1,000kWh 초과분)이 적용되기 시작합니다."}

def page_month(m):
    s = month_season(m)
    path = "/month/%d월/" % m
    b1, b2 = SEASONS[s]["bounds"]
    ks = [100, 150, 200, 250, 300, 350, 400, 450, 500, 600, 700, 800]
    rows = [[klink(k), won(total(k, "low", s)), won(total(k, "high", s))] for k in ks]
    lead = (f"<p class=\"lead\">{m}월 전기요금은 <b>{SEASONS[s]['name']}</b> 요금이 적용됩니다. 누진 구간은 <b>{b1}kWh 이하 1단계, {b1 + 1}~{b2}kWh 2단계, {b2}kWh 초과 3단계</b>이며"
            f"{', 1,000kWh를 넘는 사용분에는 슈퍼유저 요금이 붙습니다' if SEASONS[s]['super'] else ''}. {MONTH_NOTE[m]} 한 달 300kWh를 쓰면 주택용 저압 기준 약 <b>{won(total(300, 'low', s))}원</b>입니다.</p>")
    body = f"""
<div class="page-head"><h1>{m}월 전기요금 — 누진 구간과 사용량별 요금</h1><p>{SEASONS[s]['name']} 요금 적용</p></div>
{lead}
{ad()}
{table(["사용량", "주택용 저압", "주택용 고압(아파트)"], rows, (1, 2))}
<p class="note">전기요금은 검침일 기준으로 계산돼 검침일이 월 중간이면 두 계절 요금이 일수에 따라 나뉘어 적용될 수 있습니다(예: 6월 15일~7월 14일 사용분).</p>
{chips([("%d월" % x, "/month/%d월/" % x) for x in range(1, 13) if x != m])}
{chips([("사용량별 요금표", "/kwh/"), ("누진제 구간", "/nujin/"), ("가전제품별 요금", "/appliance/")])}
"""
    faq = [(f"{m}월 전기요금 누진 구간은?", f"{b1}kWh 이하 1단계, {b1 + 1}~{b2}kWh 2단계, {b2}kWh 초과 3단계입니다."),
           (f"{m}월에 300kWh 쓰면 얼마인가요?", f"주택용 저압 약 {won(total(300, 'low', s))}원, 고압 약 {won(total(300, 'high', s))}원입니다.")]
    write(path, layout(path, f"{m}월 전기요금 — 누진 구간({b1}·{b2}kWh)과 사용량별 요금표", f"{m}월 전기요금은 {SEASONS[s]['name']} 요금. 누진 구간 {b1}·{b2}kWh, 사용량별 주택용 저압·고압 예상 금액.", body, faq, [("홈", "/"), ("월별 요금", "/month/"), (f"{m}월", path)]), "0.7")

def hub_month():
    rows = [['<a href="/month/%d월/">%d월</a>' % (m, m), SEASONS[month_season(m)]["name"], "%d · %dkWh" % SEASONS[month_season(m)]["bounds"], won(total(300, "low", month_season(m))) + "원"] for m in range(1, 13)]
    body = f"""
<div class="page-head"><h1>월별 전기요금 — 여름·겨울·봄가을 누진 구간</h1><p>달마다 다른 누진 구간과 300kWh 기준 요금</p></div>
<p class="lead">주택용 전기요금은 7~8월(하계)에 누진 구간이 넓어지고, 12~2월(동계)과 7~8월에는 1,000kWh 초과 사용분에 슈퍼유저 요금이 붙습니다.</p>
{ad()}
{table(["월", "적용 요금", "누진 구간 경계", "300kWh 요금(저압)"], rows, (3,))}
"""
    write("/month/", layout("/month/", "월별 전기요금 — 여름·겨울 누진 구간 비교", "1월부터 12월까지 달마다 적용되는 주택용 전기요금 누진 구간과 300kWh 기준 요금.", body, None, [("홈", "/"), ("월별 요금", "/month/")]), "0.8")

# ───────────────────────── 누진제·홈·기타 ─────────────────────────
def page_nujin():
    rows = []
    for v in ("low", "high"):
        r = RATES[v]
        for s in ("other", "summer"):
            b1, b2 = SEASONS[s]["bounds"]
            rows.append([r["name"], SEASONS[s]["name"], "%d이하 / %d~%d / %d초과" % (b1, b1 + 1, b2, b2), " / ".join("{:,}".format(x) for x in r["base"]), " / ".join("%g" % x for x in r["energy"])])
    body = f"""
<div class="page-head"><h1>전기요금 누진제 — 구간·단가 한눈에</h1><p>주택용 전력 요금표 ({TARIFF_DATE} 시행)</p></div>
<p class="lead">주택용 전기요금은 사용량이 많을수록 단가가 비싸지는 <b>3단계 누진제</b>입니다. 사용량이 구간 경계를 넘으면 기본요금도 높은 단계로 바뀝니다. 여름(7~8월)에는 구간이 300·450kWh로 넓어지고, 여름·겨울에는 1,000kWh 초과 사용분에 슈퍼유저 단가(저압 {RATES['low']['super']}원, 고압 {RATES['high']['super']}원)가 적용됩니다.</p>
{ad()}
{table(["전압", "계절", "구간(kWh)", "기본요금(원)", "전력량요금(원/kWh)"], rows)}
<h2 class="group-title">➕ 전력량요금 외에 붙는 것</h2>
<ul class="lead" style="margin-left:20px"><li>기후환경요금: 1kWh당 {CLIMATE:g}원</li><li>연료비조정요금: 1kWh당 {FUEL:g}원 ({ADJ_LABEL} 기준, 분기마다 고시)</li><li>부가가치세: 전기요금계의 10%</li><li>전력산업기반기금: 전기요금계의 2.7%(10원 미만 절사)</li></ul>
<h2 class="group-title">🧮 구간 경계 요금 비교</h2>
{table(["사용량", "봄·가을", "여름"], [[klink(k), won(total(k)), won(total(k, 'low', 'summer'))] for k in (190, 200, 210, 300, 310, 390, 400, 410, 450, 460)], (1, 2))}
{chips([("사용량별 요금표", "/kwh/"), ("월별 요금", "/month/")])}
"""
    faq = [("전기요금 누진 구간은 어떻게 되나요?", "봄·가을·겨울은 200kWh 이하 1단계, 201~400kWh 2단계, 400kWh 초과 3단계이고 여름(7~8월)은 300kWh 이하, 301~450kWh, 450kWh 초과입니다."),
           ("슈퍼유저 요금은 언제 붙나요?", "여름(7~8월)과 겨울(12~2월)에 한 달 1,000kWh를 넘게 쓰면 초과분에 저압 736.2원/kWh, 고압 593.3원/kWh가 적용됩니다.")]
    write("/nujin/", layout("/nujin/", "전기요금 누진제 구간·단가표 — 여름 300·450kWh", "주택용 전기요금 누진제 3단계 구간, 기본요금·전력량요금 단가, 슈퍼유저 요금과 기후환경·연료비조정요금 정리.", body, faq, [("홈", "/"), ("누진제", "/nujin/")]), "0.9")

def page_home():
    pop = [100, 200, 250, 300, 350, 400, 450, 500, 600, 800]
    body = f"""
<div class="hero"><h1>⚡ 전기요금 계산기 — 사용량만 넣으면 끝</h1><p>주택용 누진제 · 여름·겨울 요금 · 아파트 고압까지</p></div>
<div class="tool-box"><div class="tool-row"><div><label for="k">한 달 사용량(kWh)</label><input id="k" type="number" value="300" min="0" style="width:120px"></div><div><label for="m">사용 월</label><select id="m">{''.join('<option value="%d"%s>%d월</option>' % (x, ' selected' if x == 4 else '', x) for x in range(1, 13))}</select></div><div><label for="v">계약</label><select id="v"><option value="low">주택용 저압(주택·빌라)</option><option value="high">주택용 고압(아파트)</option></select></div><button class="btn-p" id="go">계산</button></div><div class="tool-out" id="out">사용량을 입력하고 계산을 눌러 주세요.</div></div>
{ad()}
<div class="card-grid">
<a class="card" href="/kwh/"><b>📊 사용량별 요금표</b><span>300kWh는 얼마? 10~2,000kWh</span></a>
<a class="card" href="/appliance/"><b>🔌 가전제품별 요금</b><span>에어컨·전기장판·히터 하루 몇 시간</span></a>
<a class="card" href="/month/"><b>📅 월별 요금</b><span>여름·겨울 누진 구간</span></a>
<a class="card" href="/nujin/"><b>📈 누진제 구간</b><span>단계별 단가와 슈퍼유저</span></a>
</div>
<h2 class="group-title">🔥 많이 찾는 사용량</h2>
{chips([("%dkWh" % k, kpath(k)) for k in pop])}
<h2 class="group-title">🔥 많이 찾는 가전</h2>
{chips([("에어컨 하루 8시간", hours_path("스탠드-에어컨", 8)), ("벽걸이 에어컨 하루 10시간", hours_path("벽걸이-에어컨", 10)), ("전기장판 하루 8시간", hours_path("전기장판", 8)), ("전기히터 하루 4시간", hours_path("전기히터", 4)), ("제습기 하루 8시간", hours_path("제습기", 8)), ("온수매트 하루 8시간", hours_path("온수매트", 8))])}
<p class="lead">우아전기요금은 한국전력 주택용 전기요금표({TARIFF_DATE} 시행)와 기후환경요금·연료비조정요금({ADJ_LABEL})으로 한 달 전기요금을 계산합니다. 부가세 10%와 전력산업기반기금 2.7%를 포함한 청구 예상 금액이며, 계산 방법은 <a href="/about/">계산 기준</a>에 공개했습니다.</p>
<script>window.TARIFF={js_constants()};</script>
<script src="/assets/js/calc.js"></script>
"""
    faq = [("300kWh 쓰면 전기요금이 얼마인가요?", f"주택용 저압 봄·가을 기준 약 {won(total(300))}원, 여름(7~8월) 약 {won(total(300, 'low', 'summer'))}원입니다."),
           ("계산 결과가 고지서와 다른 이유는?", "검침 기간이 두 계절에 걸치면 요금이 일수에 따라 나뉘어 계산되고, 복지·대가족 할인, 아파트 단일계약 방식, TV 수신료 등이 고지서에 따로 반영되기 때문입니다.")]
    write("/", layout("/", "우아전기요금 — 전기요금 계산기·사용량별 요금표·가전제품별 전기요금", "한 달 전기 사용량(kWh)만 넣으면 주택용 누진제 전기요금을 계산. 300kWh는 얼마? 에어컨·전기장판 하루 몇 시간이면 얼마? 여름·겨울·아파트 고압 비교.", body, faq), "1.0")

def page_about():
    body = f"""
<div class="page-head"><h1>계산 기준</h1><p>어떤 요금표와 방법으로 계산했는지 공개합니다</p></div>
<h2 class="group-title">📘 요금표</h2><p class="lead">한국전력 전기공급약관의 주택용 전력 요금표({TARIFF_DATE} 시행)를 사용합니다. 저압 기본요금 910·1,600·7,300원, 전력량요금 120.0·214.6·307.3원/kWh, 고압 기본요금 730·1,260·6,060원, 전력량요금 105.0·174.0·242.3원/kWh입니다.</p>
<h2 class="group-title">➕ 추가 항목</h2><p class="lead">기후환경요금 {CLIMATE:g}원/kWh, 연료비조정요금 {FUEL:g}원/kWh({ADJ_LABEL}), 부가가치세 10%(원 미만 반올림), 전력산업기반기금 2.7%(10원 미만 절사), 청구금액 10원 미만 절사로 계산했습니다. 연료비조정요금은 분기마다 바뀔 수 있습니다.</p>
<h2 class="group-title">⚠️ 실제 고지서와 다를 수 있는 경우</h2><p class="lead">검침일이 월 중간이면 두 계절 요금이 일수에 따라 나뉘어 적용되고, 복지할인(장애인·기초생활수급자 등)·대가족·출산가구 할인, 아파트 종합계약·단일계약 방식, TV 수신료, 사용량 조정 등은 반영하지 않았습니다. 가전제품 소비전력은 흔한 제품의 대략값입니다.</p>
<h2 class="group-title">📬 문의·정정</h2><p class="lead">오류 제보는 {CONTACT}로 보내 주세요.</p>
"""
    write("/about/", layout("/about/", "계산 기준 — 주택용 전기요금표와 계산 방법", "우아전기요금이 사용하는 한국전력 주택용 요금표, 기후환경·연료비조정요금, 부가세·기금 계산 방법을 공개합니다.", body, None, [("홈", "/"), ("계산 기준", "/about/")]), "0.5")

def page_privacy():
    body = f"""
<div class="page-head"><h1>개인정보처리방침</h1></div>
<p class="lead">우아전기요금(wooajeongi.wooahouse.com, 이하 “서비스”)은 회원가입·로그인을 요구하지 않으며 이용자의 개인정보를 직접 수집하지 않습니다. 계산기에 입력한 값은 브라우저 안에서만 처리됩니다.</p>
<h3>자동 수집 정보</h3><p class="lead">서비스 개선을 위해 Google Analytics로 방문자 수·페이지뷰 등 익명 통계를 수집하며, Google AdSense와 쿠팡 파트너스는 맞춤 광고를 위해 쿠키를 사용할 수 있습니다. 쿠키는 브라우저 설정에서 비활성화할 수 있습니다. (<a href="https://policies.google.com/privacy">Google 개인정보처리방침</a>, <a href="https://policies.google.com/technologies/ads">Google 광고 정책</a>)</p>
<h3>쿠팡 파트너스</h3><p class="lead">일부 페이지에는 쿠팡 파트너스 활동의 일환으로 광고가 포함되어 있으며 이에 따른 수수료를 제공받을 수 있습니다.</p>
<h3>문의</h3><p class="lead">{CONTACT}</p>
<p class="note">최종 수정일: 2026년 12월 4일</p>
"""
    write("/privacy/", layout("/privacy/", "개인정보처리방침", "우아전기요금 개인정보처리방침", body, None, [("홈", "/"), ("개인정보처리방침", "/privacy/")]), sitemap=False)

def make_og():
    f = ROOT / "assets" / "og-image.png"
    if f.exists(): return
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return
    im = Image.new("RGB", (1200, 630), (180, 83, 9)); dr = ImageDraw.Draw(im)
    def font(sz):
        for n in ("malgunbd.ttf", "malgun.ttf", "NanumGothicBold.ttf"):
            try: return ImageFont.truetype(n, sz)
            except Exception: pass
        return ImageFont.load_default()
    dr.rounded_rectangle((90, 90, 1110, 540), 40, fill=(255, 255, 255))
    dr.text((150, 150), "우아전기요금", font=font(110), fill=(120, 53, 15))
    dr.text((150, 300), "사용량별 · 가전제품별 · 월별", font=font(52), fill=(31, 41, 55))
    dr.text((150, 380), "주택용 누진제 전기요금 계산", font=font(54), fill=(31, 41, 55))
    dr.text((150, 470), "wooajeongi.wooahouse.com", font=font(34), fill=(107, 114, 128))
    im.save(f)

def main():
    t0 = time.time(); make_og()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    for nf in ROOT.glob("naver*.html"): shutil.copy(nf, OUT / nf.name)
    for k in KWH_LIST: page_kwh(k)
    hub_kwh()
    for a in AP: page_appliance(a)
    hub_appliance()
    for m in range(1, 13): page_month(m)
    hub_month(); page_nujin(); page_home(); page_about(); page_privacy()
    today = time.strftime("%Y-%m-%d")
    urls = "".join("<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>" % (BASE, q(p), today, pr) for p, pr in WRITTEN)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % urls, encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE, encoding="utf-8")
    (OUT / "CNAME").write_text("wooajeongi.wooahouse.com\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    nf = layout("/404.html", "페이지를 찾을 수 없습니다", "요청한 페이지를 찾을 수 없습니다.", '<div class="page-head"><h1>페이지를 찾을 수 없습니다</h1></div><div class="chips"><a class="chip" href="/">전기요금 계산기</a><a class="chip" href="/kwh/">사용량별 요금표</a></div>', None, None, noindex=True)
    (OUT / "404.html").write_text(nf, encoding="utf-8")
    print("pages", len(WRITTEN), "elapsed", round(time.time() - t0), "s")

if __name__ == "__main__":
    main()
