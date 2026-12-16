/* 기출이음 — 상단 메뉴 (전문자격 · 기술자격 하위 메뉴 펼치기)
 *
 * 2026-12-16 사용자 지시: 전문자격·기술자격 메뉴를 누르면 아래로 하위 메뉴가 펼쳐지고,
 * 바깥을 누르거나 ESC, 다른 메뉴를 누르면 접힌다. 모바일(≤720px)에서는 ☰ 버튼이 메뉴 판을
 * 열고, 그 안에서 같은 하위 메뉴가 펼쳐진다. 열림 상태는 aria-expanded 로 알린다.
 */
(function () {
  "use strict";

  var header = document.querySelector(".site-header");
  if (!header) return;

  var toggle = header.querySelector("[data-nav-toggle]");
  var drops = Array.prototype.slice.call(header.querySelectorAll("[data-drop]"));

  function setOpen(drop, on) {
    drop.classList.toggle("is-open", on);
    var b = drop.querySelector("[data-drop-btn]");
    if (b) b.setAttribute("aria-expanded", on ? "true" : "false");
  }

  function closeDrops(except) {
    drops.forEach(function (d) { if (d !== except) setOpen(d, false); });
  }

  function closeNav() {
    header.classList.remove("nav-open");
    if (toggle) {
      toggle.setAttribute("aria-expanded", "false");
      toggle.setAttribute("aria-label", "메뉴 열기");
    }
    closeDrops(null);
  }

  drops.forEach(function (drop) {
    var btn = drop.querySelector("[data-drop-btn]");
    if (!btn) return;
    btn.addEventListener("click", function (e) {
      e.preventDefault();
      e.stopPropagation();
      var on = !drop.classList.contains("is-open");
      closeDrops(drop);
      setOpen(drop, on);
    });
  });

  if (toggle) {
    toggle.addEventListener("click", function () {
      var on = !header.classList.contains("nav-open");
      header.classList.toggle("nav-open", on);
      toggle.setAttribute("aria-expanded", on ? "true" : "false");
      toggle.setAttribute("aria-label", on ? "메뉴 닫기" : "메뉴 열기");
      if (!on) closeDrops(null);
    });
  }

  /* 바깥을 누르면 모두 접는다 */
  document.addEventListener("click", function (e) {
    if (header.contains(e.target)) return;
    closeNav();
  });

  /* ESC — 열린 하위 메뉴를 먼저 접고, 그다음 모바일 메뉴 판을 접는다 */
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape" && e.key !== "Esc") return;
    var open = null;
    for (var i = 0; i < drops.length; i++) {
      if (drops[i].classList.contains("is-open")) { open = drops[i]; break; }
    }
    if (open) {
      var b = open.querySelector("[data-drop-btn]");
      setOpen(open, false);
      if (b) b.focus();
      return;
    }
    if (header.classList.contains("nav-open")) {
      closeNav();
      if (toggle) toggle.focus();
    }
  });

  /* 하위 메뉴의 자격을 누르면(페이지 이동 포함) 메뉴를 접는다 */
  header.addEventListener("click", function (e) {
    var a = e.target.closest ? e.target.closest("a") : null;
    if (a && a.closest(".nav-menu")) closeNav();
  });

  /* 화면이 넓어지면 모바일 메뉴 판 상태를 되돌린다 */
  window.addEventListener("resize", function () {
    if (window.innerWidth > 720 && header.classList.contains("nav-open")) closeNav();
  });
})();
