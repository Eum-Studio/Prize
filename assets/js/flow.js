/* 기출이음 — 단계별 노출 (② 연도 → ③ 차수 → 1교시부터 교시·과목 + 시작하기)
 *
 * 화면 구조는 build.py가 정적으로 만들고, 이 파일은 고른 값에 따라 다음 단계를 열고 닫는 일만 한다.
 *   ① 처음: 연도 선택지만 보인다(차수 줄과 결과 영역은 접힘).
 *   ② 연도를 고르면: 그 아래에 차수(1차·2차) 선택지가 열린다.
 *   ③ 차수까지 고르면: 1교시부터 오름차순 교시·과목과 ‘시작하기’ 버튼이 열린다.
 * JS가 없으면 연도 선택지만 보이고, 모든 회차는 아래 ‘전체 회차·교시 목록’(allrounds)으로 닿는다.
 * 주소 해시로 선택을 공유한다: #pick-2024-2 (연도·차수), #stage-2-1 (옛 링크 호환).
 */
(function () {
  "use strict";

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
    var stageRow = root.querySelector('[data-row="stage"]');
    var flowOut = root.querySelector(".flow-out");
    var hint = root.querySelector("[data-hint]");
    var live = root.querySelector("[data-live]");
    var valCert = root.querySelector('[data-val="cert"]');
    var valYear = root.querySelector('[data-val="year"]');
    var valStage = root.querySelector('[data-val="stage"]');
    var stepYear = valYear ? closest(valYear, ".flow-step") : null;
    var stepStage = valStage ? closest(valStage, ".flow-step") : null;

    /* 처음에는 아무것도 고르지 않는다 — 연도를 눌러야 차수가, 차수까지 눌러야 교시·과목이 열린다. */
    var state = {
      cert: root.getAttribute("data-cert") || "broker",
      year: 0,
      stage: 0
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
      return years[0] || 0;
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
      if (!state.year) { live.textContent = "연도를 고르면 차수 선택지가 열립니다."; return; }
      if (!state.stage) { live.textContent = state.year + "년 차수를 고르면 교시와 시작하기 버튼이 열립니다."; return; }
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
      var hasYear = state.year > 0;
      var hasStage = hasYear && state.stage > 0;
      if (hasStage && !panelOf(state.cert, state.year, state.stage)) {
        state.stage = 0;
        hasStage = false;
      }

      each(panels, function (p) {
        var on = hasStage &&
                 p.getAttribute("data-cert") === state.cert &&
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
        var on = hasStage && s === state.stage;
        var ok = hasYear && has(state.year, s);
        b.classList.toggle("is-on", on);
        b.classList.toggle("is-muted", hasYear && !ok);
        b.setAttribute("aria-pressed", on ? "true" : "false");
        var sub = b.querySelector(".fc-sub");
        if (sub) sub.textContent = !hasYear ? (b.getAttribute("data-sub") || "") : (ok ? (b.getAttribute("data-sub") || "") : "준비 중");
      });

      each(certChips, function (b) {
        var on = b.getAttribute("data-cert") === state.cert;
        b.classList.toggle("is-on", on);
        b.setAttribute("aria-pressed", on ? "true" : "false");
      });

      /* 단계별 노출 — 연도를 고르면 차수 줄, 차수까지 고르면 교시·과목과 시작하기 */
      if (stageRow) stageRow.classList.toggle("is-on", hasYear);
      if (flowOut) flowOut.classList.toggle("is-on", hasStage);

      if (valCert && !valCert.classList.contains("fs-link")) valCert.textContent = certName(state.cert);
      if (valYear) valYear.textContent = hasYear ? state.year + "년" : "선택 전";
      if (valStage) valStage.textContent = hasStage ? state.stage + "차" : "선택 전";
      if (stepYear) stepYear.classList.toggle("is-done", hasYear);
      if (stepStage) stepStage.classList.toggle("is-done", hasStage);

      announce();
    }

    function clearHash() {
      if (!location.hash) return;
      try { history.replaceState(null, "", location.pathname + location.search); }
      catch (e) { location.hash = ""; }
    }

    function writeHash() {
      if (!state.year || !state.stage) { clearHash(); return; }
      var h = "#pick-" + state.year + "-" + state.stage;
      if (location.hash === h) return;
      try { history.replaceState(null, "", h); } catch (e) { location.hash = h; }
    }

    function scrollTo(el) {
      if (!el || !el.scrollIntoView) return;
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    /* 새로 열린 단계가 화면 아래에 걸려 있으면 그만큼만 끌어올린다(모바일에서 한 번 더 찾지 않도록). */
    function revealInto(el) {
      if (!el || !el.getBoundingClientRect) return;
      var r = el.getBoundingClientRect();
      if (r.top > window.innerHeight - 72 || r.top < 0) scrollTo(el);
    }

    /* 옛 링크(#stage-1-1 · #stage-2-1 · #stage-2-2)와 새 링크(#pick-2024-2)를 모두 받는다.
       해시가 있으면 그 단계까지 펼쳐 보여 준다. */
    function applyHash() {
      var h = (location.hash || "").replace(/^#/, "");
      var m = /^pick-(\d{4})-([12])$/.exec(h);
      if (m) {
        var y = parseInt(m[1], 10);
        var s = parseInt(m[2], 10);
        if (!panelOf(state.cert, y, s)) { render(); return true; }
        state.year = y;
        state.stage = s;
        render();
        return true;
      }
      m = /^stage-([12])-([12])$/.exec(h);
      if (m) {
        var st = parseInt(m[1], 10);
        state.stage = st;
        state.year = newestYearWith(st);
        if (!state.year) state.stage = 0;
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
          state.year = 0;
          state.stage = 0;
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
        var y = parseInt(b.getAttribute("data-year"), 10);
        if (y === state.year) return;
        state.year = y;
        state.stage = 0;            /* 연도를 바꾸면 차수부터 다시 고른다 */
        showHint("");
        render();
        writeHash();
        revealInto(stageRow);
      });
    });

    each(stageChips, function (b) {
      b.addEventListener("click", function () {
        if (!state.year) {          /* 연도를 고르기 전에는 차수를 받지 않는다 */
          announce();
          return;
        }
        if (b.getAttribute("data-off") === "1") return;
        state.stage = parseInt(b.getAttribute("data-stage"), 10);
        showHint("");
        render();
        writeHash();
        var p = panelOf(state.cert, state.year, state.stage);
        if (p) revealInto(p.querySelector(".stage-row") || p);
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
