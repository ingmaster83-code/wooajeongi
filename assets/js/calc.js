(function () {
  var go = document.getElementById('go'); if (!go || !window.TARIFF) return;
  var T = window.TARIFF;
  function season(m) { return (m === 7 || m === 8) ? 'summer' : ((m === 12 || m === 1 || m === 2) ? 'winter' : 'other'); }
  function fmt(x) { return Math.round(x).toLocaleString('ko-KR'); }
  function bill(k, v, s) {
    var r = T.RATES[v], S = T.SEASONS[s], b1 = S.bounds[0], b2 = S.bounds[1];
    var tier = k <= b1 ? 1 : (k <= b2 ? 2 : 3);
    var base = r.base[tier - 1], e = r.energy;
    var energy = Math.min(k, b1) * e[0] + Math.max(0, Math.min(k, b2) - b1) * e[1];
    if (S["super"] && k > T.SUPER) energy += (T.SUPER - b2) * e[2] + (k - T.SUPER) * r["super"];
    else energy += Math.max(0, k - b2) * e[2];
    energy = Math.floor(energy + 1e-9);
    var climate = Math.floor(k * T.CLIMATE + 1e-9), fuel = Math.floor(k * T.FUEL + 1e-9);
    var sub = base + energy + climate + fuel;
    var vat = Math.floor(sub * T.VAT + 0.5), fund = Math.floor(sub * T.FUND / 10 + 1e-9) * 10;
    return { tier: tier, sub: sub, vat: vat, fund: fund, total: Math.floor((sub + vat + fund) / 10 + 1e-9) * 10 };
  }
  go.addEventListener('click', function () {
    var k = parseInt(document.getElementById('k').value, 10), m = parseInt(document.getElementById('m').value, 10), v = document.getElementById('v').value;
    var o = document.getElementById('out');
    if (!isFinite(k) || k < 0) { o.textContent = '사용량을 0 이상의 숫자로 입력해 주세요.'; return; }
    var b = bill(k, v, season(m));
    o.innerHTML = '<b>' + m + '월 ' + fmt(k) + 'kWh → 약 ' + fmt(b.total) + '원</b><br><small>누진 ' + b.tier + '단계 · 전기요금계 ' + fmt(b.sub) + '원 + 부가세 ' + fmt(b.vat) + '원 + 전력기반기금 ' + fmt(b.fund) + '원 (10원 미만 절사)</small>';
  });
})();
