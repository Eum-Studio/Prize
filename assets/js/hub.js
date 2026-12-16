/* 허브 자격증 분류 탭 — 전문자격(기본) · 기술자격 · 공인자격.
   2026-12-16 사용자 지시: 분류를 누르면 그 분류의 자격 박스만 보인다. JS가 없으면
   build.py가 넣은 <noscript> 스타일로 세 분류가 모두 펼쳐진다. */
(function () {
  var tabs = Array.prototype.slice.call(document.querySelectorAll("[data-cert-tab]"));
  if (!tabs.length) return;
  var panels = Array.prototype.slice.call(document.querySelectorAll(".cert-group"));

  function show(g) {
    tabs.forEach(function (t) {
      var on = t.getAttribute("data-cert-tab") === g;
      t.classList.toggle("is-on", on);
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.setAttribute("tabindex", on ? "0" : "-1");
    });
    panels.forEach(function (p) {
      p.classList.toggle("is-on", p.getAttribute("data-group") === g);
    });
  }

  tabs.forEach(function (t, i) {
    t.addEventListener("click", function () {
      show(t.getAttribute("data-cert-tab"));
    });
    t.addEventListener("keydown", function (e) {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      e.preventDefault();
      var n = (i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length;
      show(tabs[n].getAttribute("data-cert-tab"));
      tabs[n].focus();
    });
  });

  // #certs-national 처럼 분류 앵커로 들어오면 그 탭을 연다.
  var m = (location.hash || "").match(/^#certs-(national|tech|public)$/);
  if (m) show(m[1]);
})();
