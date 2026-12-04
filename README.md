# 우아전기요금 (wooajeongi.wooahouse.com)
주택용 전기요금 pSEO 정적 사이트: 사용량별(10~2,000kWh)·가전제품별(하루 사용시간)·월별·누진제 페이지와 계산기.
- 빌드: `python scripts/build_site.py` → `_site/` / 검증: `python scripts/check_site.py`
- 요금 단가는 `scripts/tariff.py` 한 곳에만 있음(홈 계산기 JS도 빌드 때 이 값을 주입). 한전 요금 개편·연료비조정요금(분기) 고시 때 여기만 고치고 다시 빌드.
- 현재 값: 주택용 요금표 2023.11.9 시행, 기후환경 9원/kWh, 연료비조정 +5원/kWh(2026 4분기), 기금 2.7%, 부가세 10%.
- 배포: GitHub Actions(deploy.yml). 네이버 토큰은 `scripts/common.py` NAVER_TOKEN, 인증 파일은 루트 `naver*.html`
