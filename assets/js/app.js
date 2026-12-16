/* 공인중개사 CBT — runner */
(function () {
  "use strict";

  var EXAMS = window.CBT_EXAMS || [];
  var LS = {
    wrong: "cbt.wrong.v1",
    bookmarks: "cbt.bookmarks.v1",
    stats: "cbt.stats.v1",
    theme: "cbt.theme.v1"
  };
  var CIRC = ["①", "②", "③", "④", "⑤"];

  // 복수정답 문항(answers 배열)과 단일정답(answer)을 함께 처리한다.
  function answerSet(q) { return q.answers && q.answers.length ? q.answers : [q.answer]; }
  function isRight(q, chosen) { return chosen !== undefined && chosen !== null && answerSet(q).indexOf(chosen + 1) > -1; }
  function answerText(q) { return answerSet(q).map(function (n) { return CIRC[n - 1]; }).join(" · "); }

  /* 해설 — 핵심 이유 한 줄 + 근거 조항·판례 + 선지별 쟁점 + 자세히 보기(접힘).
     data에 core·basis가 없으면 기존 explain·refs로 같은 구조를 만든다. */
  function coreOf(q) {
    if (q.core) return q.core;
    var t = (q.explain || "").trim();
    if (!t) return "";
    var m = t.match(/^[\s\S]*?[.?](?=\s|$)/);
    var first = m ? m[0].trim() : t;
    if (first.length < 60) {
      var rest = t.slice(first.length).trim();
      var m2 = rest.match(/^[\s\S]*?[.?](?=\s|$)/);
      if (m2) first += " " + m2[0].trim();
    }
    if (first.length > 210) {
      var cut = first.slice(0, 210);
      var marks = ["다. ", ". ", "? ", "! "];
      for (var i = 0; i < marks.length; i++) {
        var idx = cut.lastIndexOf(marks[i]);
        if (idx > 90) { first = cut.slice(0, idx + marks[i].length).trim(); break; }
      }
    }
    return first;
  }
  function basisOf(q) {
    if (q.basis && q.basis.length) {
      return q.basis.map(function (b) {
        return typeof b === "string" ? { kind: "law", label: b } : { kind: b.kind || "law", label: b.label || "" };
      });
    }
    return (q.refs || []).map(function (r) { return { kind: "law", label: r }; });
  }
  function explanationHTML(q) {
    // 채점 결과 배너에 이미 '정답 ④'가 나오므로 해설 블록에서는 태그를 되풀이하지 않는다.
    var html = "";
    var core = coreOf(q);
    if (core) {
      html += '<div class="exp-core"><p>' + esc(core) + "</p></div>";
    }
    var basis = basisOf(q);
    if (basis.length) {
      html += '<div class="exp-refs"><span class="exp-refs-k">근거</span>' + basis.map(function (b) {
        return '<span class="ref"><b class="ref-k">' + (b.kind === "case" ? "판례" : "법령") + "</b>" + esc(b.label) + "</span>";
      }).join("") + "</div>";
    }
    if (q.notes && q.notes.length) {
      var numbered = q.notes.length === q.choices.length;
      html += '<div class="exp-picks"><div class="exp-picks-t">' + (numbered ? "선지별 쟁점" : "구성 지문") + "</div><ul>" +
        q.notes.map(function (n, i) {
          var mark = numbered && answerSet(q).indexOf(i + 1) > -1 ? " class=\"ok\"" : "";
          return '<li' + mark + '><span class="nm">' + (numbered ? (i + 1) : "·") + "</span>" + esc(n) + "</li>";
        }).join("") + "</ul></div>";
    }
    if (q.explain) {
      html += '<details class="exp-more"><summary>해설 자세히 보기</summary><p>' + esc(q.explain) + "</p></details>";
    }
    return html;
  }

  /* ---------- storage ---------- */
  function read(key, fallback) {
    try { var v = localStorage.getItem(key); return v ? JSON.parse(v) : fallback; }
    catch (e) { return fallback; }
  }
  function write(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {}
  }
  var wrongMap = read(LS.wrong, {});        // qid -> {n:틀린횟수, t:마지막시각}
  var bookmarks = read(LS.bookmarks, []);   // [qid]
  var unitStats = read(LS.stats, {});       // "과목|단원" -> {c:맞은수, t:푼수}

  function qid(q) { return q.__examId + ":" + q.no; }
  function isBookmarked(q) { return bookmarks.indexOf(qid(q)) > -1; }
  function toggleBookmark(q) {
    var id = qid(q), i = bookmarks.indexOf(id);
    if (i > -1) bookmarks.splice(i, 1); else bookmarks.push(id);
    write(LS.bookmarks, bookmarks);
    toast(i > -1 ? "북마크를 해제했습니다" : "북마크에 저장했습니다");
  }

  /* ---------- theme ---------- */
  var savedTheme = read(LS.theme, null);
  var theme = savedTheme || (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  function applyTheme(t) {
    document.documentElement.setAttribute("data-theme", t);
    var b = document.getElementById("themeBtn");
    if (b) {
      b.innerHTML = t === "dark" ? icon("sun") : icon("moon");
      b.setAttribute("aria-label", t === "dark" ? "라이트 모드로 전환" : "다크 모드로 전환");
    }
  }
  function toggleTheme() {
    theme = theme === "dark" ? "light" : "dark";
    write(LS.theme, theme); applyTheme(theme);
  }
  applyTheme(theme);

  function icon(name) {
    var p = {
      moon: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>',
      sun: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
      flag: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 21V4h11l-1.5 4L15 12H4"/></svg>',
      star: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9L12 3Z"/></svg>',
      starFill: '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9L12 3Z"/></svg>'
    };
    return p[name] || "";
  }

  /* ---------- toast / modal ---------- */
  var toastTimer;
  function toast(msg) {
    var el = document.getElementById("toast");
    if (!el) return;
    el.textContent = msg; el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove("show"); }, 1900);
  }
  function confirmModal(title, body, okText, onOk) {
    var m = document.getElementById("modal");
    document.getElementById("modalTitle").textContent = title;
    document.getElementById("modalBody").textContent = body;
    var ok = document.getElementById("modalOk");
    ok.textContent = okText || "확인";
    m.classList.add("show");
    function close() { m.classList.remove("show"); ok.onclick = null; document.getElementById("modalCancel").onclick = null; }
    ok.onclick = function () { close(); onOk && onOk(); };
    document.getElementById("modalCancel").onclick = close;
    m.onclick = function (e) { if (e.target === m) close(); };
  }

  /* ---------- boot ---------- */
  var params = new URLSearchParams(location.search);
  var examId = params.get("exam") || (EXAMS[0] && EXAMS[0].id);
  var exam = EXAMS.filter(function (e) { return e.id === examId; })[0];
  if (!exam) { document.getElementById("questionArea").innerHTML = "<p>시험 데이터를 찾을 수 없습니다.</p>"; return; }

  var mode = params.get("mode") || "exam";              // exam | study | wrong | bookmarks
  var subjectParam = params.get("subject") || "all";
  var startNo = parseInt(params.get("q") || "1", 10);

  // build flat question list
  var questions = [];
  exam.subjects.forEach(function (s) {
    s.questions.forEach(function (q) {
      q.__examId = exam.id;
      q.__subjectId = s.id;
      q.__subjectName = s.name;
      questions.push(q);
    });
  });
  var scope = questions.slice();
  if (subjectParam !== "all") scope = scope.filter(function (q) { return q.__subjectId === subjectParam; });
  if (mode === "wrong") scope = scope.filter(function (q) { return !!wrongMap[qid(q)]; });
  if (mode === "bookmarks") scope = scope.filter(isBookmarked);
  /* 오답노트(/wrong/)에서 넘어온 문항 필터
     · nos=3,14,27  → 그 번호만 골라 보여 준다(오답 다시 풀기)
     · no=14        → 그 번호 문항에서 시작한다(해설 학습) */
  var nosParam = (params.get("nos") || "").split(",").map(function (x) { return parseInt(x, 10); })
    .filter(function (n) { return n > 0; });
  if (nosParam.length && mode !== "exam") {
    scope = scope.filter(function (q) { return nosParam.indexOf(q.no) > -1; });
  }
  var noParam = parseInt(params.get("no") || "0", 10);
  if (noParam && mode !== "exam") {
    for (var qi = 0; qi < scope.length; qi++) {
      if (scope[qi].no === noParam) { startNo = qi + 1; break; }
    }
  }
  var modeLabel = { exam: "시험 모드", study: "학습 모드", wrong: "오답노트", bookmarks: "북마크" }[mode] || "문제 풀이";
  if (!scope.length) {
    /* 보여 줄 문항이 없어도 고정 바의 모드 칠과 상단 요약은 현재 모드를 말해야 한다 */
    var dm0 = document.getElementById("dockMode");
    if (dm0) { dm0.textContent = modeLabel; dm0.style.display = (mode === "exam") ? "none" : ""; }
    var es0 = document.getElementById("examSub");
    if (es0) es0.textContent = "0문항";
    var dc0 = document.getElementById("dockCount");
    if (dc0) dc0.style.display = "none";
    document.getElementById("questionArea").innerHTML =
      '<div class="q-card"><h2 style="margin:0 0 8px">표시할 문제가 없습니다.</h2><p style="color:var(--sub);margin:0 0 18px">' +
      (mode === "wrong" ? "아직 오답노트에 저장된 문제가 없습니다. 문제를 풀고 틀리면 자동으로 쌓입니다." : "북마크한 문제가 없습니다.") +
      '</p><a class="btn btn-primary" href="./cbt.html?exam=' + exam.id + '">전체 문제 풀기</a></div>';
    return;
  }

  var state = {
    idx: Math.max(0, Math.min(scope.length - 1, startNo - 1)),
    answers: {},          // qid -> choice index (0-based)
    flagged: {},          // qid -> true
    graded: false,
    startedAt: Date.now(),
    endsAt: 0,
    timerId: null,
    recorded: {},
    reviewMode: mode === "wrong" || mode === "bookmarks"
  };
  var durationMin = (mode === "exam") ? (subjectParam === "all" ? exam.durationMin : Math.round(exam.durationMin / 2)) : 0;

  /* ---------- header ---------- */
  /* 상단은 두 줄: 회차·교시 선택기(닫힌 값이 시험 이름) + 문항 요약. 모드는 고정 바의 칠으로 표시한다. */
  var examSub = document.getElementById("examSub");
  if (examSub) {
    examSub.textContent =
      (subjectParam === "all" ? "전체 과목" : (scope[0].__subjectName)) + " · " + scope.length + "문항";
  }
  /* 고정 바(dock)는 모드 칩 · 남은 시간 · 현재 문항 · 진행률만 담는다 */
  var dockMode = document.getElementById("dockMode");
  if (dockMode) {
    dockMode.textContent = modeLabel;
    dockMode.style.display = (mode === "exam") ? "none" : "";
  }

  /* ---------- render ---------- */
  var area = document.getElementById("questionArea");

  function current() { return scope[state.idx]; }

  function render() {
    var q = current();
    var chosen = state.answers[qid(q)];
    var graded = state.graded || state.reviewMode;
    var html = '<div class="q-card">';
    html += '<div class="q-head">';
    html += '<div class="q-no">' + q.no + "</div>";
    html += '<span class="q-unit">' + esc(q.unit || q.__subjectName) + "</span>";
    html += '<div class="q-tools">';
    html += '<button class="icon-btn" id="bmBtn" title="북마크" aria-label="북마크">' + (isBookmarked(q) ? icon("starFill") : icon("star")) + "</button>";
    html += '<button class="icon-btn" id="flagBtn" title="나중에 보기" aria-label="나중에 보기" style="' + (state.flagged[qid(q)] ? "color:var(--flag);border-color:var(--flag)" : "") + '">' + icon("flag") + "</button>";
    html += "</div></div>";
    html += '<h2 class="q-stem">' + esc(q.stem) + "</h2>";
    if (q.material && q.material.length) {
      html += '<div class="material">' + q.material.map(function (m) { return "<div>" + esc(m) + "</div>"; }).join("") + "</div>";
    }
    html += '<div class="choices" role="group" aria-label="보기">';
    q.choices.forEach(function (c, i) {
      var cls = "choice";
      if (graded) {
        if (answerSet(q).indexOf(i + 1) > -1) cls += " correct";
        else if (chosen === i) cls += " wrong";
      } else if (chosen === i) cls += " sel";
      html += '<button class="' + cls + '" data-i="' + i + '" ' + (graded ? "disabled" : "") + '>' +
        '<span class="num">' + (i + 1) + "</span><span>" + esc(c) + "</span></button>";
    });
    html += "</div>";

    var showExp = state.reviewMode || (mode === "study" && chosen !== undefined);
    html += '<div class="explain' + (showExp ? " show" : "") + '" id="explain">';
    if (showExp) {
      var ok = isRight(q, chosen);
      html += '<div class="verdict ' + (ok ? "ok" : "no") + '">' + (ok ? "정답입니다" : "오답입니다") +
        " · 정답 " + answerText(q) + "</div>";
      html += explanationHTML(q);
    }
    html += "</div>";

    html += '<div class="q-foot">';
    html += '<button class="btn btn-ghost btn-sm" id="prevBtn">← 이전</button>';
    html += '<button class="btn btn-ghost btn-sm" id="nextBtn">다음 →</button>';
    html += '</div>';
    html += '</div>';  /* /q-card */
    area.innerHTML = html;

    area.querySelectorAll(".choice").forEach(function (b) {
      b.addEventListener("click", function () { choose(parseInt(b.dataset.i, 10)); });
    });
    document.getElementById("prevBtn").onclick = function () { go(state.idx - 1); };
    document.getElementById("nextBtn").onclick = function () { go(state.idx + 1); };
    document.getElementById("bmBtn").onclick = function () { toggleBookmark(q); render(); };
    document.getElementById("flagBtn").onclick = function () {
      var id = qid(q);
      if (state.flagged[id]) delete state.flagged[id]; else state.flagged[id] = true;
      render(); renderOmr();
    };
    renderOmr();
    updateProgress();
    updateDock();
  }

  function choose(i) {
    var q = current();
    if (state.graded || state.reviewMode) return;
    state.answers[qid(q)] = i;
    if (mode === "study") {
      // immediate grading (count each question once)
      render();
      if (!state.recorded[qid(q)]) {
        state.recorded[qid(q)] = true;
        recordAttempt(q, isRight(q, i));
      }
    } else {
      render();
    }
  }

  function go(i) {
    if (i < 0) return;
    if (i >= scope.length) {
      if (!state.graded && mode === "exam") { trySubmit(); }
      return;
    }
    state.idx = i;
    render();
    var top = area.getBoundingClientRect().top + window.scrollY - 48;
    window.scrollTo({ top: top, behavior: "smooth" });
  }

  function recordAttempt(q, ok) {
    var k = q.__subjectName + "|" + (q.unit || "기타");
    var s = unitStats[k] || { c: 0, t: 0 };
    s.t += 1; if (ok) s.c += 1;
    unitStats[k] = s;
    write(LS.stats, unitStats);
    var id = qid(q);
    if (!ok) {
      var w = wrongMap[id] || { n: 0, t: 0 };
      w.n += 1; w.t = Date.now();
      wrongMap[id] = w;
      write(LS.wrong, wrongMap);
    }
  }

  function renderOmr() {
    var grid = document.getElementById("omrGrid");
    if (!grid) return;
    var out = "";
    scope.forEach(function (q, i) {
      var id = qid(q), cls = "omr-btn";
      if (state.answers[id] !== undefined) cls += " answered";
      if (state.flagged[id]) cls += " flagged";
      if (i === state.idx) cls += " current";
      out += '<button class="' + cls + '" data-i="' + i + '" title="' + q.no + '번">' + q.no + "</button>";
    });
    grid.innerHTML = out;
    grid.querySelectorAll("button").forEach(function (b) {
      b.addEventListener("click", function () { go(parseInt(b.dataset.i, 10)); });
    });
    var answered = Object.keys(state.answers).length;
    var sub = document.getElementById("omrStats");
    if (sub) {
      sub.innerHTML = '<div class="line"><span>답한 문항</span><b>' + answered + " / " + scope.length + "</b></div>" +
        '<div class="line"><span>나중에 보기</span><b>' + Object.keys(state.flagged).length + "</b></div>";
    }
  }

  function updateProgress() {
    var bar = document.getElementById("progressBar");
    if (bar) bar.style.width = (Object.keys(state.answers).length / scope.length * 100) + "%";
  }

  /* ---------- dock · 광고 밴드 ---------- */
  function updateDock() {
    var c = document.getElementById("dockCount");
    if (c) {
      if (state.graded) c.innerHTML = "채점 완료";
      else if (current()) c.innerHTML = "<b>" + current().no + "</b> / " + scope.length;
    }
    // 문항 묶음 사이 비침해 광고 — 5문항마다 한 번, 문제 카드 아래에서만 보인다.
    var band = document.getElementById("qAdBand");
    if (band) {
      var show = !state.graded && scope.length > 4 && (state.idx + 1) % 5 === 0;
      var wasHidden = band.hidden;
      band.hidden = !show;
      band.classList.toggle("is-on", show);
      if (show && wasHidden && window.CBT_ADS_REFRESH) window.CBT_ADS_REFRESH();
    }
    var res = document.getElementById("resultAd");
    if (res) {
      var resHidden = res.hidden;
      res.hidden = !state.graded;
      if (state.graded && resHidden && window.CBT_ADS_REFRESH) window.CBT_ADS_REFRESH();
    }
  }

  /* ---------- timer ---------- */
  function startTimer() {
    if (mode !== "exam" || !durationMin) return;
    state.endsAt = Date.now() + durationMin * 60000;
    var el = document.getElementById("timer");
    el.style.display = "flex";
    function tick() {
      var left = Math.max(0, state.endsAt - Date.now());
      var m = Math.floor(left / 60000), s = Math.floor(left % 60000 / 1000);
      el.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2M9 2h6"/></svg>' +
        (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s;
      el.classList.toggle("warn", left < 5 * 60000);
      if (left <= 0) { clearInterval(state.timerId); autoSubmit(); }
    }
    tick();
    state.timerId = setInterval(tick, 1000);
  }
  function autoSubmit() {
    toast("시험 시간이 종료되어 자동 제출했습니다");
    doSubmit();
  }

  /* ---------- grading ---------- */
  function trySubmit() {
    var unanswered = scope.length - Object.keys(state.answers).length;
    confirmModal("답안을 제출할까요?",
      unanswered > 0 ? "아직 " + unanswered + "문항의 답을 고르지 않았습니다. 제출하면 바로 채점됩니다." : "모든 문항에 답했습니다. 제출하면 바로 채점됩니다.",
      "제출하고 채점", doSubmit);
  }

  function doSubmit() {
    if (state.graded) return;
    if (state.timerId) clearInterval(state.timerId);
    state.graded = true;
    scope.forEach(function (q) {
      var chosen = state.answers[qid(q)];
      if (state.recorded[qid(q)]) return;
      state.recorded[qid(q)] = true;
      recordAttempt(q, isRight(q, chosen));
    });
    showResult();
  }

  function showResult() {
    state.reviewMode = true;
    var sb = document.getElementById("submitBtn");
    if (sb) sb.style.display = "none";
    var msb = document.getElementById("mobileSubmit");
    if (msb) msb.style.display = "none";
    var total = scope.length, correct = 0;
    var bySubject = {};
    scope.forEach(function (q) {
      var chosen = state.answers[qid(q)];
      var ok = isRight(q, chosen);
      if (ok) correct++;
      var s = bySubject[q.__subjectId] || (bySubject[q.__subjectId] = { name: q.__subjectName, t: 0, c: 0 });
      s.t++; if (ok) s.c++;
    });
    var pct = total ? Math.round(correct / total * 1000) / 10 : 0;
    var rows = Object.keys(bySubject).map(function (k) {
      var s = bySubject[k];
      var p = Math.round(s.c / s.t * 1000) / 10;
      return { name: s.name, t: s.t, c: s.c, p: p, fail: p < 40 };
    });
    var avg = rows.length ? Math.round(rows.reduce(function (a, r) { return a + r.p; }, 0) / rows.length * 10) / 10 : 0;
    var pass = rows.every(function (r) { return !r.fail; }) && avg >= 60;

    /* 결과 한 줄 복사 — [기출이음 · 2024년 제35회 공인중개사 1차 1교시] 72.5점 · 자격 페이지 주소
       (공유·기록용 한 줄. 클립보드가 막히면 예전 방식으로 한 번 더 시도한다.) */
    function shareLine() {
      var certId = exam.cert || "broker";
      var cert = (window.CBT_CERTS || []).filter(function (c) { return c.id === certId; })[0];
      var slug = cert ? cert.slug : certId;
      var base = location.origin + location.pathname.replace(/[^/]*$/, "");
      return "[기출이음 · " + (exam.title || exam.label) + "] " + pct + "점 · " + base + slug + "/";
    }
    function copyShare() {
      var text = shareLine();
      var btn = document.getElementById("shareBtn");
      function done(ok) {
        toast(ok ? "결과 한 줄을 복사했습니다" : "복사하지 못했습니다. 길게 눌러 복사해 주세요");
        if (btn && ok) {
          var old = btn.textContent;
          btn.textContent = "복사됨 ✓";
          btn.disabled = true;
          setTimeout(function () { btn.textContent = old; btn.disabled = false; }, 1600);
        }
      }
      function fallback() {
        try {
          var ta = document.createElement("textarea");
          ta.value = text;
          ta.setAttribute("readonly", "");
          ta.style.position = "fixed";
          ta.style.top = "-1000px";
          ta.style.opacity = "0";
          document.body.appendChild(ta);
          ta.select();
          var ok = document.execCommand("copy");
          document.body.removeChild(ta);
          done(ok);
        } catch (e) { done(false); }
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { done(true); }, fallback);
      } else {
        fallback();
      }
    }

    var html = '<div class="result-hero">';
    html += '<div class="score-ring" style="--p:' + pct + '"><div><b>' + pct + "</b><span>점 (100점 환산)</span></div></div>";
    html += '<div class="badge-pass ' + (pass ? "ok" : "no") + '">' + (pass ? "합격권" : "불합격권") + "</div>";
    html += '<h2 style="margin:14px 0 4px;font-size:22px;letter-spacing:-.03em">' + correct + " / " + total + "문항 정답</h2>";
    html += '<p style="margin:0;color:var(--sub);font-size:14px">과목 평균 ' + avg + "점 · 공인중개사 시험 기준(과목별 40점 이상, 평균 60점 이상)으로 계산했습니다.</p>";

    html += '<div class="subject-stats">';
    rows.forEach(function (r) {
      html += '<div class="stat ' + (r.fail ? "fail" : "") + '"><h4>' + esc(r.name) + "</h4>" +
        '<div class="big">' + r.p + "점</div>" +
        '<div style="font-size:12.5px;color:var(--sub)">' + r.c + " / " + r.t + "문항" + (r.fail ? " · 과락" : "") + "</div>" +
        '<div class="bar"><i style="width:' + r.p + '%"></i></div></div>';
    });
    html += "</div>";

    // unit weaknesses (from this run)
    var units = {};
    scope.forEach(function (q) {
      var k = (q.unit || "기타");
      var u = units[k] || (units[k] = { t: 0, c: 0 });
      u.t++; if (isRight(q, state.answers[qid(q)])) u.c++;
    });
    var weak = Object.keys(units).map(function (k) { return { k: k, p: Math.round(units[k].c / units[k].t * 100) }; })
      .sort(function (a, b) { return a.p - b.p; }).slice(0, 5);
    html += '<div class="unit-list" style="text-align:left">' + weak.map(function (w) {
      return '<div class="unit-row"><span>' + esc(w.k) + '</span><div class="bar"><i style="width:' + w.p + '%"></i></div><span>' + w.p + "%</span></div>";
    }).join("") + "</div>";

    html += '<div class="result-actions">';
    html += '<button class="btn btn-primary" id="reviewBtn">해설 보며 복습</button>';
    html += '<button class="btn btn-ghost" id="wrongOnlyBtn">틀린 문제만 다시 풀기</button>';
    html += '<button class="btn btn-ghost" id="retryBtn">처음부터 다시</button>';
    html += '<button class="btn btn-ghost" id="shareBtn" title="시험 이름·점수·자격 페이지 주소를 한 줄로 복사">결과 한 줄 복사</button>';
    html += "</div></div>";

    // wrong list
    var wrongs = scope.filter(function (q) { return !isRight(q, state.answers[qid(q)]); });
    if (wrongs.length) {
      html += '<div class="q-card" style="margin-top:18px"><h3 style="margin:0 0 10px;font-size:16px">틀린 문항 ' + wrongs.length + "개</h3>";
      html += '<div style="display:flex;flex-wrap:wrap;gap:6px">' + wrongs.map(function (q) {
        return '<button class="chip" data-jump="' + scope.indexOf(q) + '">' + q.no + "번</button>";
      }).join("") + "</div></div>";
    }

    area.innerHTML = html;
    document.getElementById("omr").style.display = "none";
    document.getElementById("progressBar").style.width = "100%";
    var qb = document.getElementById("qAdBand");
    if (qb) { qb.hidden = true; qb.classList.remove("is-on"); }
    var mbar = document.querySelector(".mobile-bar");
    if (mbar) mbar.style.display = "none";
    updateDock();

    // 채점 결과 아래에 '머리 식히기' 카드 (cbt.html의 template 을 복제)
    mountRestCard(area);

    document.getElementById("reviewBtn").onclick = function () {
      state.idx = 0; state.reviewMode = true;
      document.getElementById("omr").style.display = "";
      render();
    };
    document.getElementById("wrongOnlyBtn").onclick = function () {
      scope = scope.filter(function (q) { return !isRight(q, state.answers[qid(q)]); });
      state.idx = 0; state.graded = false; state.answers = {}; state.flagged = {}; state.recorded = {};
      document.getElementById("omr").style.display = "";
      render();
    };
    document.getElementById("retryBtn").onclick = function () { location.reload(); };
    var shareBtn = document.getElementById("shareBtn");
    if (shareBtn) shareBtn.onclick = copyShare;
    area.querySelectorAll("[data-jump]").forEach(function (b) {
      b.onclick = function () {
        state.idx = parseInt(b.dataset.jump, 10);
        state.reviewMode = true;
        document.getElementById("omr").style.display = "";
        render();
      };
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  /* 결과 화면의 휴식 선택지 — 기출이음 CBT에서 하루이음으로 잠깐 넘어가는 링크.
     링크에는 ?from=cbt 를 달아, 하루이음에서 복귀 배너를 띄울 수 있게 한다. */
  function mountRestCard(area) {
    var tpl = document.getElementById("restCardTpl");
    if (!tpl || !tpl.content || !tpl.content.cloneNode) return;
    var card = tpl.content.cloneNode(true);
    var hero = area.querySelector(".result-hero");
    if (hero && hero.parentNode) hero.parentNode.insertBefore(card, hero.nextSibling);
    else area.appendChild(card);

    var stay = document.getElementById("restStayBtn");
    if (stay) {
      stay.onclick = function () {
        var acts = area.querySelector(".result-actions");
        if (acts && acts.scrollIntoView) acts.scrollIntoView({ behavior: "smooth", block: "center" });
        toast("해설 보며 복습하거나 틀린 문제만 다시 풀 수 있습니다");
      };
    }
  }

  /* ---------- keyboard ---------- */
  document.addEventListener("keydown", function (e) {
    if (e.target && /input|textarea|select/i.test(e.target.tagName)) return;
    if (state.graded) return;
    if (e.key >= "1" && e.key <= "5") {
      var i = parseInt(e.key, 10) - 1;
      if (i < current().choices.length) { choose(i); }
    } else if (e.key === "ArrowRight") { go(state.idx + 1); }
    else if (e.key === "ArrowLeft") { go(state.idx - 1); }
    else if (e.key.toLowerCase() === "f") {
      var id = qid(current());
      if (state.flagged[id]) delete state.flagged[id]; else state.flagged[id] = true;
      render();
    } else if (e.key === "Enter" && mode === "exam") { trySubmit(); }
  });

  /* ---------- init ---------- */
  var submitBtn = document.getElementById("submitBtn");
  if (mode === "exam") {
    submitBtn.style.display = "";
    submitBtn.onclick = trySubmit;
    // 좁은 화면에서는 44px 바에 맞춰 라벨을 줄인다
    if (window.innerWidth <= 720) submitBtn.textContent = "제출";
    startTimer();
  } else {
    submitBtn.style.display = "none";
  }
  var ms = document.getElementById("mobileSubmit");
  if (ms) {
    if (mode === "exam") { ms.style.display = ""; ms.onclick = trySubmit; }
    else ms.style.display = "none";
  }
  var mprev = document.getElementById("mobilePrev"), mnext = document.getElementById("mobileNext");
  if (mprev) mprev.onclick = function () { go(state.idx - 1); };
  if (mnext) mnext.onclick = function () { go(state.idx + 1); };
  var sel = document.getElementById("examSelect");
  if (sel) {
    sel.value = exam.id;
    sel.onchange = function () {
      var p = new URLSearchParams(location.search);
      p.set("exam", sel.value);
      p.delete("q");
      location.search = p.toString();
    };
  }

  /* 과목 선택 칩 — 전체 / 과목별로 그 교시 문항을 좁혀 풀 수 있다 */
  var chips = document.getElementById("subjectChips");
  if (chips) {
    var items = [{ id: "all", name: "전체 문항", n: questions.length }];
    exam.subjects.forEach(function (s) { items.push({ id: s.id, name: s.name, n: s.questions.length }); });
    chips.innerHTML = items.map(function (it) {
      var on = (subjectParam === it.id) ? " on" : "";
      return '<a class="subj-chip' + on + '" href="?exam=' + exam.id + '&mode=' + mode +
        (it.id === "all" ? "" : "&subject=" + it.id) + '">' + esc(it.name) +
        '<span>' + it.n + '</span></a>';
    }).join("");
  }
  var tb = document.getElementById("themeBtn");
  if (tb) tb.onclick = toggleTheme;

  render();

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
})();
