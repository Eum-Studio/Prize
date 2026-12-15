/* 기출이음 — 광고 로더 (Google AdSense · 카카오 애드핏 · 쿠팡 파트너스)
 *
 * 아래 CONFIG에 발급값/링크만 넣으면 바로 켜진다. 비어 있는 매체는 아무것도 그리지 않는다.
 *
 *  adsense.client   AdSense 승인 후 ca-pub-XXXXXXXXXXXX
 *  adsense.slot     기본 광고 단위 ID
 *  adsense.slots    슬롯별 광고 단위 ID. { "home-mid": "1234567890" }
 *  adfit.units      슬롯별 애드핏 단위 ID. { "home-mid": "DAN-xxxx" }
 *                   크기를 따로 잡으려면 { "home-mid": { unit: "DAN-xxxx", width: 320, height: 100 } }
 *  coupang.partnersId  쿠팡 파트너스 ID (AF4000158). 링크는 콘솔의 링크 생성기에서 발급해 items에 넣는다.
 *  coupang.items    쿠팡 파트너스 링크. [ { title, desc, price, url, badge } ]
 *  coupang.widget   다이나믹 배너(캐러셀) 설정 { id, trackingCode, template, height }
 *  coupang.limit    한 블록에 보여 줄 개수(기본 3)
 *
 * 쿠팡 파트너스 링크를 넣으면 공정위 대가성 안내문이 링크 블록 안에 자동으로 붙는다.
 * 응시 화면(cbt.html)에도 슬롯이 있다 — 문제 카드 아래·결과 화면·데스크톱 우측 레일뿐이다.
 * 광고를 켜면 .ad-slot / .partner-slot 이 화면에 나타나고, 미리 잡아 둔 높이 안에 광고가 들어가
 * 레이아웃 이동(CLS)이 생기지 않는다. 슬롯은 본문과 구분된 컨테이너 안에만 있고 버튼과 붙어 있지 않다.
 */
(function () {
  "use strict";

  var CONFIG = {
    adsense: {
      client: "ca-pub-4659740942773066",   // 2026-12-13 등록
      slot: "",             // 기본 광고 단위(승인 후 발급)
      slots: {}             // 선택: { "home-mid": "1234567890", "bottom": "0987654321" }
    },
    adfit: {
      units: {}             // 예: { "home-mid": "DAN-abcdefghij" }
    },
    coupang: {
      partnersId: "AF4000158",  // 쿠팡 파트너스 ID (2026-12-14 발급)
      // 다이나믹 배너(캐러셀). .partner-slot 안에 iframe으로 붙고, 높이는 CSS에서 140px로 예약된다.
      widget: {
        id: "1066289",
        trackingCode: "AF4000158",
        template: "carousel",
        height: 140
      },
      limit: 3,
      items: []             // 예: [{ title: "2027 공인중개사 1차 기본서 세트", desc: "학개론·민법", price: "42,000원", url: "https://link.coupang.com/a/..." }]
    }
  };

  if (/\/cbt\.html$/.test(location.pathname) && !document.querySelector(".ad-slot[data-ad],.partner-slot[data-partner]")) return;

  var adsenseOn = !!(CONFIG.adsense.client &&
    (CONFIG.adsense.slot || Object.keys(CONFIG.adsense.slots || {}).length));
  var adfitUnits = CONFIG.adfit.units || {};
  var adfitOn = Object.keys(adfitUnits).some(function (k) { return !!adfitUnits[k]; });
  var coupangItems = (CONFIG.coupang.items || []).filter(function (it) { return it && it.url; });
  var coupangWidget = CONFIG.coupang.widget || null;
  var coupangOn = coupangItems.length > 0 || !!(coupangWidget && coupangWidget.id && coupangWidget.trackingCode);

  if (!adsenseOn && !adfitOn && !coupangOn) return;

  function loadScript(src, extra) {
    var s = document.createElement("script");
    s.async = true;
    s.src = src;
    Object.keys(extra || {}).forEach(function (k) { s.setAttribute(k, extra[k]); });
    document.head.appendChild(s);
    return s;
  }

  if (adsenseOn) {
    loadScript("https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=" + encodeURIComponent(CONFIG.adsense.client),
      { crossorigin: "anonymous" });
  }

  var adfitLoaded = false;

  function mountAdsense(slotEl, unit) {
    slotEl.classList.add("show");
    var inner = slotEl.querySelector(".ad-inner");
    if (inner) inner.remove();
    var ins = document.createElement("ins");
    ins.className = "adsbygoogle";
    ins.style.display = "block";
    ins.style.minHeight = "120px";
    ins.setAttribute("data-ad-client", CONFIG.adsense.client);
    ins.setAttribute("data-ad-slot", unit);
    ins.setAttribute("data-ad-format", "auto");
    ins.setAttribute("data-full-width-responsive", "true");
    slotEl.appendChild(ins);
    (window.adsbygoogle = window.adsbygoogle || []).push({});
  }

  function mountAdfit(slotEl, cfg) {
    var unit = typeof cfg === "string" ? { unit: cfg } : cfg;
    if (!unit || !unit.unit) return;
    var width = unit.width || 320;
    var height = unit.height || 100;
    slotEl.classList.add("show");
    var inner = slotEl.querySelector(".ad-inner");
    if (inner) inner.remove();
    var ins = document.createElement("ins");
    ins.className = "kakao_ad_area";
    ins.style.display = "none";
    ins.setAttribute("data-ad-unit", unit.unit);
    ins.setAttribute("data-ad-width", String(width));
    ins.setAttribute("data-ad-height", String(height));
    slotEl.appendChild(ins);
    if (!adfitLoaded) {
      adfitLoaded = true;
      loadScript("//t1.daumcdn.net/kas/static/ba.min.js");
    }
  }

  function mountOneSlot(slotEl) {
    if (slotEl.getAttribute("data-mounted") === "1") return;
    // 응시 화면의 문항 묶음 밴드는 숨은 동안 채우지 않는다(보일 때 CBT_ADS_REFRESH 가 다시 부른다)
    if (slotEl.closest(".ad-band[hidden]")) return;
    var key = slotEl.getAttribute("data-ad") || "default";
    var adsenseUnit = adsenseOn ? (CONFIG.adsense.slots[key] || CONFIG.adsense.slot) : "";
    if (adsenseUnit) {
      slotEl.setAttribute("data-mounted", "1");
      mountAdsense(slotEl, adsenseUnit);
      return;
    }
    var adfitUnit = adfitUnits[key];
    if (adfitUnit) {
      slotEl.setAttribute("data-mounted", "1");
      mountAdfit(slotEl, adfitUnit);
    }
  }

  function mountSlots() {
    Array.prototype.forEach.call(document.querySelectorAll(".ad-slot[data-ad]"), mountOneSlot);
  }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    return n;
  }

  function widgetSrc(width, height) {
    return "https://ads-partners.coupang.com/widgets.html"
      + "?id=" + encodeURIComponent(coupangWidget.id)
      + "&template=" + encodeURIComponent(coupangWidget.template || "carousel")
      + "&trackingCode=" + encodeURIComponent(coupangWidget.trackingCode)
      + "&subId="
      + "&width=" + encodeURIComponent(width)
      + "&height=" + encodeURIComponent(height)
      + "&tsource=";
  }

  function mountCoupangWidget(box, width) {
    var height = parseInt(coupangWidget.height, 10) || 140;
    var frame = document.createElement("iframe");
    frame.src = widgetSrc(width, height);
    frame.width = String(width);
    frame.height = String(height);
    frame.title = "쿠팡 파트너스 추천 상품";
    frame.setAttribute("frameborder", "0");
    frame.setAttribute("scrolling", "no");
    frame.setAttribute("referrerpolicy", "unsafe-url");
    frame.style.width = "100%";
    frame.style.height = height + "px";
    frame.style.border = "0";
    var wrap = el("div", "partner-widget");
    wrap.appendChild(frame);
    box.appendChild(wrap);
  }

  function mountCoupang() {
    if (!coupangOn) return;
    var nodes = document.querySelectorAll(".partner-slot[data-partner]");
    var items = coupangItems.slice(0, CONFIG.coupang.limit || 3);
    Array.prototype.forEach.call(nodes, function (slotEl) {
      if (slotEl.getAttribute("data-mounted") === "1") return;
      if (slotEl.closest(".ad-band[hidden]")) return;
      slotEl.setAttribute("data-mounted", "1");
      var inner = slotEl.querySelector(".ad-inner");
      if (inner) inner.remove();

      var box = el("div", "partner-card");
      var head = el("div", "partner-head");
      head.appendChild(el("span", "partner-tag", "수험서·용품"));
      head.appendChild(el("h3", "", slotEl.getAttribute("data-title") || "공인중개사 1차 수험서·용품 추천"));
      box.appendChild(head);

      // 다이나믹 배너 (쿠팡 파트너스 콘솔 발급 코드 그대로)
      if (coupangWidget && coupangWidget.id && coupangWidget.trackingCode) {
        mountCoupangWidget(box, Math.max(280, Math.min(680, Math.round(window.innerWidth - 80))));
      }

      var grid = el("div", "partner-grid");
      items.forEach(function (it) {
        var a = document.createElement("a");
        a.className = "partner-item";
        a.href = it.url;
        a.target = "_blank";
        a.rel = "sponsored nofollow noopener";
        if (it.badge) a.appendChild(el("span", "partner-badge", it.badge));
        a.appendChild(el("b", "partner-title", it.title || "추천 상품"));
        if (it.desc) a.appendChild(el("span", "partner-desc", it.desc));
        if (it.price) a.appendChild(el("span", "partner-price", it.price));
        grid.appendChild(a);
      });
      box.appendChild(grid);

      if (coupangItems.length) {
        box.appendChild(el("p", "partner-disclosure",
          "이 페이지의 추천 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."));
      } else {
        box.appendChild(el("p", "partner-disclosure",
          "이 페이지의 추천 상품·배너는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."));
      }

      slotEl.appendChild(box);
      slotEl.classList.add("show");
    });
  }

  function mount() {
    mountSlots();
    mountCoupang();
  }

  // 앱이 슬롯을 늦게 보여 줄 수 있으므로(응시 화면의 문항 묶음 광고) 다시 훑는 함수를 노출한다.
  window.CBT_ADS_REFRESH = mount;

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mount);
  else mount();
})();
