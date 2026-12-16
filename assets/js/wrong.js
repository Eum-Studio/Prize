/* 기출이음 — 오답노트 (/wrong/)
 *
 * 응시 화면(app.js)이 localStorage `cbt.wrong.v1`({ "회차ID:문항번호": {n:틀린 횟수, t:마지막 시각} })에
 * 남긴 기록을 읽어, 자격시험 → 회차 → 과목 → 문항 번호 순으로 묶어 보여 준다.
 * 고른 범위는 그대로 응시 화면으로 넘긴다.
 *   · 오답 다시 풀기 → cbt.html?exam=…&mode=wrong&subject=…
 *   · 해설 학습      → cbt.html?exam=…&mode=study&subject=…
 *   · 문항 번호      → cbt.html?exam=…&mode=study&subject=…&no=N
 * 기록은 이 브라우저에만 있고, 이 페이지는 읽기만 한다.
 */
(function () {
  "use strict";

  var LS_WRONG = "cbt.wrong.v1";
  var EXAMS = window.CBT_EXAMS || [];
  var CERTS = window.CBT_CERTS || [];
  var STAGE_ORDER = ["1-1", "2-1", "2-2"];
  var panel = document.getElementById("wnPanel");

  function read(key, fallback) {
    try { var v = localStorage.getItem(key); return v ? JSON.parse(v) : fallback; }
    catch (e) { return fallback; }
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  var examById = {}, certById = {};
  EXAMS.forEach(function (e) { examById[e.id] = e; });
  CERTS.forEach(function (c) { certById[c.id] = c; });

  function certOf(exam) {
    return certById[exam.cert || "broker"] || { id: "broker", name: "공인중개사", kind: "국가전문자격" };
  }
  function stageKeyOf(e) {
    return e.stageKey || ((e.track || "1차") === "2차" ? "2-1" : "1-1");
  }
  function examTitle(e) {
    return (e.label ? e.label + " " : "") + (e.stage || "");
  }
  function subjectOf(exam, no) {
    var subs = exam.subjects || [], found = null;
    for (var i = 0; i < subs.length; i++) {
      var qs = subs[i].questions || [];
      for (var j = 0; j < qs.length; j++) { if (qs[j].no === no) return subs[i]; }
    }
    return found;
  }

  /* ---------- 기록 읽기 ---------- */
  function collect() {
    var raw = read(LS_WRONG, {});
    var rows = [];   // {exam, cert, subject, nos:[]}
    var total = 0;
    var byExam = {};
    Object.keys(raw).forEach(function (key) {
      var i = key.lastIndexOf(":");
      if (i < 0) return;
      var examId = key.slice(0, i);
      var no = parseInt(key.slice(i + 1), 10);
      var exam = examById[examId];
      if (!exam || !no) return;
      var subj = subjectOf(exam, no);
      if (!subj) return;
      total++;
      var bucket = byExam[examId] || (byExam[examId] = { exam: exam, subjects: {} });
      var s = bucket.subjects[subj.id] || (bucket.subjects[subj.id] = { subject: subj, nos: [] });
      s.nos.push(no);
    });
    Object.keys(byExam).forEach(function (examId) {
      var b = byExam[examId];
      (b.exam.subjects || []).forEach(function (subj) {
        var s = b.subjects[subj.id];
        if (!s) return;
        s.nos.sort(function (a, b2) { return a - b2; });
        rows.push({ exam: b.exam, cert: certOf(b.exam), subject: subj, nos: s.nos });
      });
    });
    rows.sort(function (a, b) {
      var ya = parseInt(a.exam.year || 0, 10), yb = parseInt(b.exam.year || 0, 10);
      if (ya !== yb) return yb - ya;
      var ra = a.exam.round || 0, rb = b.exam.round || 0;
      if (ra !== rb) return rb - ra;
      var ka = STAGE_ORDER.indexOf(stageKeyOf(a.exam)), kb = STAGE_ORDER.indexOf(stageKeyOf(b.exam));
      if (ka !== kb) return ka - kb;
      return (a.subject.name || "").localeCompare(b.subject.name || "", "ko");
    });
    return { rows: rows, total: total };
  }

  var data = collect();
  var state = { view: "all", cert: "", exam: "", subject: "" };

  /* ---------- 필터 UI ---------- */
  function options(list, value, allLabel) {
    return '<option value="">' + esc(allLabel) + "</option>" + list.map(function (o) {
      return '<option value="' + esc(o.v) + '"' + (o.v === value ? " selected" : "") + ">" + esc(o.t) + "</option>";
    }).join("");
  }

  function filterBar() {
    var certs = [], exams = [], subs = [];
    var seenC = {}, seenE = {}, seenS = {};
    data.rows.forEach(function (r) {
      if (!seenC[r.cert.id]) { seenC[r.cert.id] = 1; certs.push({ v: r.cert.id, t: r.cert.name }); }
      if (!seenE[r.exam.id]) { seenE[r.exam.id] = 1; exams.push({ v: r.exam.id, t: examTitle(r.exam) }); }
      if (!seenS[r.subject.id]) { seenS[r.subject.id] = 1; subs.push({ v: r.subject.id, t: r.subject.name }); }
    });
    function tab(key, label) {
      return '<button type="button" class="wn-tab' + (state.view === key ? " is-on" : "") +
        '" data-view="' + key + '" aria-pressed="' + (state.view === key ? "true" : "false") + '">' + label + "</button>";
    }
    return '<div class="wn-tools">' +
      '<div class="wn-tabs" role="group" aria-label="묶어 보기">' +
      tab("all", "전체") + tab("cert", "자격별") + tab("round", "회차별") + tab("subject", "과목별") +
      "</div>" +
      '<div class="wn-selects">' +
      '<label class="wn-field"><span>자격</span><select data-filter="cert">' + options(certs, state.cert, "전체 자격") + "</select></label>" +
      '<label class="wn-field"><span>회차</span><select data-filter="exam">' + options(exams, state.exam, "전체 회차") + "</select></label>" +
      '<label class="wn-field"><span>과목</span><select data-filter="subject">' + options(subs, state.subject, "전체 과목") + "</select></label>" +
      "</div></div>";
  }

  /* ---------- 행 ---------- */
  function cbtLink(exam, subjectId, extra) {
    var q = "exam=" + encodeURIComponent(exam.id) + "&" + extra;
    if (subjectId) q += "&subject=" + encodeURIComponent(subjectId);
    return "../cbt.html?" + q;
  }

  function rowHTML(item, opts) {
    opts = opts || {};
    var ex = item.exam, sid = item.subject.id;
    var nos = item.nos.map(function (n) {
      return '<a class="wn-no" href="' + cbtLink(ex, sid, "mode=study&no=" + n) +
        '" title="' + esc(item.subject.name) + " " + n + '번 해설 보기">' + n + "번</a>";
    }).join("");
    var lead = "";
    if (opts.showCert) lead += '<span class="wn-tag">' + esc(item.cert.name) + "</span>";
    if (opts.showExam) lead += '<span class="wn-tag is-strong">' + esc(examTitle(ex)) + "</span>";
    if (opts.showSubject) lead += '<span class="wn-tag">' + esc(item.subject.name) + "</span>";
    return '<div class="wn-row">' +
      '<div class="wn-row-main">' + lead +
      '<span class="wn-count">' + item.nos.length + "문항</span></div>" +
      '<div class="wn-nos">' + nos + "</div>" +
      '<div class="wn-row-act">' +
      '<a class="btn btn-ghost btn-sm" href="' + cbtLink(ex, sid, "mode=study") + '">해설 학습</a>' +
      '<a class="btn btn-primary btn-sm" href="' + cbtLink(ex, sid, "mode=wrong") + '">오답 다시 풀기</a>' +
      "</div></div>";
  }

  function examHead(exam, count) {
    return '<div class="wn-head">' +
      '<div><b>' + esc(examTitle(exam)) + "</b>" +
      '<span class="wn-head-sub">' + esc(exam.date || "") + " · " + count + "문항 틀림</span></div>" +
      '<a class="btn btn-ghost btn-sm" href="' + cbtLink(exam, "", "mode=wrong") + '">이 회차 오답만 풀기</a>' +
      "</div>";
  }

  /* ---------- 보기 ---------- */
  function filtered() {
    return data.rows.filter(function (r) {
      if (state.cert && r.cert.id !== state.cert) return false;
      if (state.exam && r.exam.id !== state.exam) return false;
      if (state.subject && r.subject.id !== state.subject) return false;
      return true;
    });
  }

  function groupBy(rows, keyOf) {
    var out = [], seen = {};
    rows.forEach(function (r) {
      var k = keyOf(r);
      if (!seen[k]) { seen[k] = { key: k, rows: [], first: r }; out.push(seen[k]); }
      seen[k].rows.push(r);
    });
    return out;
  }

  function renderList(rows) {
    return rows.map(function (r) {
      return rowHTML(r, {
        showCert: state.view === "all" || state.view === "subject",
        showExam: state.view !== "round",
        showSubject: state.view !== "subject"
      });
    }).join("");
  }

  function viewHTML() {
    var rows = filtered();
    if (!rows.length) {
      return '<div class="wn-empty"><h3>조건에 맞는 오답이 없습니다</h3>' +
        '<p>필터를 바꾸거나 전체 보기로 돌아가세요.</p>' +
        '<button type="button" class="btn btn-ghost btn-sm" data-reset="1">필터 초기화</button></div>';
    }
    if (state.view === "cert") {
      return groupBy(rows, function (r) { return r.cert.id; }).map(function (g) {
        var exams = groupBy(g.rows, function (r) { return r.exam.id; });
        return '<section class="wn-card"><h3 class="wn-card-t">' + esc(g.first.cert.name) +
          ' <span class="wn-card-sub">' + esc(g.first.cert.kind) + " · " +
          exams.length + "개 회차</span></h3>" +
          exams.map(function (e) {
            return examHead(e.first.exam, e.rows.reduce(function (n, r) { return n + r.nos.length; }, 0)) +
              '<div class="wn-rows">' + e.rows.map(function (r) {
                return rowHTML(r, { showSubject: true });
              }).join("") + "</div>";
          }).join("") + "</section>";
      }).join("");
    }
    if (state.view === "round") {
      return groupBy(rows, function (r) { return r.exam.id; }).map(function (g) {
        var count = g.rows.reduce(function (n, r) { return n + r.nos.length; }, 0);
        return '<section class="wn-card">' + examHead(g.first.exam, count) +
          '<div class="wn-rows">' + g.rows.map(function (r) {
            return rowHTML(r, { showSubject: true });
          }).join("") + "</div></section>";
      }).join("");
    }
    if (state.view === "subject") {
      return groupBy(rows, function (r) { return r.subject.id + "|" + r.subject.name; }).map(function (g) {
        var count = g.rows.reduce(function (n, r) { return n + r.nos.length; }, 0);
        return '<section class="wn-card"><h3 class="wn-card-t">' + esc(g.first.subject.name) +
          ' <span class="wn-card-sub">' + g.rows.length + "개 회차 · " + count + "문항</span></h3>" +
          '<div class="wn-rows">' + g.rows.map(function (r) {
            return rowHTML(r, { showExam: true });
          }).join("") + "</div></section>";
      }).join("");
    }
    return '<section class="wn-card">' +
      '<h3 class="wn-card-t">틀린 문항 ' + data.total + "문항" +
      ' <span class="wn-card-sub">최근 회차부터</span></h3>' +
      '<div class="wn-rows">' + renderList(rows) + "</div></section>";
  }

  /* ---------- 빈 상태 ---------- */
  function emptyHTML() {
    var openCert = CERTS.filter(function (c) { return c.status === "open"; })[0];
    var href = openCert ? "../" + openCert.slug + "/index.html" : "../index.html";
    return '<div class="wn-empty is-first">' +
      '<span class="chip brand">오답노트</span>' +
      "<h3>아직 저장된 오답이 없습니다</h3>" +
      "<p>문제를 풀다 틀린 문항은 자동으로 이 브라우저에 쌓입니다. 회차·과목을 골라 문제를 푼 뒤 다시 이 화면으로 오면, " +
      "자격시험별·회차별·과목별로 모아 보여 드립니다.</p>" +
      '<ol class="wn-steps"><li><b>1</b>자격증을 고릅니다</li><li><b>2</b>연도 → 차수 → 교시·과목을 고릅니다</li>' +
      "<li><b>3</b>문제를 풀고 틀리면 이 화면에 쌓입니다</li></ol>" +
      '<div class="wn-empty-act"><a class="btn btn-primary" href="' + href + '">공인중개사 기출 풀기</a>' +
      '<a class="btn btn-ghost" href="../index.html">자격증 전체 보기</a></div>' +
      '<p class="wn-note">기록은 이 브라우저(localStorage)에만 저장되고 서버로 보내지 않습니다. ' +
      "다른 기기에서는 보이지 않습니다.</p></div>";
  }

  /* ---------- 그리기 ---------- */
  function paint() {
    if (!panel) return;
    if (!data.rows.length) { panel.innerHTML = emptyHTML(); return; }
    panel.innerHTML = filterBar() + viewHTML() +
      '<p class="wn-note">오답 기록은 이 브라우저에만 저장됩니다. ‘오답 다시 풀기’는 틀린 문항만, ' +
      "‘해설 학습’은 그 과목 전체를 해설과 함께 보여 줍니다. 문항 번호를 누르면 그 문항의 해설로 바로 갑니다.</p>";
    var c = document.getElementById("wnCnt"), e = document.getElementById("wnExams"), s = document.getElementById("wnSubj");
    if (c) c.textContent = data.total;
    if (e) e.textContent = Object.keys(data.rows.reduce(function (m, r) { m[r.exam.id] = 1; return m; }, {})).length;
    if (s) s.textContent = Object.keys(data.rows.reduce(function (m, r) { m[r.subject.id] = 1; return m; }, {})).length;
  }

  panel && panel.addEventListener("click", function (ev) {
    var tab = ev.target.closest ? ev.target.closest("[data-view]") : null;
    if (tab) {
      state.view = tab.getAttribute("data-view");
      paint();
      return;
    }
    if (ev.target.closest && ev.target.closest("[data-reset]")) {
      state = { view: "all", cert: "", exam: "", subject: "" };
      paint();
    }
  });

  panel && panel.addEventListener("change", function (ev) {
    var sel = ev.target.closest ? ev.target.closest("[data-filter]") : null;
    if (!sel) return;
    state[sel.getAttribute("data-filter")] = sel.value;
    paint();
  });

  paint();
  window.addEventListener("storage", function (e) {
    if (e.key === LS_WRONG) { data = collect(); paint(); }
  });
})();
