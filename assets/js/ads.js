/* 중개사 CBT — Google AdSense 로더
 *
 * 광고를 켜려면 아래 CONFIG만 채우면 된다.
 *   1) AdSense 승인 후 광고 단위를 만들고 data-ad-slot 값을 받는다.
 *   2) client 에 ca-pub-XXXXXXXXXXXX 숫자를 넣는다.
 *   3) slot 에 광고 단위 ID를 넣는다. (형식/본문 슬롯을 나눠 쓰려면 slots 사용)
 *
 * 이 파일은 응시 화면(cbt.html)에서는 로드되지 않는다(무광고 원칙).
 * 광고를 켜면 .ad-slot 이 화면에 나타나고, 미리 잡아 둔 높이(min-height) 안에 광고가 들어가
 * 레이아웃 이동(CLS)이 생기지 않는다. 슬롯은 본문과 구분된 컨테이너 안에만 있고 버튼과 붙어 있지 않다.
 */
(function () {
  "use strict";

  var CONFIG = {
    client: "",           // 예: "ca-pub-1234567890123456"
    slot: "",             // 기본 광고 단위
    slots: {}             // 선택: { "home-mid": "1234567890", "bottom": "0987654321" }
  };

  if (!CONFIG.client || !CONFIG.slot && !Object.keys(CONFIG.slots).length) return;
  if (/\/cbt\.html$/.test(location.pathname)) return;

  var s = document.createElement("script");
  s.async = true;
  s.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=" + CONFIG.client;
  s.crossOrigin = "anonymous";
  document.head.appendChild(s);

  function mount() {
    var nodes = document.querySelectorAll(".ad-slot[data-ad]");
    Array.prototype.forEach.call(nodes, function (slotEl) {
      var key = slotEl.getAttribute("data-ad") || "default";
      var unit = CONFIG.slots[key] || CONFIG.slot;
      if (!unit) return;
      slotEl.classList.add("show");
      var inner = slotEl.querySelector(".ad-inner");
      if (inner) inner.remove();
      var ins = document.createElement("ins");
      ins.className = "adsbygoogle";
      ins.style.display = "block";
      ins.style.minHeight = "120px";
      ins.setAttribute("data-ad-client", CONFIG.client);
      ins.setAttribute("data-ad-slot", unit);
      ins.setAttribute("data-ad-format", "auto");
      ins.setAttribute("data-full-width-responsive", "true");
      slotEl.appendChild(ins);
      (window.adsbygoogle = window.adsbygoogle || []).push({});
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mount);
  else mount();
})();
