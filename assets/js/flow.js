/* 기출이음 — 순차 선택 (① 자격증 → ② 연도 → ③ 차수 → 1교시부터 과목)
 *
 * 화면 구조는 build.py가 정적으로 만들고, 이 파일은 고른 값에 따라 패널을 열고 닫는 일만 한다.
 * JS가 없으면 기본값(최신 연도 · 1차)의 교시·과목이 그대로 보인다.
 * 주소 해시로 선택을 공유한다: #pick-2024-2 (연도·차수), #stage-2-1 (옛 링크 호환).
 */
(function () {
  "use strict";

  var YEAR_DEFAULT_STAGE = 1;

  function each(list, fn) { Array.prototype.forEach.call(list, fn); }

  function closest(el, sel) {
    while (el && el.nodeType === 1) {
      if (el.matches ? el.matches(sel) : false) return el;
      el = el.parentNode;
    }
    return null;
  }

  function init(root) {
    var certChips = root.querySelectorAll("[data-cert-chip]");
    var yearChips = root.querySelectorAll("[data-year-chip]");
    var stageChips = root.querySelectorAll("[data-stage-chip]");
    var panels = root.querySelectorAll(".flow-panel");
    var hint = root.querySelector("[data-hint]");
    var live = root.querySelector("[data-live]");
    var valCert = root.querySelector('[data-val="cert"]');
    var valYear = root.querySelector('[data-val="year"]');
    var valStage = root.querySelector('[data-val="stage"]');

    var state = {
      cert: root.getAttribute("data-cert") || "broker",
      year: parseInt(root.getAttribute("data-year-default"), 10),
      stage: parseInt(root.getAttribute("data-stage-default"), 10) || YEAR_DEFAULT_STAGE
    };

    function panelOf(cert, year, stage) {
      for (var i = 0; i < panels.length; i++) {
        var p = panels[i];
        if (p.getAttribute("data-cert") === cert &&
            p.getAttribute("data-year") === String(year) &&
            p.getAttribute("data-stage") === String(stage)) return p;
      }
      return null;
    }

    function has(year, stage) {
      var p = panelOf(state.cert, year, stage);
      return !!p && p.getAttribute("data-missing") !== "1";
    }

    function yearsOf(cert) {
      var out = [];
      each(panels, function (p) {
        if (p.getAttribute("data-cert") !== cert) return;
        var y = parseInt(p.getAttribute("data-year"), 10);
        if (out.indexOf(y) < 0) out.push(y);
      });
      return out.sort(function (a, b) { return b - a; });
    }

    function newestYearWith(stage) {
      var years = yearsOf(state.cert);
      for (var i = 0; i < years.length; i++) {
        if (has(years[i], stage)) return years[i];
      }
      return years[0] || state.year;
    }

    function certName(id) {
      var el = root.querySelector('[data-cert-chip][data-cert="' + id + '"] b');
      if (el) return el.textContent;
      return root.getAttribute("data-cert-name") || id;
    }

    function showHint(msg) {
      if (!hint) return;
      if (!msg) { hint.hidden = true; hint.textContent = ""; return; }
      hint.hidden = false;
      hint.textContent = msg;
    }

    function announce() {
      if (!live) return;
      var p = panelOf(state.cert, state.year, state.stage);
      if (!p) { live.textContent = ""; return; }
      if (p.getAttribute("data-missing") === "1") {
        live.textContent = state.year + "년 " + state.stage + "차는 준비 중입니다.";
        return;
      }
      var sum = p.querySelector(".flow-sum");
      live.textContent = sum ? sum.textContent : state.year + "년 " + state.stage + "차";
    }

    function render() {
      if (!panelOf(state.cert, state.year, state.stage)) {
        state.stage = has(state.year, 1) ? 1 : 2;
      }
      each(panels, function (p) {
        var on = p.getAttribute("data-cert") === state.cert &&
                 p.getAttribute("data-year") === String(state.year) &&
                 p.getAttribute("data-stage") === String(state.stage);
        p.classList.toggle("is-on", on);
      });
      each(yearChips, function (b) {
        var on = parseInt(b.getAttribute("data-year"), 10) === state.year;
        b.classList.toggle("is-on", on);
        b.setAttribute("aria-pressed", on ? "true" : "false");
      });
      each(stageChips, function (b) {
        var s = parseInt(b.getAttribute("data-stage"), 10);
        var on = s === state.stage;
        var ok = has(state.year, s);
        b.classList.toggle("is-on", on);
        b.classList.toggle("is-muted", !ok);
        b.setAttribute("aria-pressed", on ? "true" : "false");
        var sub = b.querySelector(".fc-sub");
        if (sub) sub.textContent = ok ? (b.getAttribute("data-sub") || "") : "준비 중";
      });
      each(certChips, function (b) {
        var on = b.getAttribute("data-cert") === state.cert;
        b.classList.toggle("is-on", on);
        b.setAttribute("aria-pressed", on ? "true" : "false");
      });
      if (valCert && !valCert.classList.contains("fs-link")) valCert.textContent = certName(state.cert);
      if (valYear) valYear.textContent = state.year + "년";
      if (valStage) valStage.textContent = state.stage + "차";
      announce();
    }

    function writeHash() {
      var h = "#pick-" + state.year + "-" + state.stage;
      if (location.hash === h) return;
      try { history.replaceState(null, "", h); } catch (e) { location.hash = h; }
    }

    function scrollTo(el) {
      if (!el || !el.scrollIntoView) return;
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    /* 옛 링크(#stage-1-1 · #stage-2-1 · #stage-2-2)와 새 링크(#pick-2024-2)를 모두 받는다. */
    function applyHash() {
      var h = (location.hash || "").replace(/^#/, "");
      var m = /^pick-(\d{4})-([12])$/.exec(h);
      if (m) {
        state.year = parseInt(m[1], 10);
        state.stage = parseInt(m[2], 10);
        if (!panelOf(state.cert, state.year, state.stage)) state.year = yearsOf(state.cert)[0];
        render();
        return true;
      }
      m = /^stage-([12])-([12])$/.exec(h);
      if (m) {
        state.stage = parseInt(m[1], 10);
        if (!has(state.year, state.stage)) state.year = newestYearWith(state.stage);
        render();
        var row = document.getElementById("stage-" + m[1] + "-" + m[2] + "-" + state.year);
        scrollTo(row || root);
        return true;
      }
      return false;
    }

    each(certChips, function (b) {
      b.addEventListener("click", function () {
        var cid = b.getAttribute("data-cert");
        if (!panelOf(cid, state.year, state.stage)) {
          var years = yearsOf(cid);
          if (!years.length) {
            showHint(certName(cid) + "는 기출 수록을 준비 중입니다. 수록이 끝나면 같은 화면으로 열립니다.");
            return;
          }
          state.cert = cid;
          state.year = years[0];
          state.stage = 1;
        } else {
          state.cert = cid;
        }
        showHint("");
        render();
        writeHash();
      });
    });

    each(yearChips, function (b) {
      b.addEventListener("click", function () {
        state.year = parseInt(b.getAttribute("data-year"), 10);
        if (!has(state.year, state.stage)) state.stage = has(state.year, 1) ? 1 : 2;
        showHint("");
        render();
        writeHash();
      });
    });

    each(stageChips, function (b) {
      b.addEventListener("click", function () {
        state.stage = parseInt(b.getAttribute("data-stage"), 10);
        showHint("");
        render();
        writeHash();
        var p = panelOf(state.cert, state.year, state.stage);
        if (p && p.getAttribute("data-missing") === "1") scrollTo(p);
      });
    });

    /* '2024년 2차 보기' 같은 안내 버튼 — 연도·차수를 바로 바꾼다 */
    root.addEventListener("click", function (e) {
      var t = closest(e.target, "[data-pick]");
      if (!t) return;
      e.preventDefault();
      var parts = t.getAttribute("data-pick").split("-");
      state.year = parseInt(parts[0], 10);
      state.stage = parseInt(parts[1], 10);
      showHint("");
      render();
      writeHash();
    });

    window.addEventListener("hashchange", function () {
      if (applyHash()) return;
      if ((location.hash || "") === "#select") scrollTo(root);
    });

    render();
    if (!applyHash() && location.hash === "#select") scrollTo(root);
  }

  function boot() {
    each(document.querySelectorAll("[data-flow]"), init);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
