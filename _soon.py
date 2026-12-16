def soon_cert_page(exams, cert):
    """수록 전 자격의 전용 페이지 — 자격 개요 · 기출 자료 현황 · 연도/회차 선택 영역.

    2026-12-16 (3차): Q-Net 국가전문자격 24종과 국가공인자격 6종을 더하면서, 문항을 아직 넣지 않은
    자격도 페이지가 비어 보이지 않도록 **자료실에서 확인한 기출 공개 현황**(최근 회차 문제지·최종정답
    게시글과 이용조건 문구)을 표로 보여 준다. 확인하지 않은 시험 구성(과목·문항·시간)은 지어내지 않고,
    확인된 값이 있는 자격만 구성표를 낸다.
    """
    slug = cert["slug"]
    stages = cert.get("stages", [])
    total_q = sum(s.get("count") or 0 for s in stages)
    kind = cert["kind"]
    src = src_of(cert) or {}
    gid = cert.get("gid")
    rows = src_rounds(cert, 5)
    latest = rows[0] if rows else None
    license_line = (src.get("license_q") or src.get("license_a") or "").strip()
    same_group = [c for c in CERTS if c["group"] == cert["group"] and c["id"] != cert["id"]]
    group_links = "".join(
        f'<a class="chip-stage" href="../{c["slug"]}/index.html">{esc(c["name"])}</a>' for c in same_group[:8])
    if len(same_group) > 8:
        group_links += f'<a class="chip-stage" href="../index.html#certs">외 {len(same_group) - 8}종 전체 보기</a>'
    group_nav = "".join(
        f'<a class="chip-stage" href="../index.html#certs">{esc(GROUP_LABEL[g])} '
        f'{sum(1 for c in CERTS if c["group"] == g)}종</a>' for g in GROUP_ORDER)
    cautions = "".join(f"<p>{esc(x)}</p>" for x in cert.get("cautions", []))
    pass_line = f"<p>{esc(cert['pass'])}</p>" if cert.get("pass") else ""

    # 수록하지 않는 사유(공인자격 등) — 페이지 위쪽에 분명히 적는다.
    block_html = ""
    if cert.get("block"):
        block_html = (f'<div class="cert-block"><h3>이 자격을 아직 수록하지 않는 이유</h3>'
                      f'<p>{esc(cert["block"])}</p></div>')

    # 기출 자료 현황 — Q-Net 자료실에서 직접 확인한 게시글
    src_html = ""
    if rows and gid:
        body_rows = ""
        for r in rows:
            a_title = esc(r["a"]["title"]) if r.get("a") else "—"
            body_rows += (f'<tr><td><b>{r["year"]}년 제{r["round"]}회</b></td>'
                          f'<td>{esc(r["q"]["title"])}</td><td>{a_title}</td></tr>')
        src_html = f"""<section id="sources"><div class="wrap">
  <h2 class="sec-title">기출 자료 현황</h2>
  <p class="sec-sub">Q-Net 「기출문제 내려받기」·「최종정답」 자료실에서 직접 확인한 최근 회차입니다. 문제지와 최종정답이 모두 공개되어 있습니다.</p>
  <div class="prose" style="max-width:none">
    <table class="stage-table">
      <thead><tr><th>회차</th><th>시험문제지 게시글</th><th>최종정답 게시글</th></tr></thead>
      <tbody>{body_rows}</tbody>
    </table>
    <p style="color:var(--sub)">자료실: <a href="https://www.q-net.or.kr/cst003.do?id=cst00309&amp;gSite=L&amp;gId={gid}" target="_blank" rel="noopener">기출문제 내려받기</a> ·
      <a href="https://www.q-net.or.kr/cst003.do?id=cst00310&amp;gSite=L&amp;gId={gid}" target="_blank" rel="noopener">최종정답</a>
      (한국산업인력공단 Q-Net)</p>
  </div>
</div></section>"""

    license_html = ""
    if license_line:
        license_html = (f'<div class="license-box"><h3>이용 조건 확인</h3>'
                        f'<p class="lic-q">“{esc(license_line)}”</p>'
                        f'<p>Q-Net 게시글 본문에서 위 문구를 확인했습니다. 공공누리 제1유형(출처표시)은 '
                        f'<b>상업적 이용과 변경이 모두 허용</b>되는 유형이라, 광고가 붙는 이 사이트에 문제·정답을 '
                        f'수록하고 해설을 새로 붙일 수 있습니다. 출처는 모든 기출 페이지에 표시합니다.</p></div>')

    # 시험 구성 — 확인된 값이 있는 자격만 표로 낸다.
    if stages:
        exam_body = stage_table(cert)
    else:
        tracks = "·".join(src_stage_note(cert)) or "1차"
        exam_body = (f'<p>{esc(cert["name"])}은(는) {esc(tracks)} 시험으로 시행됩니다. 교시별 과목·문항 수·'
                     f'시험 시간은 시행기관 시행계획 공고로 확인해 이 자리에 표로 채운 뒤, 문제지 전사와 함께 '
                     f'공개합니다. 확인하지 않은 값을 먼저 적지 않습니다.</p>')

    if latest:
        stats = (f'<div><b>{latest["year"]}</b><span>최근 공개 회차</span></div>'
                 f'<div><b>{len(rows)}</b><span>확인한 회차</span></div>'
                 f'<div><b>제1유형</b><span>이용 조건</span></div>'
                 f'<div><b>0원</b><span>이용료</span></div>')
        hero_note = f'{latest["year"]}년 제{latest["round"]}회까지 문제지·최종정답 공개 확인'
    else:
        stats = (f'<div><b>{len(stages)}</b><span>교시·구분</span></div>'
                 f'<div><b>{total_q}</b><span>문항 합계</span></div>'
                 f'<div><b>준비 중</b><span>기출 수록</span></div>'
                 f'<div><b>0원</b><span>이용료</span></div>')
        hero_note = cert.get("note", "기출 수록 준비 중")

    title = brand_title(f"{cert['name']} 기출문제 — 기출 공개 현황·이용 조건 안내")
    desc = (f"{SITE} {cert['name']}({kind}) 기출문제 안내 페이지입니다. {esc(cert.get('lead', ''))} "
            f"시행기관: {cert['host']}.")
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": title,
            "url": f"{BASE_URL}/{slug}/",
            "inLanguage": "ko",
            "description": desc,
            "isPartOf": {"@type": "WebSite", "name": SITE, "url": BASE_URL + "/"},
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "자격증", "item": BASE_URL + "/"},
                {"@type": "ListItem", "position": 2, "name": cert["name"], "item": f"{BASE_URL}/{slug}/"},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": f"{cert['name']} 기출문제는 공개되어 있나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": (
                     f"{cert['host']} 자료실에 최근 회차 시험문제지와 최종정답이 공개되어 있고, 이용 조건은 공공누리 제1유형(출처표시)입니다."
                     if license_line else cert.get("block", "기출 공개·이용 조건을 확인 중입니다."))}},
                {"@type": "Question", "name": f"{cert['name']} 기출문제는 언제 풀 수 있나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "문제지 전사와 최종정답 대조를 마친 회차부터 이 화면에서 연도·차수를 골라 바로 풉니다."}},
            ],
        },
    ]
    body = f"""<main id="main">
<section class="hero"><div class="wrap hero-grid">
  <div>
    <span class="chip brand">{esc(cert['name'])} · {esc(kind)}</span>
    {hero_headline(cert)}
    <p class="lead">{esc(cert.get('lead', ''))}</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="#sources">기출 자료 보기</a>
      <a class="btn btn-ghost" href="#exam">시험 구성 보기</a>
    </div>
    <div class="stats">{stats}</div>
  </div>
  <div class="hero-card">
    <div class="row"><span class="chip brand">{esc(kind)}</span><span class="chip">{esc(cert.get('note', '기출 수록 준비 중'))}</span></div>
    <h3>{esc(cert['host'])}</h3>
    <p>{esc(hero_note)}. 수록이 끝나면 이 화면에서 연도와 차수를 골라 실제 시험 시간에 맞춰 풀 수 있습니다.</p>
  </div>
</div></section>

{block_html}

{src_html}

<section id="exam"><div class="wrap">
  <h2 class="sec-title">시험 구성</h2>
  <p class="sec-sub">교시·구분마다 과목과 문항 수, 시험 시간이 다릅니다. 시행기관 공고로 확인한 값만 적습니다.</p>
  <div class="prose" style="max-width:none">
    {exam_body}
    {pass_line}
    {cautions}
    <p style="color:var(--sub)">출처: {esc(cert['host'])}. 시험 일정과 출제범위는 회차마다 공고로 달라지므로 원서접수 전에 시행기관 공고를 확인하세요.</p>
  </div>
</div></section>

<section id="rounds" aria-label="기출문제 선택"><div class="wrap">
  {license_html}
  {soon_flow(cert, rel="../")}
  <div class="ad-slot" data-ad="home-mid"><div class="ad-inner">광고 영역</div></div>
</div></section>

<section><div class="wrap prose">
  <h2>{esc(cert['name'])} 기출문제, 무엇부터 볼까</h2>
  <p>수록이 끝난 교시부터 이 화면에서 바로 풀 수 있습니다. 그 전에는 위의 기출 자료 현황으로 어떤 회차가 공개되어 있는지 확인하고, 문제지와 최종정답을 직접 받아 먼저 풀어 보는 것도 좋습니다.</p>
  <h2>같은 분류의 다른 자격</h2>
  <div class="stage-siblings" style="margin-top:8px"><span>{esc(kind)}</span>{group_links}</div>
  <div class="stage-siblings" style="margin-top:6px"><span>분류별 전체 보기</span>{group_nav}</div>
  <p style="margin-top:12px"><a href="../index.html">자격증 전체 보기</a></p>
</div></section>
</main>"""
    write(f"{slug}/index.html",
          page(title, desc, body, rel="../", active="past", jsonld=jsonld,
               canonical=f"{slug}/", exams=exams, cert=cert["id"]))


def wrong_page(exams):
