#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
기출이음 — 공인중개사 CBT 정적 사이트 빌더 (제35·36·37회)
- data/*.json  ->  assets/js/data.js, index.html, cbt.html, past/<id>/*.html, sitemap.xml, robots.txt
사용법:  python3 build.py [--base https://도메인/경로]
BASE_URL 은 배포 도메인이 정해지면 --base 로 넘기거나 아래 기본값을 바꾼다.
"""
import json, os, sys, html, datetime, re
from urllib.parse import quote

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE_URL = "https://eum-studio.github.io/Prize"
DATA_DIR = os.path.join(ROOT, "data")
CIRC = ["①", "②", "③", "④", "⑤"]
SITE = "기출이음"
BLOG_URL = "https://eum-studio.github.io/Blog/"
BLOG_NAME = "기준이음"


def blog_post_url(slug):
    """기준이음 글 URL — 한글 슬러그를 퍼센트 인코딩해 날리고 표기를 통일한다."""
    return f"{BLOG_URL}posts/{quote(slug + '.html', safe='')}"


# 자격증 허브 하단 '시험 준비' 블록 — 수록 중인 자격에만 기준이음 글로 잇는다(2026-12-23).
CERT_PREP_BLOCKS = {
    "housing": (f"{BLOG_URL}category/realestate.html",
                "주택·전세·청약 기초 정보(기준이음)",
                "주택관리사 시험과 함께 알아 두면 좋은 주택·전세·청약 제도는 기준이음의 {link}에서 정리합니다."),
    "appraiser": (blog_post_url("망각곡선-복습-간격-공부법"),
                  "시험 직전 복습 간격 설계",
                  "시험 직전에는 복습 간격을 정리해 두면 좋습니다. 기준이음의 {link}를 참고하세요."),
}
YOUTUBE_URL = "https://www.youtube.com/channel/UCwHVXyWldxmwQq6mH-HA8TQ"
YOUTUBE_NAME = "피치"
# 검색엔진·포털에서 함께 잡히도록 하는 보조 명칭
SITE_ALT = ["기출이음 CBT", "중개사 기출이음", "자격증 기출이음"]

# ── 자격증 레지스트리 ────────────────────────────────────────────────
# 상위 허브(/Prize/)가 자격증을 먼저 고르고, 자격증 페이지가 회차·교시를 고른다.
# 새 자격증을 실제로 수록할 때는 exams 에 data/*.json 을 넣고 status 를 "open" 으로 바꾼다.
#
# 2026-12-16 개편 — 상단 메뉴를 '전문자격 · 기술자격(하위 메뉴) · 오답노트 · 소개'로 바꾸고
# 자격증마다 짧은 슬러그 디렉터리(/{slug}/)에 전용 페이지를 둔다.
# 시험 구성(과목·문항·시간)은 시행기관 공고와 Q-Net 자격정보로 확인한 값만 적는다.
CERTS = [
    {
        "id": "broker",
        "slug": "broker",
        "name": "공인중개사",
        "gid": "08",
        "status": "open",
        "kind": "국가전문자격",
        "group": "national",
        "host": "한국산업인력공단 Q-Net",
        "headline": ["부동산 중개업을 위한", "공인중개사 기출"],
        "lead": "연도 → 차수를 고르면 그 차수의 과목이 1교시부터 차례로 열립니다. 교시마다 실제 시험 시간에 맞춰 풀고, 정답은 공단 최종정답과 전수 대조했습니다.",
        "desc": "부동산 중개업을 위한 자격 — 공인중개사 기출문제를 CBT로 풉니다.",
        "stages": [
            {"key": "1-1", "label": "1차 1교시", "subjects": "부동산학개론 40 · 민법 및 민사특별법 40", "names": "부동산학개론 · 민법 및 민사특별법", "count": 80, "minutes": 100},
            {"key": "2-1", "label": "2차 1교시", "subjects": "공인중개사법령 및 중개실무 40 · 부동산공법 40", "names": "공인중개사법령 및 중개실무 · 부동산공법", "count": 80, "minutes": 100},
            {"key": "2-2", "label": "2차 2교시", "subjects": "부동산공시에 관한 법령 및 부동산 관련 세법 40", "names": "부동산공시에 관한 법령 및 부동산 관련 세법", "count": 40, "minutes": 50},
        ],
    },
    {
        "id": "appraiser",
        "slug": "appraiser",
        "name": "감정평가사",
        "gid": "60",
        "status": "open",
        "kind": "국가전문자격",
        "group": "national",
        "host": "한국산업인력공단 Q-Net",
        "headline": ["부동산 가치평가를 위한", "감정평가사 기출"],
        "lead": "1차는 교시별 객관식 5과목, 2차는 논술 3교시로 나뉩니다. 연도를 고르면 그 해 1차·2차 교시 선택지가 열리고, 수록이 끝난 교시부터 바로 풀 수 있습니다.",
        "desc": "부동산 가치평가를 위한 자격 — 감정평가사 기출문제를 CBT로 풉니다.",
        "note": "2026년 제37회 1차 1·2교시 200문항 수록", 
        "stages": [
            {"key": "1-1", "label": "1차 1교시", "subjects": "민법(총칙·물권) 40 · 경제학원론 40 · 부동산학원론 40", "count": 120, "minutes": 120},
            {"key": "1-2", "label": "1차 2교시", "subjects": "감정평가관계법규 40 · 회계학 40", "count": 80, "minutes": 80},
            {"key": "2-1", "label": "2차 1교시", "subjects": "감정평가실무 4문항(논술)", "count": 4, "minutes": 100},
            {"key": "2-2", "label": "2차 2교시", "subjects": "감정평가이론 4문항(논술)", "count": 4, "minutes": 100},
            {"key": "2-3", "label": "2차 3교시", "subjects": "감정평가 및 보상법규 4문항(논술)", "count": 4, "minutes": 100},
        ],
        "rounds": [
            {"stage": 1, "label": "1차", "sub": "1·2교시 5과목"},
            {"stage": 2, "label": "2차", "sub": "1·2·3교시 논술"},
        ],
        "pass": "1차는 영어를 제외한 과목에서 과목당 40점 이상·전 과목 평균 60점 이상, 2차는 과목당 40점 이상·평균 60점 이상입니다. 2차는 최소합격인원(2026년 180명) 제도가 있습니다.",
        "study_points": [
            {"stage": "1차 1교시", "title": "민법 · 경제학원론 · 부동산학원론",
             "body": "1차 1교시는 민법(총칙·물권) 40문항, 경제학원론 40문항, 부동산학원론 40문항으로 120문항 120분입니다. 세 과목 모두 계산과 개념을 함께 묻기 때문에, 문제지 전사와 최종정답 대조를 마친 회차부터 차례로 엽니다."},
            {"stage": "1차 2교시", "title": "감정평가관계법규 · 회계학",
             "body": "감정평가관계법규는 국토계획법(공간재구조화계획·입체복합구역·개발밀도관리구역·기반시설부담구역), 부동산 가격공시법, 감정평가법, 국유재산법, 건축법, 공간정보법, 부동산등기법, 도시정비법, 동산·채권담보법에서 법령상 숫자·기한·주체를 묻습니다. 회계학은 재무회계(재고자산·유형자산·사채·주당이익·종업원급여·리스·사업결합)와 원가관리회계(CVP·표준원가·종합원가계산)로 나뉘며, 단위와 기간을 통일해 계산 과정을 적는 습관이 점수를 가릅니다."},
            {"stage": "2차", "title": "감정평가실무 · 감정평가이론 · 감정평가 및 보상법규",
             "body": "2차는 교시마다 논술 4문항씩 3교시로 치릅니다. 1차 2교시 내용이 2차 이론·실무·보상법규의 바탕이 되므로, 1차 기출로 법령과 회계 기준을 먼저 다져 두는 편이 좋습니다."},
        ],
        "faq": [
            {"q": "감정평가사 1차는 교시가 어떻게 나뉘나요?",
             "a": "1차 1교시는 민법(총칙·물권) 40문항, 경제학원론 40문항, 부동산학원론 40문항으로 120문항 120분이고, 1차 2교시는 감정평가관계법규 40문항과 회계학 40문항으로 80문항 80분입니다."},
            {"q": "지금 풀 수 있는 회차는 어디까지인가요?",
             "a": "2026년 제37회 1차 1교시(민법·경제학원론·부동산학원론 120문항)와 1차 2교시(감정평가관계법규·회계학 80문항)를 수록했습니다. 2차 논술은 문제지 전사와 최종정답 대조를 마친 회차부터 차례로 엽니다."},
            {"q": "해설에는 무엇이 들어 있나요?",
             "a": "문항마다 정답인 이유를 한두 줄로 요약하고, 근거 법령·회계기준과 틀린 선지의 핵심 쟁점을 함께 붙였습니다."},
        ],
    },
    {
        "id": "housing",
        "slug": "housing",
        "name": "주택관리사",
        "gid": "59",
        "status": "open",
        "kind": "국가전문자격",
        "group": "national",
        "host": "한국산업인력공단 Q-Net",
        "headline": ["공동주택 관리를 위한", "주택관리사 기출"],
        "lead": "1차는 회계원리·공동주택시설개론·민법 3과목, 2차는 주택관리 관계법규·공동주택관리실무 2과목입니다. 교시별 문항 수와 시간이 달라 교시 단위로 담습니다.",
        "desc": "공동주택 관리를 위한 자격 — 주택관리사 기출문제를 CBT로 풉니다.",
        "note": "2022년 제25회~2026년 제29회 1차 1교시 400문항, 제26~29회 1차 2교시 160문항 수록",
        "stages": [
            {"key": "1-1", "label": "1차 1교시", "subjects": "회계원리 40 · 공동주택시설개론 40", "count": 80, "minutes": 100},
            {"key": "1-2", "label": "1차 2교시", "subjects": "민법(총칙·물권·채권 일부) 40", "count": 40, "minutes": 50},
            {"key": "2-1", "label": "2차 1교시", "subjects": "주택관리 관계법규 40 · 공동주택관리실무 40 (객관식 24·주관식 16씩)", "count": 80, "minutes": 100},
        ],
        "rounds": [
            {"stage": 1, "label": "1차", "sub": "1·2교시 3과목"},
            {"stage": 2, "label": "2차", "sub": "1교시 2과목"},
        ],
        "pass": "1차는 과목당 40점 이상·평균 60점 이상, 2차는 같은 기준을 넘은 사람 가운데 선발예정인원 안에서 총득점 고득점 순으로 결정합니다.",
        "study_points": [
            {"stage": "1차 1교시", "title": "회계원리 · 공동주택시설개론",
             "body": "회계원리는 재무회계(재고자산·유형자산·금융자산·충당부채·자본)와 원가관리회계(종합원가·표준원가·CVP·결합원가·예산)로 나뉩니다. 계산 문항은 ‘무엇을 묻는지’를 먼저 표시하고 단위와 기간을 통일하면 실수가 줄어듭니다. 공동주택시설개론은 구조·재료·시공 기준과 설비(급수·급탕·배수·난방·소방·전기·승강기)의 숫자 기준이 반복되므로, 기준값을 표로 묶어 두고 반복 확인하는 편이 빠릅니다."},
            {"stage": "1차 2교시", "title": "민법(총칙·물권·채권)",
             "body": "민법은 판례 지문이 결론을 흔들도록 서술되는 경우가 많습니다. 지문을 읽을 때 ‘어떤 요건이 문제되었는지’를 먼저 표시하고, 총칙(의사표시·대리·조건·시효) → 물권(점유·소유권·전세권·저당권) → 채권(변제·해제·부당이득·불법행위) 순으로 틀린 지문을 모아 두면 반복 출제 지점이 보입니다."},
            {"stage": "2차", "title": "주택관리 관계법규 · 공동주택관리실무",
             "body": "2차 1교시는 관계법규와 관리실무를 함께 봅니다. 공동주택관리법령의 주체·기한·절차와 관리실무의 회계·시설·안전 기준을 사안별로 연결해 두면 객관식과 주관식을 함께 대비할 수 있습니다."},
        ],
        "faq": [
            {"q": "주택관리사 1차는 교시가 어떻게 나뉘나요?",
             "a": "1차 1교시는 회계원리 40문항과 공동주택시설개론 40문항으로 80문항 100분이고, 1차 2교시는 민법 40문항으로 50분입니다."},
            {"q": "교시를 따로 풀 수 있나요?",
             "a": "네. 연도를 고르면 차수 선택지가 열리고, 차수까지 고르면 그 차수의 교시가 1교시부터 차례로 나오며 교시마다 ‘시작하기’ 버튼이 붙습니다. 시작하기는 실전 모의고사, 교시 안의 과목을 누르면 그 과목만 학습 모드로 풉니다."},
            {"q": "해설에는 무엇이 들어 있나요?",
             "a": "문항마다 정답인 이유를 한두 줄로 요약하고, 근거 법령·회계기준·판례 요지와 틀린 선지의 핵심 쟁점을 함께 붙였습니다."},
        ],
    },
    {
        "id": "taxacct",
        "slug": "taxacct",
        "name": "세무사",
        "gid": "22",
        "status": "open",
        "kind": "국가전문자격",
        "group": "national",
        "host": "한국산업인력공단 Q-Net",
        "headline": ["세무 대리·조세 자문,", "세무사 기출"],
        "lead": "1차는 1교시(재정학·세법학개론)와 2교시(회계학개론·법 선택과목)로 나뉘고, 2차는 세법학·회계학 논술 4교시입니다. 수록이 끝난 교시부터 실제 시험 시간에 맞춰 풉니다.",
        "desc": "세무 신고와 조세 자문·대리를 맡는 자격 — 세무사 기출문제를 CBT로 풉니다.",
        "note": "2026년 제63회 1차 1교시 80문항 수록",
        "stages": [
            {"key": "1-1", "label": "1차 1교시", "subjects": "재정학 40 · 세법학개론 40", "names": "재정학 · 세법학개론", "count": 80, "minutes": 80},
            {"key": "1-2", "label": "1차 2교시", "subjects": "회계학개론 40 · 상법·민법·행정소송법 중 택1 40", "names": "회계학개론 · 법 선택과목", "count": 80, "minutes": 80},
        ],
        "rounds": [
            {"stage": 1, "label": "1차", "sub": "1·2교시 4과목(법 선택)"},
            {"stage": 2, "label": "2차", "sub": "세법학·회계학 논술"},
        ],
        "pass": "1차는 영어를 제외한 과목에서 과목당 40점 이상·전 과목 평균 60점 이상이면 합격합니다. 2차는 과목당 40점 이상·평균 60점 이상을 갖춘 사람 가운데 최소합격인원(2026년 700명) 안에서 고득점 순으로 결정합니다.",
        "study_points": [
            {"stage": "1차 1교시", "title": "재정학 · 세법학개론",
             "body": "재정학은 조세의 전가·귀착·초과부담과 조세가 노동·저축·투자에 미치는 영향, 공공재·외부성·공공선택, 소득분배와 예산제도를 계산과 개념으로 묻습니다. 세법학개론은 국세기본법·국세징수법·조세범처벌법의 숫자와 절차, 소득세·법인세·부가가치세의 계산 구조, 국제조세조정에 관한 법률을 40문항으로 냅니다."},
            {"stage": "1차 2교시", "title": "회계학개론 · 법 선택과목(상법·민법·행정소송법)",
             "body": "2교시는 회계학개론 40문항과 상법(회사편)·민법(총칙)·행정소송법 중 선택 1과목 40문항으로 80분입니다. 재무회계·원가관리회계의 계산과 선택과목의 조문·판례 지문을 함께 정리해 두면 시간 배분이 쉬워집니다."},
            {"stage": "2차", "title": "세법학 1·2부 · 회계학 1·2부",
             "body": "2차는 세법학 2교시와 회계학 2교시, 교시마다 논술 4문항으로 치릅니다. 1차의 세법·회계 기출로 기본 구조를 다진 뒤 논술 답안으로 넘어가는 순서가 효율적입니다."},
        ],
        "faq": [
            {"q": "세무사 1차는 교시가 어떻게 나뉘나요?",
             "a": "1차 1교시는 재정학 40문항과 세법학개론 40문항으로 80문항 80분이고, 1차 2교시는 회계학개론 40문항과 상법·민법·행정소송법 중 선택 1과목 40문항으로 80문항 80분입니다. 영어는 공인어학성적으로 대체합니다."},
            {"q": "지금 풀 수 있는 회차는 어디까지인가요?",
             "a": "2026년 제63회 1차 1교시(재정학·세법학개론 80문항)를 수록했습니다. 1차 2교시와 2차 논술은 문제지 전사와 최종정답 대조를 마친 교시부터 차례로 엽니다."},
            {"q": "해설에는 무엇이 들어 있나요?",
             "a": "문항마다 정답인 이유를 한두 줄로 요약하고, 근거 법령 조항과 틀린 선지의 핵심 쟁점을 함께 붙였습니다. 공단이 복수정답으로 인정한 문항도 그대로 반영합니다."},
        ],
    },
    {
        "id": "admin",
        "slug": "admin",
        "name": "행정사",
        "gid": "31",
        "status": "soon",
        "kind": "국가전문자격",
        "group": "national",
        "host": "한국산업인력공단 Q-Net",
        "headline": ["행정 업무 대리·민원,", "행정사 기출"],
        "lead": "1차는 민법(총칙)·행정법·행정학개론 3과목 75문항, 2차는 교시마다 논술 4문항씩 2교시입니다. 응시자격 제한이 없어 첫 국가전문자격으로 고르는 사람이 많습니다.",
        "desc": "행정기관 업무의 대리와 민원 서류 작성을 돕는 자격입니다.",
        "note": "기출 수록 준비 중",
        "stages": [
            {"key": "1-1", "label": "1차 1교시", "subjects": "민법(총칙) 25 · 행정법 25 · 행정학개론 25", "count": 75, "minutes": 75},
            {"key": "2-1", "label": "2차 1교시", "subjects": "민법(계약) 4 · 행정절차론 4 (논술 1·약술 3씩)", "count": 8, "minutes": 100},
            {"key": "2-2", "label": "2차 2교시", "subjects": "사무관리론 4 · 행정사실무법 4 (논술 1·약술 3씩)", "count": 8, "minutes": 100},
        ],
        "rounds": [
            {"stage": 1, "label": "1차", "sub": "1교시 3과목"},
            {"stage": 2, "label": "2차", "sub": "1·2교시 논술"},
        ],
        "pass": "1차와 2차 모두 과목당 40점 이상·전 과목 평균 60점 이상이면 합격입니다. 2차는 최소선발인원을 정한 경우 그 인원까지 고득점 순으로 추가 결정합니다.",
    },
    {
        "id": "arch",
        "slug": "arch",
        "name": "건축기사",
        "status": "soon",
        "kind": "국가기술자격",
        "group": "tech",
        "host": "한국산업인력공단 Q-Net",
        "headline": ["건축 설계·시공·감리,", "건축기사 기출"],
        "lead": "필기는 건축계획·건축시공·건축구조·건축설비·건축관계법규 5과목 100문항, 실기는 건축시공실무 필답형입니다. 연도를 고르면 필기·실기 선택지가 열립니다.",
        "desc": "건축물의 설계·시공·감리를 담당하는 기술자격입니다.",
        "note": "자체 문제 준비 중",
        "stages": [
            {"key": "w", "label": "필기", "subjects": "건축계획 20 · 건축시공 20 · 건축구조 20 · 건축설비 20 · 건축관계법규 20", "count": 100, "minutes": 150},
            {"key": "p", "label": "실기", "subjects": "건축시공실무 (필답형)", "count": 0, "minutes": 180},
        ],
        "rounds": [
            {"stage": 1, "label": "필기", "sub": "5과목 100문항"},
            {"stage": 2, "label": "실기", "sub": "건축시공실무"},
        ],
        "pass": "필기는 과목당 40점 이상·평균 60점 이상, 실기는 100점 만점에 60점 이상입니다.",
        "cautions": ["2027년 1월 1일부터 필기가 4과목·80문항·2시간으로 바뀌고 건축관계법규가 빠집니다(국가기술자격법 시행규칙 개정)."],
    },
    {
        "id": "elec",
        "slug": "elec",
        "name": "전기기사",
        "status": "soon",
        "kind": "국가기술자격",
        "group": "tech",
        "host": "한국산업인력공단 Q-Net",
        "headline": ["전기설비 설계·감리,", "전기기사 기출"],
        "lead": "필기는 전기자기학·전력공학·전기기기·회로이론 및 제어공학·전기설비기술기준 5과목 100문항, 실기는 전기설비설계 및 관리 필답형입니다.",
        "desc": "전기설비의 설계·시공·감리를 담당하는 기술자격입니다.",
        "note": "자체 문제 준비 중",
        "stages": [
            {"key": "w", "label": "필기", "subjects": "전기자기학 20 · 전력공학 20 · 전기기기 20 · 회로이론 및 제어공학 20 · 전기설비기술기준 20", "count": 100, "minutes": 150},
            {"key": "p", "label": "실기", "subjects": "전기설비설계 및 관리 (필답형)", "count": 0, "minutes": 150},
        ],
        "rounds": [
            {"stage": 1, "label": "필기", "sub": "5과목 100문항"},
            {"stage": 2, "label": "실기", "sub": "전기설비설계 및 관리"},
        ],
        "pass": "필기는 과목당 40점 이상·평균 60점 이상, 실기는 100점 만점에 60점 이상입니다.",
    },
    {
        "id": "eip",
        "slug": "eip",
        "name": "정보처리기사",
        "status": "soon",
        "kind": "국가기술자격",
        "group": "tech",
        "host": "한국산업인력공단 Q-Net",
        "headline": ["정보시스템 구축·운영,", "정보처리기사 기출"],
        "lead": "필기는 소프트웨어 설계·개발, 데이터베이스 구축, 프로그래밍 언어 활용, 정보시스템 구축관리 5과목 100문항, 실기는 정보처리 실무 필답형입니다.",
        "desc": "정보시스템의 구축과 운영을 담당하는 기술자격입니다.",
        "note": "자체 문제 준비 중",
        "stages": [
            {"key": "w", "label": "필기", "subjects": "소프트웨어 설계 20 · 소프트웨어 개발 20 · 데이터베이스 구축 20 · 프로그래밍 언어 활용 20 · 정보시스템 구축관리 20", "count": 100, "minutes": 150},
            {"key": "p", "label": "실기", "subjects": "정보처리 실무 (필답형)", "count": 0, "minutes": 150},
        ],
        "rounds": [
            {"stage": 1, "label": "필기", "sub": "5과목 100문항"},
            {"stage": 2, "label": "실기", "sub": "정보처리 실무"},
        ],
        "pass": "필기는 과목당 40점 이상·평균 60점 이상, 실기는 100점 만점에 60점 이상입니다.",
        "cautions": ["2027년 1월 1일부터 필기가 4과목·80문항·2시간으로 바뀝니다(소프트웨어 설계가 다른 과목에 흡수)."],
    },
    {
        "id": "com1",
        "slug": "com1",
        "name": "컴퓨터활용능력 1급",
        "status": "soon",
        "kind": "국가기술자격",
        "group": "tech",
        "host": "대한상공회의소 자격평가사업단",
        "headline": ["사무 활용 컴퓨터 능력,", "컴퓨터활용능력 1급 기출"],
        "lead": "필기는 컴퓨터 일반·스프레드시트 일반·데이터베이스 일반 3과목 60문항 60분, 실기는 스프레드시트 실무·데이터베이스 실무 작업형 90분입니다.",
        "desc": "스프레드시트·데이터베이스 실무 활용 능력을 검정하는 자격입니다.",
        "note": "자체 문제 준비 중",
        "stages": [
            {"key": "w", "label": "필기", "subjects": "컴퓨터 일반 20 · 스프레드시트 일반 20 · 데이터베이스 일반 20", "count": 60, "minutes": 60},
            {"key": "p", "label": "실기", "subjects": "스프레드시트 실무 · 데이터베이스 실무 (작업형 10문항 이내)", "count": 0, "minutes": 90},
        ],
        "rounds": [
            {"stage": 1, "label": "필기", "sub": "3과목 60문항"},
            {"stage": 2, "label": "실기", "sub": "작업형 2과목"},
        ],
        "pass": "필기는 과목당 40점 이상·평균 60점 이상, 실기는 두 과목 모두 70점 이상이어야 합니다.",
    },
]
QNET = "한국산업인력공단 Q-Net"

# ── 2026-12-16 (3차) — Q-Net 국가전문자격 24종 + 국가공인자격 4종 추가 ────────────
# 아래 종목은 Q-Net 「기출문제 내려받기」·「최종정답」 자료실에서 최근 회차 게시글을 직접 열어
#   ① 시험문제지와 최종정답을 둘 다 내려받을 수 있고
#   ② 두 게시글 본문에 「본 공공저작물은 공공누리 “출처표시” 조건에 따라 이용할 수 있습니다」
#      (공공누리 제1유형 — 상업적 이용·변경 허용) 문구가 있음을 확인한 종목이다.
# 게시글 번호·제목·이용조건 문구는 sources.json 에 그대로 보관한다(확인일 2026-12-16).
_NATIONAL_ADD = [
    # (Q-Net gId, 슬러그, 이름, 차수 목록)
    ("05", "labor", "공인노무사", ["1차", "2차"]),
    ("07", "franchise", "가맹거래사", ["1차", "2차"]),
    ("09", "security", "경비지도사", ["1차", "2차"]),
    ("24", "customs", "관세사", ["1차", "2차"]),
    ("34", "firedesign", "소방시설관리사", ["1차", "2차"]),
    ("35", "curator", "박물관 및 미술관 준학예사", ["1차", "2차"]),
    ("36", "koreanteach", "한국어교육능력검정", ["1차"]),
    ("37", "tourguide", "관광통역안내사", ["1차"]),
    ("42", "heritage", "국가유산수리기술자", ["1차", "2차"]),
    ("45", "agriqc", "농산물품질관리사", ["1차", "2차"]),
    ("46", "auction", "경매사", ["1차"]),
    ("49", "bizconsult", "경영지도사", ["1차", "2차"]),
    ("50", "techconsult", "기술지도사", ["1차", "2차"]),
    ("51", "patent", "변리사", ["1차", "2차"]),
    ("52", "socialwork", "사회복지사 1급", ["1차"]),
    ("54", "water", "정수시설운영관리사", ["1차", "2차"]),
    ("56", "safeadv", "산업안전지도사", ["1차", "2차"]),
    ("57", "healthadv", "산업보건지도사", ["1차", "2차"]),
    ("61", "logistics", "물류관리사", ["1차", "2차"]),
    ("66", "youthlead", "청소년지도사", ["1차", "2차"]),
    ("67", "youthcounsel", "청소년상담사", ["1차", "2차"]),
    ("72", "fishqc", "수산물품질관리사", ["1차", "2차"]),
    ("73", "lossadj", "손해평가사", ["1차", "2차"]),
]



# 자격증 공식 소개·시행 목적을 참고한 한 줄 소개(desc)와 상세페이지 소개 헤드라인(headline).
# 2026-12-22 사용자 지시: 메인 자격 목록 박스와 자격증별 상세페이지 상단 헤드라인을
# 해당 자격증의 공식 소개·시험 시행 목적에 맞게 짧고 분명하게 맞춘다.
_PURPOSE = {
    "labor": (["노동관계 법률 자문,", "공인노무사 기출"], "노동관계 법령과 인사·노무 업무를 자문·대리하는 자격입니다."),
    "franchise": (["가맹사업 거래 전문가,", "가맹거래사 기출"], "가맹사업(프랜차이즈) 계약과 분쟁 해결을 돕는 자격입니다."),
    "security": (["경비원 지도·감독,", "경비지도사 기출"], "경비원을 지도·감독하고 경비업무를 관리하는 자격입니다."),
    "taxacct": (["세무 대리·조세 자문,", "세무사 기출"], "세무 신고와 조세 자문·대리를 맡는 자격입니다."),
    "customs": (["통관·관세 전문가,", "관세사 기출"], "관세 통관과 무역 관련 세무를 대리·자문하는 자격입니다."),
    "firedesign": (["소방시설 점검·관리,", "소방시설관리사 기출"], "소방시설의 설계·점검·관리를 담당하는 자격입니다."),
    "curator": (["박물관 및 미술관 준학예사,", "학예 업무 기출"], "박물관·미술관의 학예 업무를 돕는 자격입니다."),
    "koreanteach": (["한국어 교원 양성,", "한국어교육능력검정 기출"], "외국어로서의 한국어를 가르치는 교원 자격입니다."),
    "tourguide": (["외국인 관광 통역 안내,", "관광통역안내사 기출"], "외국인 관광객에게 한국을 통역·안내하는 자격입니다."),
    "heritage": (["국가유산 보수·수리,", "국가유산수리기술자 기출"], "국가유산의 보수·수리 기술을 책임지는 자격입니다."),
    "agriqc": (["농산물 품질 평가·등급,", "농산물품질관리사 기출"], "농산물의 품질을 평가·등급화하는 자격입니다."),
    "auction": (["경매 물건 권리분석,", "경매사 기출"], "경매·공매 물건의 권리분석과 가치를 평가하는 자격입니다."),
    "bizconsult": (["중소기업 경영 자문,", "경영지도사 기출"], "중소기업의 경영 문제를 진단하고 자문하는 자격입니다."),
    "techconsult": (["중소기업 기술 지도,", "기술지도사 기출"], "중소기업의 기술 개발과 사업화를 지도하는 자격입니다."),
    "patent": (["지식재산권 대리,", "변리사 기출"], "특허·상표·디자인 등 지식재산권 업무를 대리하는 자격입니다."),
    "socialwork": (["사회복지 전문 인력,", "사회복지사 1급 기출"], "사회복지 현장의 전문 인력으로 활동하는 자격입니다."),
    "water": (["정수시설 운영·관리,", "정수시설운영관리사 기출"], "정수장 등 정수시설을 운영·관리하는 자격입니다."),
    "safeadv": (["산업재해 예방 지도,", "산업안전지도사 기출"], "사업장의 산업재해 예방을 지도·자문하는 자격입니다."),
    "healthadv": (["사업장 보건 지도,", "산업보건지도사 기출"], "사업장의 보건 문제를 진단하고 지도하는 자격입니다."),
    "logistics": (["물류 체계 기획·운영,", "물류관리사 기출"], "유통·물류 체계를 기획하고 운영하는 자격입니다."),
    "youthlead": (["청소년 활동·지도,", "청소년지도사 기출"], "청소년의 활동과 지도를 전문으로 하는 자격입니다."),
    "youthcounsel": (["청소년 상담·위기 지원,", "청소년상담사 기출"], "청소년의 상담과 위기 지원을 맡는 자격입니다."),
    "fishqc": (["수산물 품질 평가·등급,", "수산물품질관리사 기출"], "수산물의 품질을 평가·등급화하는 자격입니다."),
    "lossadj": (["농업 재해 손해평가,", "손해평가사 기출"], "농작물과 농업시설의 재해 손해를 평가하는 자격입니다."),
    "admin": (["행정 업무 대리·민원,", "행정사 기출"], "행정기관 업무의 대리와 민원 서류 작성을 돕는 자격입니다."),
}


def _new_national(gid, slug, name, tracks):
    tlabel = "·".join(tracks)
    hl, purpose = _PURPOSE.get(slug, ([f"{name} 기출,", "문제지·최종정답 대조로"], f"{tlabel} 기출문제를 CBT 화면으로 순차 제공합니다."))
    return {
        "id": slug, "slug": slug, "name": name, "status": "soon",
        "kind": "국가전문자격", "group": "national", "host": QNET, "gid": gid,
        "headline": hl,
        "lead": (f"{QNET}가 시행하는 국가전문자격입니다. {tlabel} 시험으로 나뉘고, Q-Net 기출문제 "
                 "내려받기 자료실에 최근 회차 시험문제지와 최종정답이 공공누리 제1유형(출처표시)으로 "
                 "공개되어 있습니다. 문제지를 전사하고 공단 최종정답과 문항별로 대조한 회차부터 차례로 엽니다."),
        "desc": purpose,
        "note": "기출 공개 확인 · 전사 대기",
        "rounds": [{"stage": i + 1, "label": t, "sub": f"{t}시험 기출"} for i, t in enumerate(tracks)],
    }


for _gid, _slug, _name, _tracks in _NATIONAL_ADD:
    CERTS.append(_new_national(_gid, _slug, _name, _tracks))

GROUP_LABEL = {"national": "전문자격", "tech": "기술자격"}
GROUP_ORDER = ["national", "tech"]
GROUP_DESC = {
    "national": "국가전문자격 기출 CBT",
    "tech": "국가기술자격 기출 CBT",
}

# 가나다 오름차순 — 상단 하위 메뉴와 허브 타일의 순서를 데이터에서 바로 만든다.
_certs_by_group = {g: sorted([c for c in CERTS if c["group"] == g], key=lambda c: c["name"])
                   for g in GROUP_ORDER}
CERTS[:] = [c for g in GROUP_ORDER for c in _certs_by_group[g]]
CERT_BY_ID = {c["id"]: c for c in CERTS}
STAGE_LABEL = {"1-1": "1차 1교시", "1-2": "1차 2교시", "2-1": "2차 1교시", "2-2": "2차 2교시"}
STAGE_ORDER = ["1-1", "1-2", "2-1", "2-2", "2-3"]
# 차수(1차/2차) 안에서의 교시 번호 — 화면에는 이 번호가 오름차순으로 나온다.
STAGE_ROW = {"1-1": "1교시", "1-2": "2교시", "2-1": "1교시", "2-2": "2교시", "2-3": "3교시"}
STAGE_NUM = {"1-1": 1, "1-2": 1, "2-1": 2, "2-2": 2, "2-3": 2}

GAMES_URL = "https://eum-studio.github.io/Games/"
# 워드마크: '기출'은 본문 잉크색, '이음'은 포인트 컬러 + 얇은 밑줄 액센트(.wm-b)
WORDMARK = '<span class="wm-a">기출</span><span class="wm-b">이음</span>'


def brand_title(t):
    """브랜드 검색 노출을 위해 제목 맨 앞에 사이트 이름을 둔다."""
    return f"{SITE} | {t}"
# Google Analytics 4 — 계정 '이음' · 속성 '이음 통합 웹' · 웹 스트림 '이음 통합' (2026-12-14 개설)
# 방문 통계 전용 태그라 응시 화면(cbt.html)에도 넣는다(광고와 무관).
GA_MEASUREMENT_ID = "G-CE0N0MQ63E"
GTAG_HEAD = ("<!-- Google tag (gtag.js) -->\n"
             f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>\n'
             "<script>\n"
             "  window.dataLayer = window.dataLayer || [];\n"
             "  function gtag(){dataLayer.push(arguments);}\n"
             "  gtag('js', new Date());\n"
             f"  gtag('config', '{GA_MEASUREMENT_ID}');\n"
             "</script>\n")

# 검색엔진·포털 노출용 기본 키워드 (사이트 정체성 우선, 특정 자격증명은 뒤에 둔다)
KEYWORDS = "기출이음, 자격증 기출문제, 기출문제 CBT, 국가자격 기출, 민간자격 기출, 무료 모의고사, 공인중개사 기출"

# 검색엔진 소유확인 토큰 (발급 후 여기에 넣고 build.py 재실행)
ASSET_VER = "20261222a"
# OG 썸네일 버전 — 카카오톡·SNS 미리보기 캐시를 깨고 새 og.png 로 갱신되도록 og:image URL에 붙인다(2026-12-22).
OG_VER = "2"
VERIFY = {
    "google": "-vf8beqqq_z0qIx0wGO8GoXndQF-ZUNi3xJti7qgkY8",
    "naver": "cbdb818aa2982820022f46deac7fc4cd27b72416",
}

# Google AdSense 퍼블리셔 ID (2026-12-13 사이트 등록)
# 사이트 소유확인 메타와 AdSense 로더 스크립트를 모든 콘텐츠 페이지 <head>에 넣는다.
# 응시 화면(cbt.html)은 별도 함수가 HEAD_COMMON만으로 만들므로 이 스니펫이 들어가지 않는다(무광고 원칙).
ADSENSE_CLIENT = "ca-pub-4659740942773066"
ADSENSE_HEAD = (
    f'<meta name="google-adsense-account" content="{ADSENSE_CLIENT}">\n'
    f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>\n'
)


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def load_exams():
    exams = []
    for name in sorted(os.listdir(DATA_DIR)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(DATA_DIR, name), encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and d.get("id"):
            exams.append(d)
    exams.sort(key=lambda e: e.get("round", 0), reverse=True)
    return exams


SOURCES = {}


def load_sources():
    """sources.json — Q-Net 종목별 기출 자료실 게시글(문제지·최종정답)과 이용조건 문구."""
    global SOURCES
    p = os.path.join(ROOT, "sources.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            SOURCES = json.load(f)
    return SOURCES


def src_of(cert):
    gid = cert.get("gid")
    return SOURCES.get(str(gid)) if gid else None


def _round_key(title):
    y = re.search(r"(20\d{2})년", title)
    r = re.search(r"제\s*(\d+)\s*회", title)
    if not y:
        return None
    return (int(y.group(1)), int(r.group(1)) if r else 0)


def _track_of(title):
    """게시글 제목에서 차수(1차·2차)를 읽는다. 1차 문제지와 2차 정답을 섞지 않기 위한 구분자."""
    if re.search(r"1\s*[,·]\s*2차", title):
        return "1·2차"
    if re.search(r"3교시", title):
        return "2차"
    if re.search(r"2차|2교시", title):
        return "2차"
    if re.search(r"1차|1교시", title):
        return "1차"
    return ""


def src_rounds(cert, limit=5):
    """자료실 문제지 게시글을 연도·회차로 묶어 최신순으로 돌려준다(최종정답 짝 포함)."""
    s = src_of(cert) or {}
    q, a = s.get("q") or [], s.get("a") or []
    seen, order = {}, []
    for it in q:
        k = _round_key(it["title"])
        if not k:
            continue
        key = (k[0], k[1], _track_of(it["title"]))
        if key in seen:
            continue
        seen[key] = {"year": k[0], "round": k[1], "track": key[2], "q": it, "a": None}
        order.append(key)
    rows = [seen[k] for k in sorted(order, reverse=True)][:limit]
    for row in rows:
        for it in a:
            k = _round_key(it["title"])
            if not k or k[0] != row["year"]:
                continue
            if row["round"] and k[1] not in (0, row["round"]):
                continue
            t = _track_of(it["title"])
            if t and row["track"] and t != row["track"] and "·" not in t and "·" not in row["track"]:
                continue
            row["a"] = it
            break
    return rows


def src_latest(cert):
    rows = src_rounds(cert, 1)
    return rows[0] if rows else None


def src_stage_note(cert):
    """자료실 게시글 제목에서 읽은 차수 구분(1차·2차 중 무엇이 공개되어 있는지)."""
    s = src_of(cert) or {}
    titles = " ".join(i["title"] for i in (s.get("q") or [])[:12])
    out = []
    if re.search(r"1차|1교시", titles):
        out.append("1차")
    if re.search(r"2차|2교시|3교시", titles):
        out.append("2차")
    return out


def write(path, text):
    full = os.path.join(ROOT, path)
    d = os.path.dirname(full)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", path, len(text), "bytes")


def answer_label(q):
    if q.get("answers"):
        return " · ".join(CIRC[i - 1] for i in q["answers"])
    return CIRC[q["answer"] - 1]


def answer_text(q):
    ok = q.get("answers") or [q["answer"]]
    return " · ".join(CIRC[i - 1] for i in ok)


def core_of(q):
    """해설 첫머리의 핵심 이유 1~2줄. data에 core가 있으면 그것을 쓴다."""
    core = (q.get("core") or "").strip()
    if core:
        return core
    text = (q.get("explain") or "").strip()
    if not text:
        return ""
    # 첫 두 문장까지만 (너무 길면 한 문장에서 자른다)
    import re as _re
    parts = _re.split(r"(?<=[.?])\s+", text)
    out = parts[0]
    if len(parts) > 1 and len(out) < 60:
        out = out + " " + parts[1]
    if len(out) > 210:
        # 문장 경계에서 자른다(문장이 하나뿐이면 그대로 둔다)
        cut = out[:210]
        for mark in ("다. ", ". ", "? ", "! "):
            idx = cut.rfind(mark)
            if idx > 90:
                return cut[: idx + len(mark)].strip()
        out = cut[: cut.rfind(" ")].rstrip(".,") + "…" if " " in cut else cut
    return out


def basis_of(q):
    """근거 법조항·판례 목록. data의 basis가 없으면 refs를 그대로 노출한다."""
    basis = q.get("basis")
    if basis:
        out = []
        for b in basis:
            if isinstance(b, str):
                out.append({"kind": "law", "label": b, "text": ""})
            else:
                out.append({"kind": b.get("kind", "law"), "label": b.get("label", ""), "text": b.get("text", "")})
        return out
    return [{"kind": "law", "label": r, "text": ""} for r in (q.get("refs") or [])]


def explanation_html(q, *, heading=True):
    """해설 보기 — 핵심 한 줄 · 근거 조항/판례 · 오답 쟁점 · 자세히 보기(접힘)."""
    ok = set(q.get("answers") or [q["answer"]])
    parts = ['<div class="exp">']
    core = core_of(q)
    if heading:
        parts.append(f'<div class="exp-core"><span class="ans-tag">정답 {answer_text(q)}</span>'
                     f'<p>{esc(core)}</p></div>')
    elif core:
        parts.append(f'<div class="exp-core"><p>{esc(core)}</p></div>')
    basis = basis_of(q)
    if basis:
        chips = "".join(
            f'<span class="ref"><b class="ref-k">{"판례" if b["kind"] == "case" else "법령"}</b>'
            f'{esc(b["label"])}</span>' for b in basis)
        parts.append(f'<div class="exp-refs"><span class="exp-refs-k">근거</span>{chips}</div>')
    notes = q.get("notes") or []
    if notes:
        numbered = len(notes) == len(q["choices"])
        rows = ""
        if numbered:
            for i, n in enumerate(notes):
                cls = "ok" if (i + 1) in ok else ""
                rows += f'<li class="{cls}"><span class="nm">{i + 1}</span>{esc(n)}</li>'
            title = "선지별 쟁점"
        else:
            for n in notes:
                rows += f'<li><span class="nm">·</span>{esc(n)}</li>'
            title = "구성 지문"
        parts.append(f'<div class="exp-picks"><div class="exp-picks-t">{title}</div><ul>{rows}</ul></div>')
    if q.get("explain"):
        parts.append(f'<details class="exp-more"><summary>해설 자세히 보기</summary>'
                     f'<p>{esc(q["explain"])}</p></details>')
    parts.append("</div>")
    return "".join(parts)


def units_of(subject):
    """과목의 출제 단원. data에 없으면 문항별 unit을 등장 순서대로 모아 만든다."""
    u = (subject.get("units") or "").strip()
    if u:
        return u
    seen = []
    for q in subject.get("questions", []):
        x = (q.get("unit") or "").strip()
        if x and x not in seen:
            seen.append(x)
    return " · ".join(seen)


def units_brief(units, keep=2):
    """카드용 축약 표기. 단원이 많으면 앞의 몇 개와 '외 N개'로 줄인다."""
    parts = [p.strip() for p in re.split(r"\s+·\s+", units or "") if p.strip()]
    if not parts:
        return ""
    if len(parts) <= 4:
        return " · ".join(parts)
    return " · ".join(parts[:keep]) + f" 외 {len(parts) - keep}개"


def subject_desc(subject):
    return (subject.get("desc") or "").strip() or (
        f"{subject['name']} {subject['count']}문항의 출제 범위를 단원별로 정리합니다.")


def exam_track(e):
    """1차/2차 구분. data에 없으면 1차로 본다."""
    return e.get("track") or "1차"


def stage_key(e):
    """‘1-1’·‘2-1’·‘2-2’ — 교시 단위 식별자."""
    k = e.get("stageKey")
    if k:
        return k
    return "2-1" if exam_track(e) == "2차" else "1-1"


def cert_id(e):
    return e.get("cert") or "broker"


def cert_of(e):
    cid = cert_id(e)
    for c in CERTS:
        if c["id"] == cid:
            return c
    return CERTS[0]


def cert_name(e):
    return cert_of(e).get("name", "공인중개사")


def cert_slug(e):
    return cert_of(e).get("slug", "broker")


def stage_label(e):
    return e.get("stage") or STAGE_LABEL.get(stage_key(e), "1교시")


def group_rounds(exams):
    """회차(round) → {교시 key: exam} 로 묶는다. 교시가 비어 있으면 None."""
    rounds = {}
    for e in exams:
        r = e.get("round")
        rounds.setdefault(r, {})[stage_key(e)] = e
    return dict(sorted(rounds.items(), reverse=True))


def cert_exams(exams, cid="broker"):
    return [e for e in exams if cert_id(e) == cid]


def exam_stage(e):
    """‘1차 1교시’처럼 표시할 회차 단위 이름."""
    return e.get("stage") or f"{exam_track(e)} 1교시"


def subject_line(e):
    return " · ".join(f"{s['name']} {s['count']}" for s in e["subjects"])


def rounds_label(exams):
    rounds = []
    for e in exams:
        r = e.get("round")
        if r is not None and r not in rounds:
            rounds.append(r)
    return "제" + "·".join(str(r) for r in sorted(rounds)) + "회" if rounds else ""


HEAD_COMMON_T = """<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="{rel}assets/css/site.css?v={ASSET_VER}">
<link rel="icon" type="image/svg+xml" href="{rel}assets/favicon.svg">
<link rel="apple-touch-icon" href="{rel}assets/img/apple-touch-icon.png">
{extra}"""
HEAD_COMMON = HEAD_COMMON_T.replace("{ASSET_VER}", ASSET_VER)


def head_common(rel="", extra=""):
    """공통 <head> 조각 — 소유확인·광고 메타(extra) 뒤에 GA4 gtag 를 붙인다."""
    return HEAD_COMMON.format(rel=rel, extra=extra) + GTAG_HEAD

# 브랜드 로고(인라인 SVG) — 지붕/아치 라인 + OMR 체크를 결합한 미니멀 심볼
# 아치 안쪽 체크는 마스크로 파내어 타일 그라데이션이 그대로 비치게 한다.
LOGO_MARK = """<svg class="lm" viewBox="0 0 32 32" width="30" height="30" aria-hidden="true" focusable="false"><defs><linearGradient id="lmGrad" x1="4" y1="2" x2="28" y2="30" gradientUnits="userSpaceOnUse"><stop offset="0" class="lm-s1"/><stop offset="1" class="lm-s2"/></linearGradient><mask id="lmMask" maskUnits="userSpaceOnUse" x="0" y="0" width="32" height="32"><rect width="32" height="32" fill="#000"/><path d="M8.6 23.4V15A7.4 7.4 0 0 1 23.4 15v8.4z" fill="#fff"/><path d="M12.4 18.2 15 20.7l4.8-4.9" fill="none" stroke="#000" stroke-width="2.45" stroke-linecap="round" stroke-linejoin="round"/></mask></defs><rect width="32" height="32" rx="9" fill="url(#lmGrad)"/><rect width="32" height="32" rx="9" fill="#fff" mask="url(#lmMask)"/></svg>"""

THEME_SCRIPT = """<script>
(function(){
  var key="cbt.theme.v1";
  var saved=null; try{saved=JSON.parse(localStorage.getItem(key));}catch(e){}
  var t=saved||(window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");
  document.documentElement.setAttribute("data-theme",t);
  var b=document.getElementById("themeBtn");
  function paint(){
    b.innerHTML = t==="dark"
      ? '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
      : '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>';
  }
  paint();
  b.addEventListener("click",function(){
    t = t==="dark"?"light":"dark";
    document.documentElement.setAttribute("data-theme",t);
    try{localStorage.setItem(key,JSON.stringify(t));}catch(e){}
    paint();
  });
})();
</script>"""


def nav_html(rel="", active="", cert=None):
    """상단 메뉴 — 전문자격 · 기술자격(하위 메뉴) · 오답노트 · 소개.

    2026-12-16 사용자 지시: 기존 `자격증`·`공인중개사`·`문제풀이`를 지우고 `전문자격`·`기술자격`
    두 메뉴를 신설한다. 누르면 아래로 하위 메뉴가 펼쳐지고, 하위 메뉴의 자격은 가나다
    오름차순으로 놓는다. 하위 메뉴의 자격을 누르면 그 자격의 전용 페이지로 바로 간다.
    """
    def group_drop(group, label, group_label):
        cs = [c for c in CERTS if c["group"] == group]
        on_group = bool(cert) and any(c["id"] == cert for c in cs)
        items = "".join(
            f'\n        <a class="nav-sub" href="{rel}{c["slug"]}/index.html" role="menuitem"'
            + (' aria-current="page"' if c["id"] == cert else "")
            + f'><span class="ns-nm">{esc(c["name"])}</span>'
            f'<span class="ns-tag{" is-open" if c["status"] == "open" else ""}">'
            f'{"수록 중" if c["status"] == "open" else "준비 중"}</span></a>'
            for c in cs)
        mid = {"national": "navMenuNational", "tech": "navMenuTech"}[group]
        return (f'\n    <div class="nav-drop" data-drop>'
                f'<button type="button" class="nav-drop-btn{" is-active" if on_group else ""}" data-drop-btn '
                f'aria-expanded="false" aria-haspopup="true" aria-controls="{mid}">{label}'
                f'<span class="nav-caret" aria-hidden="true"></span></button>'
                f'<div class="nav-menu" id="{mid}" aria-label="{label} 목록">'
                f'<span class="nav-menu-head">{group_label}</span>{items}</div></div>')
    wrong_cur = ' aria-current="page"' if active == "wrong" else ""
    about_cur = ' aria-current="page"' if active == "about" else ""
    return (f'<nav class="nav" id="siteNav" aria-label="주요 메뉴">'
            + group_drop("national", "전문자격", "국가전문자격")
            + group_drop("tech", "기술자격", "국가기술자격")
            + f'\n    <a class="nav-link" href="{rel}wrong/index.html"{wrong_cur}>오답노트</a>'
            + f'\n    <a class="nav-link" href="{rel}about.html"{about_cur}>소개</a>\n  </nav>')


def header(rel="", active="", exam=None, cert=None):
    return f"""<header class="site-header">
  <div class="wrap">
    <a class="logo" href="{rel}index.html" aria-label="{SITE} 자격증 기출 홈">{LOGO_MARK}<span class="logo-word">{WORDMARK}</span></a>
  {nav_html(rel, active, cert)}
    <div class="header-tools"><button class="icon-btn nav-toggle" id="navToggle" data-nav-toggle aria-expanded="false" aria-controls="siteNav" aria-label="메뉴 열기"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button><button class="icon-btn" id="themeBtn" aria-label="테마 전환"></button></div>
  </div>
</header>"""


def footer(rel="", exams=None):
    exams = exams or []
    open_certs = [c for c in CERTS if c["status"] == "open"]
    open_names = "·".join(c["name"] for c in open_certs)
    # 2026-12-22 사용자 지시 — 하단 푸터의 '기출·해설'은 연도·회차를 길게 나열하지 않고
    # 수록 중인 자격증별로 골라 들어가도록 한다(자격증 전용 페이지에서 연도·차수를 고른다).
    # '자격증' 열은 분류·전체 목록 안내만 두어 같은 자격증 링크가 겹치지 않게 한다.
    cert_links = "".join(
        f'      <a href="{rel}{c["slug"]}/index.html">{esc(c["name"])}</a>\n'
        for c in open_certs)
    latest = exams[0]["id"] if exams else "j37-1st"
    group_links_f = "".join(
        f'      <a href="{rel}index.html#certs">{esc(GROUP_LABEL[g])} {sum(1 for c in CERTS if c["group"] == g)}종</a>\n'
        for g in GROUP_ORDER)
    return f"""<footer class="site-footer">
  <div class="wrap footer-grid">
    <div><div class="brandline">{WORDMARK}</div>
      <small>{open_names} 기출문제를 실제 CBT 화면으로 풀고, 문항별 해설과 오답노트로 복습하는 학습 사이트입니다. 시험문제지와 정답은 한국산업인력공단 Q-Net의 공공누리 제1유형(출처표시) 자료를 이용했습니다.</small></div>
    <div><h4>자격증</h4>
      <a href="{rel}index.html">자격증 선택</a>
{group_links_f}    </div>
    <div><h4>문제 풀이</h4>
      <a href="{rel}cbt.html?exam={latest}&amp;mode=exam">실전 모의고사</a>
      <a href="{rel}cbt.html?exam={latest}&amp;mode=study">학습 모드</a>
      <a href="{rel}wrong/index.html">오답노트</a>
      <a href="{rel}cbt.html?exam={latest}&amp;mode=bookmarks">북마크</a></div>
    <div><h4>기출·해설</h4>
{cert_links}    </div>
    <div><h4>안내</h4>
      <a href="{rel}about.html">사이트 소개</a>
      <a href="{rel}privacy.html">개인정보처리방침</a>
      <a href="{rel}terms.html">이용약관</a>
      <a href="{rel}contact.html">문의</a>
      <a href="{BLOG_URL}" target="_blank" rel="noopener">{BLOG_NAME} 블로그</a>
      <a href="{YOUTUBE_URL}" target="_blank" rel="noopener">유튜브 ‘{YOUTUBE_NAME}’ 쇼츠</a></div>
  </div>
  <div class="wrap" style="margin-top:22px">
    <small>© 2026 {SITE}. 시험문제지·정답의 출처는 한국산업인력공단이며 공공누리 제1유형(출처표시) 조건에 따라 이용합니다. 해설은 이 사이트가 직접 작성했습니다.</small>
  </div>
</footer>
{THEME_SCRIPT}
<script src="{rel}assets/js/nav.js?v={ASSET_VER}" defer></script>
<script src="{rel}assets/js/flow.js?v={ASSET_VER}" defer></script>
<script src="{rel}assets/js/ads.js?v={ASSET_VER}" defer></script>"""


def page(title, desc, body, rel="", active="", jsonld=None, canonical="", exams=None, extra_head="", ogtype="article", cert=None, robots="index,follow"):
    can = f'<link rel="canonical" href="{BASE_URL}/{canonical}">\n' 
    ld = ""
    if jsonld:
        items = jsonld if isinstance(jsonld, list) else [jsonld]
        ld = "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False) + "</script>\n" for x in items)
    ogimg = f"{BASE_URL}/assets/img/og.png?v={OG_VER}"
    return f"""<!DOCTYPE html>
<html lang="ko" data-theme="light">
<head>
{head_common(rel, extra_head)}<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="keywords" content="{KEYWORDS}">
<meta name="robots" content="{robots}">
<meta property="og:type" content="{ogtype}">
<meta property="og:site_name" content="{SITE}">
<meta property="og:url" content="{BASE_URL}/{canonical}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{ogimg}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{ogimg}">
{ADSENSE_HEAD}{can}{ld}</head>
<body>
<a class="skip" href="#main">본문으로 바로 가기</a>
{header(rel, active, cert=cert)}
{body}
{footer(rel, exams)}
</body>
</html>
"""


def question_html(q):
    mat = ""
    if q.get("material"):
        mat = '<div class="material">' + "".join(f"<div>{esc(m)}</div>" for m in q["material"]) + "</div>"
    ok = set(q.get("answers") or [q["answer"]])
    ch = ""
    for i, c in enumerate(q["choices"]):
        cls = "choice correct" if (i + 1) in ok else "choice"
        ch += f'<button class="{cls}" type="button" disabled><span class="num">{i+1}</span><span>{esc(c)}</span></button>'
    return f"""<article class="qitem" id="q{q['no']}">
  <div class="top"><span class="n">{q['no']}번</span><span class="q-unit">{esc(q.get('unit',''))}</span></div>
  <p class="txt">{esc(q['stem'])}</p>
  {mat}
  <div class="choices" role="list">{ch}</div>
  {explanation_html(q)}
</article>"""


def subject_page(exam, subject, exams):
    qs = subject["questions"]
    toc = "".join(f'<a href="#q{q["no"]}">{q["no"]}</a>' for q in qs)
    items = "\n".join(question_html(q) for q in qs)
    round_no = exam["round"]
    has_review = any(q.get("notes") for q in qs)
    review_desc = "과 선지별 쟁점을" if has_review else "과 근거 법령을"
    review_hero = "선지별 쟁점을" if has_review else "근거 법령을"
    solution_phrase = "해설과 선지별 쟁점은" if has_review else "해설은"
    units = units_of(subject)
    cname = cert_name(exam)
    title = brand_title(f"{exam['label']} {cname} {stage_label(exam)} {subject['name']} 기출문제 정답·해설 ({len(qs)}문항)")
    desc = (f"{exam['label']} {cname} {stage_label(exam)} {subject['name']} {len(qs)}문항의 문제와 공단 최종정답, 문항별 해설{review_desc} 한 페이지에 정리했습니다. "
            f"출제 단원: {units_brief(units, 3) or subject['name']}. 출처: 한국산업인력공단 Q-Net(공공누리 제1유형), 정답은 최종정답 PDF와 대조.")
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "홈", "item": BASE_URL + "/"},
                {"@type": "ListItem", "position": 2, "name": exam["shortTitle"], "item": f"{BASE_URL}/past/{exam['id']}/"},
                {"@type": "ListItem", "position": 3, "name": subject["name"], "item": f"{BASE_URL}/past/{exam['id']}/{subject['id']}.html"},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "Quiz",
            "name": title,
            "about": {"@type": "Thing", "name": f"{cert_name(exam)} {exam_track(exam)} {subject['name']}"},
            "educationalLevel": "국가전문자격",
            "learningResourceType": "기출문제",
            "inLanguage": "ko",
            "isAccessibleForFree": True,
            "numberOfQuestions": len(qs),
            "url": f"{BASE_URL}/past/{exam['id']}/{subject['id']}.html",
            "isBasedOn": exam["source"].get("examListUrl") or exam["source"].get("examUrl"),
        },
    ]
    units_lead = (f"이 페이지의 {len(qs)}문항은 {esc(units)} 순서로 구성되어 있습니다. "
                  if units else f"이 페이지에는 {len(qs)}문항이 실려 있습니다. ")
    other = [e for e in exams if e["id"] != exam["id"] and cert_id(e) == cert_id(exam)
             and any(s2["id"] == subject["id"] for s2 in e["subjects"])]
    rel_links = "".join(
        f'<a class="btn btn-ghost btn-sm" href="../{e["id"]}/{subject["id"]}.html">{e["year"]}년 {esc(stage_label(e))}</a>'
        for e in other)
    sibs = [e for e in exams if e.get("round") == exam.get("round") and e["id"] != exam["id"]
            and cert_id(e) == cert_id(exam)]
    sib_links = "".join(
        f'<a class="chip-stage" href="../{e["id"]}/index.html">{esc(stage_label(e))}</a>' for e in sibs)
    body = f"""<main id="main">
<section class="past-hero"><div class="wrap">
  <div class="crumbs"><a href="../../index.html">자격증</a> › <a href="../../{cert_slug(exam)}/index.html">{cname}</a> › <a href="index.html">{esc(exam['label'])} {esc(stage_label(exam))}</a> › {esc(subject['name'])}</div>
  <h1>{esc(exam['label'])} {esc(stage_label(exam))} {esc(subject['name'])} 기출문제</h1>
  <p style="color:var(--sub);margin:0 0 16px">{exam['date']} 시행 · {len(qs)}문항 · 정답은 공단 최종정답 PDF와 1:1 대조했습니다. 문항마다 핵심 이유와 {review_hero} 함께 정리했습니다.</p>
  <div class="actions" style="display:flex;gap:8px;flex-wrap:wrap">
    <a class="btn btn-primary btn-sm" href="../../cbt.html?exam={exam['id']}&amp;subject={subject['id']}&amp;mode=study">이 과목 CBT로 풀기</a>
    <a class="btn btn-ghost btn-sm" href="index.html">회차 전체 보기</a>
    {rel_links}
  </div>
  {f'<div class="stage-siblings"><span>같은 회차 다른 교시</span>{sib_links}</div>' if sib_links else ''}
  <div class="toc" aria-label="문항 바로가기">{toc}</div>
</div></section>
<section style="padding-top:26px"><div class="wrap">
  <div class="ad-slot" data-ad="top"><div class="ad-inner">광고 영역</div></div>
  <div class="qlist">{items}</div>
  <div class="ad-slot" data-ad="bottom"><div class="ad-inner">광고 영역</div></div>
  <div class="notice" style="margin-top:18px"><div class="ic">ⓘ</div><div>
    <b>출처</b> — 시험문제지와 최종정답: 한국산업인력공단 Q-Net, 공공누리 제1유형(출처표시). {solution_phrase} 이 사이트가 직접 작성했습니다.
    공단의 공식 서비스가 아니며, 공단이 보증하지 않습니다.
  </div></div>
  <div class="prose"><h2>{esc(subject['name'])} 학습 포인트</h2>
    <p>{units_lead}{"정답만 확인하기보다 각 문항의 ‘선지별 쟁점’을 읽으며 왜 다른 선지가 틀렸는지 함께 익힐 수 있습니다." if has_review else "정답만 확인하기보다 문항마다 붙은 핵심 이유와 근거 법령을 함께 읽으면 판단 기준이 남습니다."}</p>
    <p>같은 단원의 다른 회차 문제를 이어서 풀면 출제 경향이 반복되는 지점을 확인할 수 있습니다.</p></div>
  <div class="partner-slot" data-partner="books" data-title="{esc(subject['name'])} 수험서·용품 추천"><div class="ad-inner">광고 영역</div></div>
  <div class="ad-slot" data-ad="foot"><div class="ad-inner">광고 영역</div></div>
</div></section>
</main>"""
    write(f"past/{exam['id']}/{subject['id']}.html",
          page(title, desc, body, rel="../../", active="past", jsonld=jsonld,
               canonical=f"past/{exam['id']}/{subject['id']}.html", exams=exams))


def round_page(exam, exams):
    cards = ""
    for s in exam["subjects"]:
        units = units_of(s)
        unit_chip = (f'<span class="chip" title="{esc(units)}">단원: {esc(units_brief(units))}</span>'
                     if units else '<span class="chip">단원: 회차 전체</span>')
        cards += f"""<article class="card">
  <div class="row"><span class="chip">과목</span><span class="chip">{s['count']}문항</span></div>
  <h3>{esc(s['name'])}</h3>
  <p>{esc(subject_desc(s))}</p>
  <div class="meta"><span class="chip brand">정답·해설</span>{unit_chip}</div>
  <div class="actions">
    <a class="btn btn-primary btn-sm" href="{s['id']}.html">해설 보기</a>
    <a class="btn btn-ghost btn-sm" href="../../cbt.html?exam={exam['id']}&amp;subject={s['id']}&amp;mode=study">CBT 풀기</a>
  </div></article>"""

    def ans_table(s):
        rows = ""
        for i in range(0, len(s["questions"]), 5):
            chunk = s["questions"][i:i + 5]
            cells = "".join(f'<td class="q">{q["no"]}</td><td class="a">{answer_label(q)}</td>' for q in chunk)
            rows += f"<tr>{cells}</tr>"
        return f"""<h3 style="margin-top:22px">{esc(s['name'])}</h3>
<table class="answer-table"><thead><tr><th>문항</th><th>정답</th><th>문항</th><th>정답</th><th>문항</th><th>정답</th><th>문항</th><th>정답</th><th>문항</th><th>정답</th></tr></thead><tbody>{rows}</tbody></table>"""

    ans = "".join(ans_table(s) for s in exam["subjects"])
    track, stage = exam_track(exam), exam_stage(exam)
    cname = cert_name(exam)
    title = brand_title(f"{exam['label']} {cname} {track} 기출문제·정답·해설 ({exam['questionCount']}문항)")
    desc = (f"{exam['label']} {cname} {stage} {exam['questionCount']}문항({subject_line(exam)})의 문제, 정답표, 문항별 해설과 CBT 풀이를 제공합니다. "
            f"공식 문제지·최종정답 대조, 공공누리 제1유형 출처표시. {SITE} 무료 기출문제.")
    faq_plain = [
        {"q": f"{exam['label']} {cname} {track} 합격 기준은?",
         "a": (cert_of(exam).get("pass") or "과목별 100점 만점으로 환산해 각 과목 40점 이상, 평균 60점 이상이면 합격입니다. 한 과목이라도 40점 미만이면 불합격입니다.")},
        {"q": f"{exam['label']} 기출문제와 정답의 출처는?",
         "a": "한국산업인력공단 Q-Net에 공개된 시험문제지와 최종정답이며, 공공누리 제1유형(출처표시) 조건으로 이용했습니다."},
        {"q": f"{exam['label']} {stage}는 몇 문항이고 시간은 얼마인가요?",
         "a": f"{subject_line(exam)}, 모두 {exam['questionCount']}문항이며 시험 시간은 {exam['durationMin']}분입니다."},
    ]
    faq_html = "<h2>자주 묻는 질문</h2>" + "".join(
        f'<p><b>{esc(x["q"])}</b> {esc(x["a"])}</p>' for x in faq_plain)
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": x["q"],
                 "acceptedAnswer": {"@type": "Answer", "text": x["a"]}} for x in faq_plain
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "홈", "item": BASE_URL + "/"},
                {"@type": "ListItem", "position": 2, "name": exam["shortTitle"], "item": f"{BASE_URL}/past/{exam['id']}/"},
            ],
        },
    ]
    other = [e for e in exams if e["id"] != exam["id"] and cert_id(e) == cert_id(exam)]
    rel_links = "".join(
        f'<a class="btn btn-ghost btn-sm" href="../{e["id"]}/index.html">{e["year"]}년 {esc(stage_label(e))}</a>' for e in other)
    sibs = [e for e in exams if e.get("round") == exam.get("round") and e["id"] != exam["id"]
            and cert_id(e) == cert_id(exam)]
    sib_links = "".join(
        f'<a class="chip-stage" href="../{e["id"]}/index.html">{esc(stage_label(e))}</a>' for e in sibs)
    body = f"""<main id="main">
<section class="past-hero"><div class="wrap">
  <div class="crumbs"><a href="../../index.html">자격증</a> › <a href="../../{cert_slug(exam)}/index.html">{cname}</a> › {esc(exam['label'])} {esc(stage)}</div>
  <h1>{esc(exam['label'])} {cname} {esc(stage)} 기출문제</h1>
  <p style="color:var(--sub);margin:0 0 6px">{exam['date']} 시행 · {exam['questionCount']}문항 · {exam['durationMin']}분 · {esc(subject_line(exam))}</p>
  <p style="color:var(--sub);margin:0 0 16px">정답은 공단 최종정답 PDF와 1:1 대조했고, 해설은 현행 법령·판례를 확인해 작성했습니다.</p>
  <div class="actions" style="display:flex;gap:8px;flex-wrap:wrap">
    <a class="btn btn-primary btn-sm" href="../../cbt.html?exam={exam['id']}&amp;mode=exam">실전 모의고사 ({exam['durationMin']}분)</a>
    <a class="btn btn-ghost btn-sm" href="../../cbt.html?exam={exam['id']}&amp;mode=study">학습 모드</a>
    {rel_links}
  </div>
  {f'<div class="stage-siblings"><span>같은 회차 다른 교시</span>{sib_links}</div>' if sib_links else ''}
</div></section>
<section style="padding-top:26px"><div class="wrap">
  <div class="cards">{cards}</div>
  <div class="ad-slot" data-ad="mid"><div class="ad-inner">광고 영역</div></div>
  <div class="prose" style="max-width:none">
    <h2>정답표</h2>
    <p>아래 정답은 한국산업인력공단이 공개한 최종정답입니다. 문항별 해설과 근거 조문은 과목 페이지에서 확인할 수 있습니다.</p>
    {ans}
    <h2>이 회차를 푸는 순서</h2>
    <ul>
      <li><b>실전 모의고사</b>: {exam['durationMin']}분 타이머를 켜고 OMR로 표시한 뒤 제출하면 과목별 점수와 과락 여부가 나옵니다.</li>
      <li><b>학습 모드</b>: 한 문항씩 답을 고를 때마다 정답과 해설이 바로 열립니다.</li>
      <li><b>오답노트</b>: 틀린 문항은 자동으로 저장되어 다음 복습 때 다시 풀 수 있습니다.</li>
    </ul>
    <h2>출제 경향과 학습 포인트</h2>
    <p>{exam['label']} {stage}는 {esc(subject_line(exam))}으로 구성됩니다. {exam.get('trend') or '최근 회차의 출제 경향과 반복되는 단원을 확인하며 학습하세요.'}</p>
    <h2>출처 및 이용 조건</h2>
    <p>시험문제지와 최종정답은 한국산업인력공단 Q-Net(공공누리 제1유형) 자료를 사용했습니다. 이 사이트는 공단의 공식 서비스가 아니며, 공단이 보증하거나 후원하지 않습니다.</p>
    {faq_html}
  </div>
  <div class="partner-slot" data-partner="books" data-title="{cname} 수험서·용품 추천"><div class="ad-inner">광고 영역</div></div>
  <div class="ad-slot" data-ad="bottom"><div class="ad-inner">광고 영역</div></div>
</div></section>
</main>"""
    write(f"past/{exam['id']}/index.html",
          page(title, desc, body, rel="../../", active="past", jsonld=jsonld,
               canonical=f"past/{exam['id']}/", exams=exams))


def stage_no(key):
    """교시 키('1-1'·'2-1'·'2-2') → 차수 번호(1·2)."""
    return STAGE_NUM.get(key, 1)


def flow_years(exams, cid="broker"):
    """연도별로 묶은 선택 목록 — 연도 내림차순, 각 연도의 교시는 1교시부터 오름차순."""
    years = {}
    for e in exams:
        if cert_id(e) != cid:
            continue
        years.setdefault(e.get("year"), {})[stage_key(e)] = e
    out = []
    for y in sorted(years, reverse=True):
        st = years[y]
        first = st[sorted(st, key=lambda k: STAGE_ORDER.index(k))[0]]
        out.append({
            "year": y,
            "stages": st,
            "round": first.get("round"),
            "has1": any(stage_no(k) == 1 for k in st),
            "has2": any(stage_no(k) == 2 for k in st),
        })
    return out


def stage_row(e, rel=""):
    """차수 안의 한 교시 — 과목을 교시·과목 번호 오름차순으로 놓는다."""
    key = stage_key(e)
    cards = ""
    for i, s in enumerate(e["subjects"], 1):
        cards += (f'<div class="subj-card">'
                  f'<a class="sc-main" href="{rel}cbt.html?exam={e["id"]}&amp;subject={s["id"]}&amp;mode=study">'
                  f'<span class="sc-no">{i}</span><b>{esc(s["name"])}</b>'
                  f'<span class="sc-meta">{s["count"]}문항 · {STAGE_ROW[key]} {i}과목</span></a>'
                  f'<a class="sc-side" href="{rel}past/{e["id"]}/{s["id"]}.html">해설</a></div>')
    return f"""<div class="stage-row" id="stage-{key}-{e['year']}" data-stage-key="{key}">
    <div class="sr-head"><span class="sr-k">{STAGE_ROW[key]}</span><h3>{esc(stage_label(e))}</h3><span class="sr-meta">{e['questionCount']}문항 · {e['durationMin']}분</span></div>
    <p class="sr-sub">{esc(subject_line(e))}</p>
    <div class="sr-subj">{cards}</div>
    <div class="sr-actions">
      <a class="btn btn-primary btn-sm" href="{rel}cbt.html?exam={e['id']}&amp;mode=exam" data-start="1">시작하기 · {e['durationMin']}분</a>
      <a class="btn btn-ghost btn-sm" href="{rel}past/{e['id']}/index.html">정답표·해설</a>
    </div>
  </div>"""


def select_flow(exams, cid="broker", rel="", include_cert=False, anchor="select",
                heading=None, lead=None):
    """순차 선택 — ① 자격증 → ② 연도 → ③ 차수 → (1교시부터 오름차순) 교시·과목 + 시작하기.

    단계별 노출(2026-12-16 사용자 지시): 처음에는 연도 선택지만 보이고, 연도를 고르면
    차수 선택지가, 차수까지 고르면 교시·과목과 ‘시작하기’ 버튼이 나타난다.
    노출 상태는 flow.js가 클래스(is-on)로 켜고 끈다. JS가 없으면 접힌 목록(allrounds)으로
    모든 회차에 닿는다.
    """
    ys = flow_years(exams, cid)
    if not ys:
        return ""

    # 1단계 — 자격증 (수록이 끝난 자격증만 활성)
    cert_chips = ""
    for c in CERTS:
        if c["status"] == "open":
            on = c["id"] == cid
            cls = "fchip is-on" if on else "fchip"
            pressed = "true" if on else "false"
            cert_chips += (f'<button type="button" class="{cls}" data-cert-chip data-cert="{c["id"]}" '
                           f'aria-pressed="{pressed}"><b>{esc(c["name"])}</b>'
                           f'<span class="fc-sub">{esc(c["kind"])}</span></button>')
        else:
            cert_chips += (f'<button type="button" class="fchip is-off" data-cert-chip data-cert="{c["id"]}" '
                           f'data-off="1" aria-disabled="true"><b>{esc(c["name"])}</b>'
                           f'<span class="fc-sub">준비 중</span></button>')

    # 2단계 — 연도 (처음에는 아무것도 고르지 않은 상태로 둔다 — 연도를 눌러야 차수가 열린다)
    year_chips = ""
    for wy in ys:
        year_chips += (f'<button type="button" class="fchip" data-year-chip data-year="{wy["year"]}" '
                       f'aria-pressed="false"><b>{wy["year"]}년</b>'
                       f'<span class="fc-sub">제{wy["round"]}회</span></button>')

    # 3단계 — 차수 (연도를 고른 뒤에 열린다. 수록 여부에 따른 ‘준비 중’ 표시는 flow.js가 채운다.)
    stage_chips = ""
    for s_no in (1, 2):
        sks = sorted([s["key"] for s in CERT_BY_ID[cid].get("stages", [])
                      if stage_no(s["key"]) == s_no and s["key"] in STAGE_ORDER])
        if sks:
            sub = STAGE_ROW[sks[0]][:-2] if len(sks) == 1 else (
                "·".join(STAGE_ROW[k][:-2] for k in sks) + "교시")
            if len(sks) == 1:
                sub = STAGE_ROW[sks[0]]
        else:
            sub = "1교시" if s_no == 1 else "1·2교시"
        label = "1차" if s_no == 1 else "2차"
        stage_chips += (f'<button type="button" class="fchip" data-stage-chip data-stage="{s_no}" '
                        f'data-sub="{sub}" aria-pressed="false"'
                        f'><b>{label}</b><span class="fc-sub">{sub}</span></button>')

    # 결과 — (연도 × 차수) 패널. 고른 차수의 교시를 1교시부터 차례로 담는다.
    panels = ""
    for wy in ys:
        y = wy["year"]
        for s_no in (1, 2):
            present = [wy["stages"][k] for k in STAGE_ORDER
                       if k in wy["stages"] and stage_no(k) == s_no]
            cls = "flow-panel"  # 노출은 flow.js가 차수 선택 뒤에 켠다
            if present:
                # 교시 순서(STAGE_ORDER)대로 수록된 교시는 카드로, 아직 없는 교시는 ‘준비 중’ 행으로 넣는다.
                cert_stage_keys = {s["key"] for s in CERT_BY_ID[cid].get("stages", []) if s["key"] in STAGE_ORDER}
                rows = ""
                for k in [x for x in STAGE_ORDER if stage_no(x) == s_no]:
                    if k in wy["stages"]:
                        rows += stage_row(wy["stages"][k], rel)
                    elif k in cert_stage_keys:
                        rows += (f'<div class="stage-row is-missing" id="stage-{k}-{y}" data-stage-key="{k}" data-missing="1">'
                                 f'<div class="flow-empty"><h3>{y}년 {s_no}차 {STAGE_ROW[k]}는 준비 중입니다</h3>'
                                 f'<p>시험문제지 전사와 공단 최종정답 대조를 마친 회차부터 차례로 엽니다.</p></div></div>')
                order = " · ".join(f'{STAGE_ROW[stage_key(e)]} {e["questionCount"]}문항' for e in present)
                total = sum(e["questionCount"] for e in present)
                tail = f" · 모두 {total}문항" if len(present) > 1 else ""
                head = (f'<p class="flow-sum">{y}년 제{wy["round"]}회 {s_no}차 · {order}{tail}</p>')
                panels += (f'<div class="{cls}" data-cert="{cid}" data-year="{y}" data-stage="{s_no}">'
                           f'{head}{rows}</div>')
            else:
                alt = next((w for w in ys if (w["has1"] if s_no == 1 else w["has2"])), None)
                more = ""
                if alt:
                    more = (f' 지금은 {alt["year"]}년 {s_no}차 기출을 볼 수 있습니다.</p>'
                            f'<div class="sr-actions"><button type="button" class="btn btn-ghost btn-sm" '
                            f'data-pick="{alt["year"]}-{s_no}">{alt["year"]}년 {s_no}차 보기</button></div>')
                else:
                    more = "</p>"
                panels += (f'<div class="{cls}" data-cert="{cid}" data-year="{y}" data-stage="{s_no}" data-missing="1">'
                           f'<div class="flow-empty"><h3>{y}년 {s_no}차는 준비 중입니다</h3>'
                           f'<p>시험문제지 전사와 공단 최종정답 대조를 마친 회차부터 차례로 열립니다.{more}'
                           f'</div></div>')

    # ① 자격증 — 자격증 전용 화면에서는 이미 정해져 있으므로, 누르면 허브의 자격증 선택으로 돌아간다.
    if include_cert:
        cert_val = f'<b class="fs-v" data-val="cert">{esc(CERT_BY_ID[cid]["name"])}</b>'
    else:
        cert_val = (f'<a class="fs-v fs-link" href="{rel}index.html#certs" data-val="cert">'
                    f'<span class="fs-nm">{esc(CERT_BY_ID[cid]["name"])}</span>'
                    f'<span class="fs-x">변경</span></a>')
    steps = (f'<li class="flow-step is-done"><span class="fs-n">1</span><span class="fs-t">'
             f'<span class="fs-l">자격증</span>{cert_val}</span></li>'
             f'<li class="flow-step"><span class="fs-n">2</span><span class="fs-t">'
             f'<span class="fs-l">연도</span><b class="fs-v" data-val="year">선택 전</b></span></li>'
             f'<li class="flow-step"><span class="fs-n">3</span><span class="fs-t">'
             f'<span class="fs-l">차수</span><b class="fs-v" data-val="stage">선택 전</b></span></li>')
    cert_row = ""
    if include_cert:
        cert_row = (f'<div class="flow-row" data-row="cert">'
                    f'<div class="flow-label"><span class="fl-n">1</span>자격증</div>'
                    f'<div class="flow-chips">{cert_chips}</div></div>')
    head = ""
    if heading:
        head = f'<h2 class="sec-title">{esc(heading)}</h2>'
    lede = f'<p class="sec-sub">{lead}</p>' if lead else ""
    return f"""<section class="flow" id="{anchor}" data-flow data-cert="{cid}" data-cert-name="{esc(CERT_BY_ID[cid]["name"])}">
  {head}{lede}
  <ol class="flow-steps">{steps}</ol>
  {cert_row}
  <div class="flow-row" data-row="year"><div class="flow-label"><span class="fl-n">2</span>연도</div>
    <div class="flow-chips">{year_chips}</div></div>
  <div class="flow-row" data-row="stage"><div class="flow-label"><span class="fl-n">3</span>차수</div>
    <div class="flow-chips" id="{anchor}-stage-chips">{stage_chips}</div>
    <p class="flow-hint" data-hint hidden></p></div>
  <p class="flow-live" data-live aria-live="polite"></p>
  <div class="flow-out">{panels}</div>
</section>"""


def all_rounds(exams, rel="", cid=None):
    """JS 없이도 모든 회차에 닿도록 두는 전체 목록(접힘). cid를 주면 그 자격증 회차만."""
    items = ""
    for e in ([x for x in exams if cert_id(x) == cid] if cid else exams):
        items += (f'<a class="ar-item" href="{rel}past/{e["id"]}/index.html">'
                  f'<b>{esc(e["label"])} {esc(stage_label(e))}</b>'
                  f'<span>{e["questionCount"]}문항 · {esc(subject_line(e))}</span></a>')
    return (f'<details class="allrounds"><summary>전체 회차·교시 목록 펼치기</summary>'
            f'<div class="ar-grid">{items}</div></details>')


def _cert_stats(exams, cid):
    xs = cert_exams(exams, cid)
    return {
        "q": sum(e["questionCount"] for e in xs),
        "rounds": len({e.get("round") for e in xs}),
        "stages": len({stage_key(e) for e in xs}),
        "latest": xs[0] if xs else None,
    }


def cert_tiles(exams):
    """허브의 자격증 선택 — ① 분류 탭(전문자격·기술자격) → ② 그 분류의 자격 타일.

    2026-12-16 사용자 지시: `자격증 선택` 아래에 세 분류 탭을 두고 기본값은 `전문자격`,
    분류를 고르면 그 분류의 자격 박스만 가나다 오름차순으로 보인다. 타일을 누르면 자격증
    전용 페이지로 이동하고, 연도·차수는 그 화면에서 고른다(허브에는 선택기를 두지 않는다).
    JS가 없으면 세 분류를 모두 펼쳐 보여 준다(noscript).
    """
    def tile(c):
        if c["status"] == "open":
            st = _cert_stats(exams, c["id"])
            # 2026-12-16 (2차) 사용자 지시: 박스 안의 자격 종류·기출 공개·저작권 유형 표기는
            #  분류 탭과 전용/문제 페이지에 이미 있으므로 메인 페이지 박스에서는 걷어낸다.
            #  수록 회차·문항 수는 자격명 오른쪽 한 곳에만 둔다(아래 중복 뱃지 없음).
            return f"""<a class="cert-tile is-open" href="{c['slug']}/index.html">
  <div class="ct-head">
    <h3 class="ct-name">{esc(c['name'])}</h3>
    <span class="ct-chip is-strong ct-count">{st['rounds']}개 회차 · {st['q']:,}문항</span>
  </div>
  <p class="ct-desc">{esc(c['desc'])}</p>
</a>"""
        # 수록 문제가 없는 자격(공인중개사 제외)의 메인 페이지 박스는 ‘수록 준비 중’만 표시하고
        # 링크(<a>)를 걷어내 비활성 <div>로 두어 클릭·터치로 이동하지 않게 한다.
        return f"""<div class="cert-tile is-soon" aria-disabled="true">
  <h3 class="ct-name">{esc(c['name'])}</h3>
  <p class="ct-desc">{esc(c['desc'])}</p>
  <span class="ct-meta"><span class="ct-chip is-strong">수록 준비 중</span></span>
</div>"""

    tabs, panels = "", ""
    for i, g in enumerate(GROUP_ORDER):
        cs = [c for c in CERTS if c["group"] == g]
        on = i == 0
        tabs += (f'<button type="button" class="cert-tab{" is-on" if on else ""}" data-cert-tab="{g}" '
                 f'role="tab" aria-selected="{"true" if on else "false"}" aria-controls="certs-{g}">'
                 f'{esc(GROUP_LABEL[g])}<span class="n">{len(cs)}</span></button>')
        panels += (f'<div class="cert-group{" is-on" if on else ""}" id="certs-{g}" data-group="{g}" role="tabpanel">'
                   f'<p class="cert-group-note">{esc(GROUP_DESC[g])}</p>'
                   f'<div class="cert-tiles">{"".join(tile(c) for c in cs)}</div></div>')
    return (f'<div class="cert-tabs" role="tablist" aria-label="자격 구분">{tabs}</div>'
            f'<div class="cert-groups">{panels}</div>'
            '<noscript><style>.cert-group{display:block!important}.cert-tab{display:none}</style></noscript>')


def hub_page(exams):
    """상위 허브 — 자격증만 고른다. 자격증을 누르면 그 자격증 전용 화면으로 이동한다.

    2026-12-16 사용자 지시: '최근 회차 바로 풀기' 코너를 없애고, 자격증·연도·회차를 한 화면에서
    고르지 않는다. 허브는 자격증 선택만, 연도·차수·교시 선택은 자격증별 전용 화면이 맡는다.
    """
    broker = _cert_stats(exams, "broker")
    housing = _cert_stats(exams, "housing")
    appraiser = _cert_stats(exams, "appraiser")
    open_certs = [c for c in sorted(CERTS, key=lambda c: c["name"]) if c["status"] == "open"]
    cert_q_line = ", ".join(f"{c['name']} {_cert_stats(exams, c['id'])['rounds']}개 회차 {_cert_stats(exams, c['id'])['q']}문항"
                          for c in open_certs)
    total_q = sum(e["questionCount"] for e in exams)
    total_rounds = sum(len({e.get("round") for e in exams if cert_id(e) == c["id"]})
                       for c in CERTS if c["status"] == "open")
    open_n = sum(1 for c in CERTS if c["status"] == "open")
    group_n = {g: sum(1 for c in CERTS if c["group"] == g) for g in GROUP_ORDER}
    tiles = cert_tiles(exams)
    stage_rows = ""
    for oc in [c for c in CERTS if c["status"] == "open"]:
        for st in oc.get("stages", []):
            stage_rows += (f"<tr><td><b>{esc(oc['name'])}</b></td><td><b>{esc(st['label'])}</b></td><td>{esc(st['subjects'])}</td>"
                           f"<td style=\"text-align:center\">{st['count']}문항</td>"
                           f"<td style=\"text-align:center\">{st['minutes']}분</td></tr>")
    open_names = "·".join(c["name"] for c in CERTS if c["status"] == "open")
    title = brand_title("전문자격·기술자격 기출문제 CBT — 자격증을 고르면 연도 → 차수 순서로")
    desc = (f"{SITE}은 자격증별 기출문제를 한곳에서 실제 CBT 화면으로 푸는 무료 학습 허브입니다. "
            f"전문자격 {group_n['national']}종·기술자격 {group_n['tech']}종을 "
            f"분류 탭으로 나누어 보여 주고, 자격증을 고르면 그 자격증 기출 화면에서 연도를 고르고 "
            f"이어 차수와 교시·과목을 차례로 골라 풉니다. 지금은 {len(CERTS)}종 가운데 {open_n}종"
            f"({cert_q_line}, 모두 {total_q}문항)을 수록했습니다. "
            "타이머·OMR·자동 채점·문항별 해설·오답노트를 모든 자격증에 똑같이 제공합니다.")
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": SITE,
            "alternateName": SITE_ALT,
            "url": BASE_URL + "/",
            "inLanguage": "ko",
            "description": desc,
            "publisher": {"@type": "Organization", "name": SITE, "url": BASE_URL + "/"},
        },
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": "자격증 선택",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": c["name"],
                 "url": f"{BASE_URL}/{c['slug']}/"}
                for i, c in enumerate(CERTS)
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": "다른 자격증은 언제 열리나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": f"국가전문자격 {group_n['national']}종은 문제지 전사와 공단 최종정답 대조를 마친 교시부터 차례로 엽니다. 국가기술자격 {group_n['tech']}종은 출제기준에 맞춘 자체 문제로 준비합니다. 자세한 준비 현황은 각 자격 페이지에서 확인할 수 있습니다."}},
                {"@type": "Question", "name": "정답은 어떻게 확인했나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "한국산업인력공단 Q-Net의 시험문제지와 최종정답을 문항별로 대조했습니다. 복수정답으로 처리된 문항도 그대로 반영합니다."}},
                {"@type": "Question", "name": "저작권 문제는 없나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "수록한 기출문제는 한국산업인력공단 Q-Net의 시험문제지를 바탕으로 하며, 출처를 표시하고 해설은 이 사이트가 직접 작성했습니다."}},
            ],
        },
    ]
    body = f"""<main id="main">
<section class="hero"><div class="wrap hero-grid">
  <div>
    <span class="chip brand">{SITE} · 자격증 기출 CBT 허브</span>
    <h1 class="hero-h1"><span class="hl"><span class="nw">자격증마다 다른 시험을,</span></span><span class="hl"><span class="nw">하나의 CBT 화면으로</span></span></h1>
    <p class="lead">전문자격·기술자격 기출문제를 실제 CBT 화면으로 무료로 풉니다.</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="#certs">자격증 고르기</a>
    </div>
    <div class="stats">
      <div><b>{open_n}</b><span>수록 자격</span></div>
      <div><b>{total_q}</b><span>수록 문항</span></div>
      <div><b>{total_rounds}</b><span>회차</span></div>
      <div><b>0원</b><span>이용료</span></div>
    </div>
  </div>
  <div class="hero-card hub-howto">
    <div class="row"><span class="chip brand">이용 방법</span><span class="chip">회원가입 없이</span></div>
    <ol class="mini-steps"><li><b>1</b>자격증 선택</li><li><b>2</b>연도 선택</li><li><b>3</b>차수·교시 선택</li></ol>
    <p>자격증을 고르면 기출 화면으로 이동합니다. 거기서 연도를 고르면 차수 선택지가 열리고, 차수까지 고르면 1교시부터 교시·과목과 ‘시작하기’ 버튼이 나옵니다.</p>
  </div>
</div></section>

<section id="certs"><div class="wrap">
  <h2 class="sec-title">자격증 선택</h2>
  <p class="sec-sub">분류(<b>전문자격·기술자격</b>)를 먼저 고르면 그 분류의 자격이 가나다순으로 나옵니다. 자격증을 고르면 연도 → 차수 → 교시·과목 순서로 기출을 고릅니다.</p>
  {tiles}
</div></section>

<section><div class="wrap">
  <h2 class="sec-title">수록 자격 시험 구성</h2>
  <p class="sec-sub">{open_names} 모두 교시마다 과목과 문항 수, 시험 시간이 다릅니다.</p>
  <div class="prose" style="max-width:none">
    <div class="table-scroll">
    <table class="stage-table">
      <thead><tr><th>자격</th><th>교시</th><th>과목</th><th style="text-align:center">문항</th><th style="text-align:center">시간</th></tr></thead>
      <tbody>{stage_rows}</tbody>
    </table>
    </div>
    <p>자격마다 과목별 100점 환산 40점 이상, 전 과목 평균 60점 이상이면 1차 시험에 합격합니다. 한 과목이라도 40점 미만이면 불합격이므로, 교시별로 약한 과목을 먼저 확인하는 편이 좋습니다.</p>
  </div>
</div></section>

<section><div class="wrap">
  <h2 class="sec-title">기출이음에서 하는 일</h2>
  <div class="cards">
    <article class="card"><div class="row"><span class="chip">1</span></div><h3>실전과 같은 응시 화면</h3><p>교시별 문항 수와 시간에 맞춘 타이머, OMR 답안지, 자동 채점, 과락 판정까지 실제 시험 흐름대로 풀어 봅니다.</p></article>
    <article class="card"><div class="row"><span class="chip">2</span></div><h3>핵심 이유 · 근거 · 오답 쟁점</h3><p>해설은 한두 줄 핵심 이유를 먼저 보여 주고, 근거 법령 조항과 판례 요지, 틀린 선지의 쟁점을 태그로 붙여 한눈에 읽히게 정리했습니다.</p></article>
    <article class="card"><div class="row"><span class="chip">3</span></div><h3>오답노트 · 단원 통계</h3><p>틀린 문항은 자동으로 쌓이고, 단원별 정답률로 다음에 풀 회차와 과목 순서를 정할 수 있습니다.</p></article>
    <article class="card"><div class="row"><span class="chip">4</span></div><h3>쉬어 가기 · 하루이음</h3><p>집중이 끊길 때 머리를 식히는 무료 미니게임 20종입니다. <a href="https://eum-studio.github.io/Games/" target="_blank" rel="noopener">공부 사이 쉬어 가기: 하루이음 미니게임</a></p></article>
  </div>
</div></section>

<section><div class="wrap prose">
  <h2>왜 자격증 → 연도 → 차수 순서인가</h2>
  <p><b><span class="wm-a">기출</span><span class="wm-em">이음</span></b>은 자격증마다 다른 시험 구조를 그대로 담습니다. 공인중개사·주택관리사·세무사는 1차·2차와 교시가 나뉘고, 감정평가사는 1차 객관식 5과목과 2차 논술 3교시로 나뉩니다. 자격증이 바뀌면 과목 이름과 문항 수가 달라집니다. 그래서 ① 자격증을 고르고 ② 연도를 고른 뒤 ③ 차수를 고르면, 그 차수의 과목이 1교시부터 차례로 열립니다. 자격증과 연도·차수를 한 화면에 몰아 두지 않고, 자격증을 고르면 그 자격증 기출 화면으로 옮겨 가서 고르게 한 것도 같은 이유입니다. 새 자격증이 늘어도 같은 화면과 같은 해설 형식을 그대로 쓰기 때문에, 한 번 익힌 사용법이 다른 자격증에서도 통합니다.</p>
  <h2>자주 묻는 질문</h2>
  <p><b>다른 자격증은 언제 열리나요?</b> 국가전문자격 {group_n['national']}종은 문제지 전사와 공단 최종정답 대조를 마친 교시부터 차례로 엽니다. 국가기술자격 {group_n['tech']}종은 출제기준에 맞춘 자체 문제로 준비합니다. 자세한 준비 현황은 각 자격 페이지에서 확인할 수 있습니다.</p>
  <p><b>정답은 어떻게 확인했나요?</b> 한국산업인력공단 Q-Net의 시험문제지와 최종정답을 문항별로 대조했습니다. 복수정답으로 처리된 문항도 그대로 반영합니다.</p>
  <p><b>저작권 문제는 없나요?</b> 수록한 기출문제는 한국산업인력공단 Q-Net의 시험문제지를 바탕으로 하며, 출처를 표시하고 해설은 이 사이트가 직접 작성했습니다.</p>
</div></section>
</main>
<script src="assets/js/hub.js?v={ASSET_VER}" defer></script>"""
    verify_head = "".join(
        f'<meta name="{k}" content="{v}">\n'
        for k, v in (("google-site-verification", VERIFY["google"]),
                     ("naver-site-verification", VERIFY["naver"])) if v)
    write("index.html", page(title, desc, body, rel="", active="certs", jsonld=jsonld, canonical="", exams=exams,
                             extra_head=verify_head, ogtype="website"))


def broker_page(exams, cert=None):
    """공인중개사 — ② 연도 → ③ 차수 순차 선택 화면(①은 이미 공인중개사)."""
    cert = cert or CERT_BY_ID["broker"]
    xs = cert_exams(exams, cert["id"])
    total_q = sum(e["questionCount"] for e in xs)
    rounds = group_rounds(xs)
    recap = ""
    for r, st in rounds.items():
        keys = sorted(st, key=lambda k: STAGE_ORDER.index(k))
        labels = " · ".join(STAGE_LABEL[k] for k in keys)
        recap += f'<li><b>{st[keys[0]]["year"]}년 제{r}회</b><span>{labels}</span></li>'
    years = sorted({e.get("year") for e in xs})
    flow = select_flow(
        exams, cert["id"], rel="../", anchor="select",
        heading="기출문제 선택",
        lead="연도를 고르면 차수 선택지가 열리고, 차수까지 고르면 교시·과목과 ‘시작하기’ 버튼이 나옵니다. 과목을 누르면 그 과목만 학습 모드로, 시작하기를 누르면 실전 모의고사로 풉니다.")
    title = brand_title(f"공인중개사 기출문제 CBT — 1차 1교시·2차 1교시·2차 2교시 {total_q}문항")
    desc = (f"{SITE} 공인중개사 기출문제 {total_q}문항을 연도 → 차수 순서로 골라 교시·과목별로 풉니다. "
            f"1차 1교시(부동산학개론·민법), 2차 1교시(중개사법·부동산공법), 2차 2교시(부동산공시에 관한 법령 및 부동산 관련 세법)를 실제 CBT 화면과 문항별 해설로 제공합니다.")
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": title,
            "url": f"{BASE_URL}/broker/",
            "inLanguage": "ko",
            "description": desc,
            "isPartOf": {"@type": "WebSite", "name": SITE, "url": BASE_URL + "/"},
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "자격증", "item": BASE_URL + "/"},
                {"@type": "ListItem", "position": 2, "name": "공인중개사", "item": f"{BASE_URL}/broker/"},
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": "공인중개사 2차는 교시가 어떻게 나뉘나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "2차 1교시는 공인중개사법령 및 중개실무 40문항과 부동산공법 40문항으로 80문항 100분이고, 2차 2교시는 부동산공시에 관한 법령 및 부동산 관련 세법 40문항으로 50분입니다."}},
                {"@type": "Question", "name": "교시를 따로 풀 수 있나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "네. 연도를 고르면 차수 선택지가 열리고, 차수까지 고르면 그 차수의 교시가 1교시부터 차례로 나오며 교시마다 ‘시작하기’ 버튼이 붙습니다. 시작하기는 실전 모의고사, 교시 안의 과목을 누르면 그 과목만 학습 모드로 풉니다."}},
                {"@type": "Question", "name": "해설에는 무엇이 들어 있나요?",
                 "acceptedAnswer": {"@type": "Answer", "text": "문항마다 정답인 이유를 한두 줄로 요약하고, 근거 법령 조항이나 판례 요지, 틀린 선지의 핵심 쟁점을 함께 붙였습니다."}},
            ],
        },
    ]
    body = f"""<main id="main">
<section class="hero"><div class="wrap hero-grid">
  <div>
    <span class="chip brand">공인중개사 · 국가전문자격</span>
    {hero_headline(cert)}
    <p class="lead">{esc(cert.get('lead', ''))}</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="#select">연도 → 차수 고르기</a>
    </div>
    <div class="stats">
      <div><b>{total_q}</b><span>수록 문항</span></div>
      <div><b>{len(rounds)}</b><span>회차</span></div>
      <div><b>{len(cert.get('stages', []))}</b><span>교시</span></div>
      <div><b>0원</b><span>이용료</span></div>
    </div>
  </div>
  <div class="hero-card recap-card">
    <div class="row"><span class="chip brand">수록</span><span class="chip">{years[0]}–{years[-1]}년</span></div>
    <h3>{len(rounds)}개 회차 · {len(cert.get('stages', []))}교시 · {total_q}문항</h3>
    <ul class="recap">{recap}</ul>
  </div>
</div></section>

<section id="cfg"><div class="wrap">
  <h2 class="sec-title">시험 구성</h2>
  <p class="sec-sub">공인중개사는 1차 1교시, 2차 1교시, 2차 2교시로 나뉩니다. 교시마다 과목과 문항 수, 시험 시간이 다릅니다.</p>
  <div class="prose" style="max-width:none">
    {stage_table(cert)}
    <p>과목별 100점 환산 40점 이상, 전 과목 평균 60점 이상이면 합격입니다. 한 과목이라도 40점 미만이면 불합격이므로, 교시별로 약한 과목을 먼저 확인하는 편이 좋습니다.</p>
    <p style="color:var(--sub)">출처: {esc(cert['host'])}. 시험 일정과 출제범위는 회차마다 공고로 달라지므로 원서접수 전에 시행기관 공고를 확인하세요.</p>
  </div>
</div></section>

<section id="rounds" aria-label="기출문제 선택"><div class="wrap">
  {flow}
  {all_rounds(exams, rel="../")}
  <div class="ad-slot" data-ad="home-mid"><div class="ad-inner">광고 영역</div></div>
</div></section>

<section><div class="wrap">
  <div class="partner-slot" data-partner="books" data-title="공인중개사 수험서·용품 추천"><div class="ad-inner">광고 영역</div></div>
</div></section>

<section><div class="wrap">
  <h2 class="sec-title">교시별 학습 포인트</h2>
  <div class="cards">
    <article class="card"><div class="row"><span class="chip brand">1차 1교시</span></div><h3>학개론 · 민법</h3><p>학개론은 계산 문항(수익률·현금흐름·감정평가)에서 단위를 통일하는 습관이 점수를 가릅니다. 민법은 판례 지문에서 결론보다 ‘어떤 요건이 문제되었는지’를 표시해 두면 흔들리지 않습니다.</p></article>
    <article class="card"><div class="row"><span class="chip brand">2차 1교시</span></div><h3>중개사법 · 부동산공법</h3><p>중개사법은 등록·자격·금지행위·중개보수처럼 숫자와 주체가 바뀌는 조문이 반복됩니다. 부동산공법은 국토계획법의 용도지역·지구, 도시개발·정비사업, 건축법의 허가·신고 대상을 표로 묶어 두면 빠르게 판단할 수 있습니다.</p></article>
    <article class="card"><div class="row"><span class="chip brand">2차 2교시</span></div><h3>공시법 · 세법</h3><p>공시법은 지적공부 등록사항·지목·축척·토지이동 신고처럼 절차와 기한이 문제됩니다. 세법은 취득세·재산세·종합부동산세·양도소득세의 납세의무자와 과세표준·세율 구조를 과세기준일과 함께 정리하세요.</p></article>
  </div>
</div></section>

<section><div class="wrap prose">
  <h2>공인중개사 기출문제, 어떤 순서로 풀까</h2>
  <p>최근 회차를 먼저 풀어 출제 경향을 확인하고, 틀린 단원을 앞 회차에서 다시 찾아 푸는 순서가 효율적입니다. 1차를 준비하는 중이라면 1차 1교시만, 2차를 준비한다면 2차 1교시와 2차 2교시를 나눠 풉니다. 2차 2교시는 40문항 50분이라 시간이 짧으므로, 실전 모의고사로 시간 감각을 먼저 익히는 편이 좋습니다.</p>
  <h2>해설은 이렇게 읽습니다</h2>
  <p>정답을 고른 뒤에는 ① 정답인 이유 한두 줄, ② 근거 법령 조항이나 판례 요지, ③ 다른 선지가 왜 틀렸는지 순서로 봅니다. 더 자세한 설명이 필요할 때만 ‘해설 자세히 보기’를 펼치면 되므로, 80문항을 한 번에 복습해도 스크롤이 길어지지 않습니다.</p>
  <h2>출처 및 이용 조건</h2>
  <p>시험문제지와 최종정답은 한국산업인력공단 Q-Net(공공누리 제1유형) 자료를 사용했습니다. 이 사이트는 공단의 공식 서비스가 아니며, 공단이 보증하거나 후원하지 않습니다.</p>
  <h2>자주 묻는 질문</h2>
  <p><b>공인중개사 2차는 교시가 어떻게 나뉘나요?</b> 2차 1교시는 공인중개사법령 및 중개실무 40문항과 부동산공법 40문항으로 80문항 100분이고, 2차 2교시는 부동산공시에 관한 법령 및 부동산 관련 세법 40문항으로 50분입니다.</p>
  <p><b>교시를 따로 풀 수 있나요?</b> 네. 연도를 고르면 차수 선택지가 열리고, 차수까지 고르면 그 차수의 교시가 1교시부터 차례로 나오며 교시마다 ‘시작하기’ 버튼이 붙습니다. 시작하기는 실전 모의고사, 교시 안의 과목을 누르면 그 과목만 학습 모드로 풉니다.</p>
  <p><b>해설에는 무엇이 들어 있나요?</b> 문항마다 정답인 이유를 한두 줄로 요약하고, 근거 법령 조항이나 판례 요지, 틀린 선지의 핵심 쟁점을 함께 붙였습니다.</p>
</div></section>

<section><div class="wrap prose">
  <h2>시험 준비 — 함께 보면 좋은 글</h2>
  <p>공인중개사 1차 과목과 합격기준, 2027년 준비 순서는 기준이음의 <a href="{blog_post_url("공인중개사-1차-시험-과목-합격기준")}" target="_blank" rel="noopener">공인중개사 1차 과목·합격기준과 2027년 준비 순서</a>에 정리했습니다.</p>
</div></section>
</main>"""
    write("broker/index.html", page(title, desc, body, rel="../", active="past", jsonld=jsonld,
                                   canonical="broker/", exams=exams, cert="broker"))


def open_cert_page(exams, cert):
    """수록이 끝난 자격증(공인중개사 제외)의 전용 페이지 — 히어로·시험 구성·연도/차수 선택·학습 포인트.

    공인중개사 페이지(broker_page)와 같은 단계별 노출 구조를 쓰되, 문구·학습 포인트·FAQ는
    CERTS의 자격별 값으로 만든다. canonical·sitemap 주소는 /<slug>/.
    """
    xs = cert_exams(exams, cert["id"])
    total_q = sum(e["questionCount"] for e in xs)
    rounds = group_rounds(xs)
    recap = ""
    for r, st in rounds.items():
        keys = sorted(st, key=lambda k: STAGE_ORDER.index(k))
        labels = " · ".join(STAGE_LABEL[k] for k in keys)
        recap += f'<li><b>{st[keys[0]]["year"]}년 제{r}회</b><span>{labels}</span></li>'
    years = sorted({e.get("year") for e in xs if e.get("year")})
    slug = cert["slug"]
    flow = select_flow(
        exams, cert["id"], rel="../", anchor="select",
        heading="기출문제 선택",
        lead="연도를 고르면 차수 선택지가 열리고, 차수까지 고르면 교시·과목과 ‘시작하기’ 버튼이 나옵니다. 과목을 누르면 그 과목만 학습 모드로, 시작하기를 누르면 실전 모의고사로 풉니다.")
    stage_line = " · ".join(f"{s['label']} {s['count']}문항" for s in cert.get("stages", []))
    title = brand_title(f"{cert['name']} 기출문제 CBT — {stage_line} {total_q}문항")
    desc = (f"{SITE} {cert['name']} 기출문제 {total_q}문항을 연도 → 차수 순서로 골라 교시·과목별로 풉니다. "
            + " ".join(f"{s['label']}({s['names']})" for s in cert.get("stages", []) if s.get("names"))
            + "를 실제 CBT 화면과 문항별 해설로 제공합니다.")
    points = "".join(
        f'<article class="card"><div class="row"><span class="chip brand">{esc(p["stage"])}</span></div>'
        f'<h3>{esc(p["title"])}</h3><p>{esc(p["body"])}</p></article>'
        for p in cert.get("study_points", []))
    faq = cert.get("faq") or []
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
    ]
    if faq:
        jsonld.append({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q["q"],
                            "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in faq],
        })
    faq_html = ("<h2>자주 묻는 질문</h2>" + "".join(
        f'<p><b>{esc(q["q"])}</b> {esc(q["a"])}</p>' for q in faq)) if faq else ""
    pass_html = f"<p>{esc(cert['pass'])}</p>" if cert.get("pass") else ""
    prep = CERT_PREP_BLOCKS.get(cert["id"])
    prep_html = ""
    if prep:
        link = f'<a href="{prep[0]}" target="_blank" rel="noopener">{prep[1]}</a>'
        prep_html = ('<section><div class="wrap prose">'
                     '<h2>시험 준비 — 함께 보면 좋은 글</h2>'
                     f'<p>{prep[2].format(link=link)}</p>'
                     '</div></section>')
    body = f"""<main id="main">
<section class="hero"><div class="wrap hero-grid">
  <div>
    <span class="chip brand">{esc(cert['name'])} · {esc(cert['kind'])}</span>
    {hero_headline(cert)}
    <p class="lead">{esc(cert.get('lead', ''))}</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="#select">연도 → 차수 고르기</a>
    </div>
    <div class="stats">
      <div><b>{total_q}</b><span>수록 문항</span></div>
      <div><b>{len(rounds)}</b><span>회차</span></div>
      <div><b>{len(cert.get('stages', []))}</b><span>교시</span></div>
      <div><b>0원</b><span>이용료</span></div>
    </div>
  </div>
  <div class="hero-card recap-card">
    <div class="row"><span class="chip brand">수록</span><span class="chip">{years[0]}년</span></div>
    <h3>{len(rounds)}개 회차 · {len(cert.get('stages', []))}교시 · {total_q}문항</h3>
    <ul class="recap">{recap}</ul>
  </div>
</div></section>

<section id="cfg"><div class="wrap">
  <h2 class="sec-title">시험 구성</h2>
  <p class="sec-sub">{esc(cert['name'])} 1차는 교시마다 과목과 문항 수, 시험 시간이 다릅니다.</p>
  <div class="prose" style="max-width:none">
    {stage_table(cert)}
    {pass_html}
    <p style="color:var(--sub)">출처: {esc(cert['host'])}. 시험문제지와 최종정답은 공단 Q-Net 자료(공공누리 제1유형, 출처표시)를 사용했습니다. 시험 일정과 출제범위는 회차마다 공고로 달라지므로 원서접수 전에 시행기관 공고를 확인하세요.</p>
  </div>
</div></section>

<section id="rounds" aria-label="기출문제 선택"><div class="wrap">
  {flow}
  {all_rounds(exams, rel="../", cid=cert["id"])}
  <div class="ad-slot" data-ad="home-mid"><div class="ad-inner">광고 영역</div></div>
</div></section>

<section><div class="wrap">
  <div class="partner-slot" data-partner="books" data-title="{esc(cert['name'])} 수험서·용품 추천"><div class="ad-inner">광고 영역</div></div>
</div></section>

<section><div class="wrap">
  <h2 class="sec-title">교시별 학습 포인트</h2>
  <div class="cards">{points}</div>
</div></section>

<section><div class="wrap prose">
  <h2>{esc(cert['name'])} 기출문제, 어떤 순서로 풀까</h2>
  <p>최근 회차를 먼저 풀어 출제 경향을 확인하고, 틀린 단원을 앞 회차에서 다시 찾아 푸는 순서가 효율적입니다. 교시별로 시간이 정해져 있으므로 ‘시작하기’로 실전 모의고사를 먼저 풀고, 과목을 눌러 약한 단원만 학습 모드로 다시 보는 편이 좋습니다.</p>
  <h2>해설은 이렇게 읽습니다</h2>
  <p>정답을 고른 뒤에는 ① 정답인 이유 한두 줄, ② 근거 법령 조항이나 판례 요지, ③ 다른 선지가 왜 틀렸는지 순서로 봅니다. 더 자세한 설명이 필요할 때만 ‘해설 자세히 보기’를 펼치면 됩니다.</p>
  <h2>출처 및 이용 조건</h2>
  <p>시험문제지와 최종정답은 한국산업인력공단 Q-Net의 공개 자료를 사용했습니다. 이 사이트는 공단의 공식 서비스가 아니며, 공단이 보증하거나 후원하지 않습니다.</p>
  {faq_html}
</div></section>
{prep_html}
</main>"""
    write(f"{slug}/index.html", page(title, desc, body, rel="../", active="past", jsonld=jsonld,
                                     canonical=f"{slug}/", exams=exams, cert=cert["id"]))


def hero_headline(cert):
    """자격증별 히어로 헤드라인 — 자격마다 다른 문장을 두 줄로 나눠 넣는다."""
    lines = cert.get("headline") or [cert["name"], "기출문제를 한 화면에"]
    spans = "".join(f'<span class="hl"><span class="nw">{esc(l)}</span></span>' for l in lines)
    return f'<h1 class="hero-h1">{spans}</h1>'


def stage_table(cert):
    """시험 구성표 — 교시·구분 / 과목 / 문항 / 시간."""
    rows = ""
    for s in cert.get("stages", []):
        cnt = f"{s['count']}문항" if s.get("count") else "필답·작업형"
        rows += (f"<tr><td><b>{esc(s['label'])}</b></td><td>{esc(s['subjects'])}</td>"
                 f"<td style=\"text-align:center\">{cnt}</td>"
                 f"<td style=\"text-align:center\">{s['minutes']}분</td></tr>")
    return ("<div class=\"table-scroll\"><table class=\"stage-table\"><thead><tr><th>교시·구분</th><th>과목</th>"
            "<th style=\"text-align:center\">문항</th>"
            "<th style=\"text-align:center\">시간</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></div>")


def soon_select_note(cert):
    if cert["group"] == "tech":
        return ("국가기술자격은 시험문제와 답안을 공개하지 않습니다(문제은행·CBT 방식). "
                "그래서 공단 출제기준에 맞춘 자체 문제로 교시·과목 단위 풀이를 준비하고 있습니다.")
    return ("시험문제지 공개 범위와 이용 조건을 확인한 뒤, 수록이 끝난 교시부터 차례로 엽니다. "
            "그 전에도 연도를 골라 그 해 시험 구성을 확인할 수 있습니다.")


def soon_flow(cert, rel="../"):
    """미수록 자격의 연도·회차 선택 영역.

    수록된 자격(공인중개사)과 같은 화면 구조로 연도 → 차수/구분을 고르게 하되, 아직 문항이
    없으므로 고른 단계마다 ‘준비 중’ 안내와 그 차수의 시험 구성을 보여 준다.
    같은 flow.js를 그대로 쓰기 위해 패널에 data-missing="1"을 붙인다.
    """
    years = [2026, 2025, 2024]
    rounds = cert.get("rounds") or [{"stage": 1, "label": "1차", "sub": ""}]
    year_chips = "".join(
        f'<button type="button" class="fchip" data-year-chip data-year="{y}" aria-pressed="false">'
        f'<b>{y}년</b><span class="fc-sub">기출 준비 중</span></button>' for y in years)
    stage_chips = "".join(
        f'<button type="button" class="fchip" data-stage-chip data-stage="{r["stage"]}" '
        f'data-sub="{esc(r["sub"])}" aria-pressed="false"><b>{esc(r["label"])}</b>'
        f'<span class="fc-sub">{esc(r["sub"])}</span></button>' for r in rounds)
    panels = ""
    note = esc(soon_select_note(cert))
    for y in years:
        for r in rounds:
            st = [s for s in cert.get("stages", [])
                  if (r["label"] == "1차" and s["label"].startswith("1차"))
                  or (r["label"] == "2차" and s["label"].startswith("2차"))
                  or (r["label"] in ("필기", "실기") and s["label"] == r["label"])]
            line = " · ".join(f'{s["label"]} {s["subjects"]}' for s in st) or esc(r["sub"])
            total = sum(s["count"] for s in st)
            tot = f" · {total}문항" if total else ""
            panels += (f'<div class="flow-panel" data-cert="{cert["id"]}" data-year="{y}" '
                       f'data-stage="{r["stage"]}" data-missing="1">'
                       f'<div class="flow-empty"><h3>{y}년 {esc(r["label"])}는 준비 중입니다</h3>'
                       f'<p>{line}{tot}</p>'
                       f'<p style="margin-top:6px">{note}</p></div></div>')
    steps = ('<li class="flow-step is-done"><span class="fs-n">1</span><span class="fs-t">'
             f'<span class="fs-l">자격증</span><b class="fs-v">{esc(cert["name"])}</b></span></li>'
             '<li class="flow-step"><span class="fs-n">2</span><span class="fs-t">'
             '<span class="fs-l">연도</span><b class="fs-v" data-val="year">선택 전</b></span></li>'
             '<li class="flow-step"><span class="fs-n">3</span><span class="fs-t">'
             '<span class="fs-l">차수</span><b class="fs-v" data-val="stage">선택 전</b></span></li>')
    return f"""<section class="flow" id="select" data-flow data-cert="{cert["id"]}" data-cert-name="{esc(cert["name"])}">
  <h2 class="sec-title">기출문제 선택</h2>
  <p class="sec-sub">연도를 고르면 차수 선택지가 열립니다. 지금은 수록 준비 중이라 연도·차수를 고르면 그 회차의 시험 구성과 준비 상태를 보여 줍니다.</p>
  <ol class="flow-steps">{steps}</ol>
  <div class="flow-row" data-row="year"><div class="flow-label"><span class="fl-n">2</span>연도</div>
    <div class="flow-chips">{year_chips}</div></div>
  <div class="flow-row" data-row="stage"><div class="flow-label"><span class="fl-n">3</span>차수</div>
    <div class="flow-chips">{stage_chips}</div>
    <p class="flow-hint" data-hint hidden></p></div>
  <p class="flow-live" data-live aria-live="polite"></p>
  <div class="flow-out">{panels}</div>
</section>"""


def soon_cert_page(exams, cert):
    """수록 전 자격의 전용 페이지 — 자격 개요 · 기출 자료 현황 · 연도/회차 선택 영역.

    2026-12-16 (3차): Q-Net 국가전문자격 24종과 국가공인자격 4종을 더하면서, 문항을 아직 넣지 않은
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
        block_html = (f'<div class="cert-block" id="why"><h3>이 자격을 아직 수록하지 않는 이유</h3>'
                      f'<p>{esc(cert["block"])}</p></div>')

    # 기출 자료 현황 — Q-Net 자료실에서 직접 확인한 게시글
    src_html = ""
    if rows and gid:
        body_rows = ""
        for r in rows:
            a_title = esc(r["a"]["title"]) if r.get("a") else "—"
            lbl = f'{r["year"]}년 제{r["round"]}회' + (f' · {r["track"]}' if r.get("track") else "")
            body_rows += (f'<tr><td data-label="회차"><b>{lbl}</b></td>'
                          f'<td data-label="시험문제지 게시글">{esc(r["q"]["title"])}</td>'
                          f'<td data-label="최종정답 게시글">{a_title}</td></tr>')
        src_html = f"""<section id="sources"><div class="wrap">
  <h2 class="sec-title">기출 자료 현황</h2>
  <p class="sec-sub">Q-Net 「기출문제 내려받기」·「최종정답」 자료실에서 직접 확인한 최근 회차입니다. 문제지와 최종정답이 모두 공개되어 있습니다.</p>
  <div class="prose" style="max-width:none">
    <div class="table-scroll">
    <table class="src-table">
      <thead><tr><th>회차</th><th>시험문제지 게시글</th><th>최종정답 게시글</th></tr></thead>
      <tbody>{body_rows}</tbody>
    </table>
    </div>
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
    elif cert["group"] == "public":
        exam_body = ('<p>기출문제를 확보할 수 없어 원문 문항은 담지 않습니다. 시행기관 출제기준에 맞춘 자체 문제로 '
                     '준비할 수 있는 범위(과목·문항 수·배점)를 정리해 이 자리에 표로 채웁니다.</p>')
    else:
        tracks = "·".join(src_stage_note(cert))
        head = f'{esc(cert["name"])} 시험은 {esc(tracks)} 시험으로 시행됩니다. ' if tracks else ''
        exam_body = (f'<p>{head}교시·과목별 문항 수와 시험 시간은 시행기관 시행계획 공고로 확인해 이 자리에 '
                     f'표로 채운 뒤, 문제지 전사와 함께 공개합니다. 확인하지 않은 값을 먼저 적지 않습니다.</p>')

    flow_html = "" if cert["group"] == "public" else soon_flow(cert, rel="../")
    if latest:
        stats = (f'<div><b>{latest["year"]}</b><span>최근 공개 회차</span></div>'
                 f'<div><b>{len(rows)}</b><span>확인한 회차</span></div>'
                 f'<div><b>제1유형</b><span>이용 조건</span></div>'
                 f'<div><b>0원</b><span>이용료</span></div>')
        _a = (src.get("a") or [])
        _ak = _round_key(_a[0]["title"]) if _a else None
        hero_note = (f'문제지 {latest["year"]}년 제{latest["round"]}회까지 · 최종정답 '
                     f'{_ak[0]}년 제{_ak[1]}회까지 공개 확인' if _ak else
                     f'문제지 {latest["year"]}년 제{latest["round"]}회까지 공개 확인')
    elif stages:
        stats = (f'<div><b>{len(stages)}</b><span>교시·구분</span></div>'
                 f'<div><b>{total_q}</b><span>문항 합계</span></div>'
                 f'<div><b>준비 중</b><span>기출 수록</span></div>'
                 f'<div><b>0원</b><span>이용료</span></div>')
        hero_note = cert.get("note", "기출 수록 준비 중")
    else:
        stats = (f'<div><b>비공개</b><span>기출 공개</span></div>'
                 f'<div><b>{esc(cert["host"])}</b><span>시행기관</span></div>'
                 f'<div><b>0원</b><span>이용료</span></div>')
        hero_note = cert.get("note", "기출 수록 준비 중")

    tail_note = ("수록이 끝난 교시부터 이 화면에서 바로 풀 수 있습니다. 그 전에는 위의 기출 자료 현황으로 어떤 회차가 "
                 "공개되어 있는지 확인하고, 문제지와 최종정답을 직접 받아 먼저 풀어 보는 것도 좋습니다."
                 if rows else
                 "기출 공개·이용 조건이 확인되면 다른 자격과 같은 CBT 화면(타이머·OMR·채점·해설)으로 수록합니다. "
                 "그 전까지는 시행기관 안내를 기준으로 준비하세요.")
    if rows:
        hero_para = f"{hero_note}. 수록이 끝나면 이 화면에서 연도와 차수를 골라 실제 시험 시간에 맞춰 풀 수 있습니다."
        actions = ('<a class="btn btn-primary" href="#sources">기출 자료 보기</a>'
                   '<a class="btn btn-ghost" href="#exam">시험 구성 보기</a>')
    elif cert.get("block"):
        hero_para = "기출 확보·이용 조건이 확인되지 않아 지금은 수록하지 않습니다. 확인한 내용을 이 화면에 그대로 적어 두었습니다."
        actions = ('<a class="btn btn-primary" href="#why">공개·이용 조건 보기</a>'
                   '<a class="btn btn-ghost" href="#exam">시험 구성 보기</a>')
    else:
        hero_para = (f"{hero_note}. 공단 출제기준에 맞춘 자체 문제로 교시·과목 단위 풀이를 준비하고 있습니다. "
                     "수록이 끝나면 이 화면에서 연도와 차수를 골라 풀 수 있습니다.")
        actions = ('<a class="btn btn-primary" href="#select">연도 → 차수 고르기</a>'
                   '<a class="btn btn-ghost" href="#exam">시험 구성 보기</a>')
    faq_plain = [
        {"q": f"{cert['name']} 기출문제는 공개되어 있나요?",
         "a": (f"{cert['host']} 자료실에 최근 회차 시험문제지와 최종정답이 공개되어 있고, 이용 조건은 공공누리 제1유형(출처표시)입니다."
               if license_line else cert.get("block", "기출 공개·이용 조건을 확인 중입니다."))},
        {"q": f"{cert['name']} 기출문제는 언제 풀 수 있나요?",
         "a": "문제지 전사와 최종정답 대조를 마친 회차부터 이 화면에서 연도·차수를 골라 바로 풉니다."},
    ]
    faq_html = "<h2>자주 묻는 질문</h2>" + "".join(
        f'<p><b>{esc(q["q"])}</b> {esc(q["a"])}</p>' for q in faq_plain)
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
                {"@type": "Question", "name": q["q"],
                 "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in faq_plain
            ],
        },
    ]
    body = f"""<main id="main">
<section class="hero"><div class="wrap hero-grid">
  <div>
    <span class="chip brand">{esc(cert['name'])} · {esc(kind)}</span>
    {hero_headline(cert)}
    <p class="lead">{esc(cert.get('lead', ''))}</p>
    <div class="hero-actions">{actions}</div>
    <div class="stats">{stats}</div>
  </div>
  <div class="hero-card">
    <div class="row"><span class="chip brand">{esc(kind)}</span><span class="chip">{esc(cert.get('note', '기출 수록 준비 중'))}</span></div>
    <h3>{esc(cert['host'])}</h3>
    <p>{esc(hero_para)}</p>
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
  {flow_html}
  <div class="ad-slot" data-ad="home-mid"><div class="ad-inner">광고 영역</div></div>
</div></section>

<section><div class="wrap prose">
  <h2>{esc(cert['name'])} 기출문제, 무엇부터 볼까</h2>
  <p>{tail_note}</p>
  <h2>같은 분류의 다른 자격</h2>
  <div class="stage-siblings" style="margin-top:8px"><span>{esc(kind)}</span>{group_links}</div>
  <div class="stage-siblings" style="margin-top:6px"><span>분류별 전체 보기</span>{group_nav}</div>
  <p style="margin-top:12px"><a href="../index.html">자격증 전체 보기</a></p>
  {faq_html}
</div></section>
</main>"""
    write(f"{slug}/index.html",
          page(title, desc, body, rel="../", active="past", jsonld=jsonld,
               canonical=f"{slug}/", exams=exams, cert=cert["id"], robots="noindex,follow"))


def wrong_page(exams):
    """오답노트 전용 페이지 — 브라우저에 저장된 풀이·오답 기록을 자격·회차·과목별로 보여 준다.

    기록은 응시 화면(app.js)이 localStorage(cbt.wrong.v1)에 남긴다. 이 페이지는 읽기만 하고,
    고른 범위로 응시 화면(mode=wrong / mode=study)에 바로 들어가는 링크를 만든다.
    """
    title = brand_title("오답노트 — 자격·회차·과목별 틀린 문항 모아 보기")
    desc = (f"{SITE} 오답노트입니다. 문제를 풀며 틀린 문항을 자격시험별·회차별·과목별로 모아 보고, "
            "같은 문항을 다시 풀거나 해설로 복습합니다. 기록은 이 브라우저에만 저장됩니다.")
    jsonld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "url": f"{BASE_URL}/wrong/",
        "inLanguage": "ko",
        "description": desc,
        "isPartOf": {"@type": "WebSite", "name": SITE, "url": BASE_URL + "/"},
    }
    body = f"""<main id="main">
<section class="hero"><div class="wrap hero-grid">
  <div>
    <span class="chip brand">오답노트</span>
    <h1 class="hero-h1"><span class="hl"><span class="nw">틀린 문항만 모아,</span></span><span class="hl"><span class="nw">다시 풀고 해설로 복습</span></span></h1>
    <p class="lead">문제를 풀다 틀린 문항은 자동으로 이 브라우저에 쌓입니다. 자격시험·회차·과목별로 모아 보고, 그 자리에서 다시 풀거나 해설로 넘어갑니다.</p>
    <div class="hero-actions">
      <a class="btn btn-ghost" href="../index.html">자격증 선택</a>
    </div>
    <div class="stats" id="wnStats">
      <div><b id="wnCnt">0</b><span>틀린 문항</span></div>
      <div><b id="wnExams">0</b><span>회차</span></div>
      <div><b id="wnSubj">0</b><span>과목</span></div>
      <div><b>이 브라우저</b><span>저장 위치</span></div>
    </div>
  </div>
  <div class="hero-card">
    <div class="row"><span class="chip brand">기록 안내</span><span class="chip">회원가입 없이</span></div>
    <h3>기록은 이 기기에만 저장됩니다</h3>
    <p>오답 기록은 브라우저 저장소(localStorage)에만 남습니다. 다른 기기나 다른 브라우저에서는 보이지 않고, 방문 기록·사이트 데이터를 지우면 함께 지워집니다.</p>
  </div>
</div></section>

<section id="wnBody"><div class="wrap">
  <div class="wn-panel" id="wnPanel">
    <p class="wn-loading">불러오는 중…</p>
  </div>
  <div class="ad-slot" data-ad="home-mid"><div class="ad-inner">광고 영역</div></div>
</div></section>
</main>
<script src="../assets/js/data.js?v={ASSET_VER}"></script>
<script src="../assets/js/wrong.js?v={ASSET_VER}" defer></script>"""
    write("wrong/index.html",
          page(title, desc, body, rel="../", active="wrong", jsonld=jsonld,
               canonical="wrong/", exams=exams))


def cbt_page(exams):
    # 회차·교시 선택기의 닫힌 표시가 곧 시험 이름이 된다(상단 제목을 따로 두지 않아 겹침·잘림이 없다).
    #  · 가장 긴 항목이 '2026년 제37회 공인중개사 1차 1교시'라 폰 390px에서도 잘리지 않는다.
    #  · 정렬은 연도 최신순, 같은 연도 안에서는 1교시 → 2교시 오름차순(교시 키 순서).
    ordered = sorted(exams, key=lambda e: (-int(e.get("year") or 0),
                                           STAGE_ORDER.index(stage_key(e)) if stage_key(e) in STAGE_ORDER else 9))
    opts = ""
    for e in ordered:
        opts += f'<option value="{e["id"]}">{esc(e["title"])}</option>'
    title = brand_title("문제 풀이 — 자격증 기출문제 CBT")
    desc = f"{SITE} 문제 풀이 화면입니다. 공인중개사·주택관리사·감정평가사·세무사 기출문제를 실전 CBT 화면으로 풀어보세요. 타이머·OMR·자동 채점·문항별 해설과 오답노트를 제공합니다."
    # 응시 화면 구조 (2026-12-15 개편)
    #  · 상단은 두 줄로 줄인다: ① 뒤로가기 + 회차·교시 선택기(=시험 이름) + 문항 요약 ② 과목 칩(한 줄, 넘치면 옆으로 스크롤)
    #  · 화면에 붙는 바는 한 줄(40px)만: 모드 · 남은 시간 · 현재 문항 · 진행바. 제출 버튼은 폭에 따라 한 곳에만 둔다.
    body = f"""<div class="exam-bar" id="examBar">
  <div class="wrap exam-bar-top">
    <a class="icon-btn exam-back" href="./broker/index.html" aria-label="기출 목록으로">←</a>
    <label class="exam-select-wrap"><span class="scHdn">회차·교시 선택</span>
      <select id="examSelect" class="exam-select" aria-label="회차·교시 선택">{opts}</select></label>
    <div class="exam-sub" id="examSub">전체 과목 · {exams[0]['questionCount']}문항</div>
  </div>
  <div class="wrap subj-bar" id="subjectChips" aria-label="과목 선택"></div>
</div>

<div class="exam-dock" id="examDock">
  <div class="dock-inner">
    <span class="dock-mode" id="dockMode">문제 풀이</span>
    <div class="timer" id="timer" style="display:none">--:--</div>
    <span class="dock-count" id="dockCount"><b>1</b> / {exams[0]['questionCount']}</span>
    <button class="btn btn-primary btn-sm dock-submit" id="submitBtn" style="display:none">답안 제출</button>
  </div>
  <div class="progress dock-progress" aria-hidden="true"><i id="progressBar"></i></div>
</div>

<main class="wrap">
  <div class="cbt-shell">
    <div class="cbt-main">
      <section id="questionArea" aria-live="polite"></section>
      <!-- 문항 묶음 사이 비침해 광고: 문제 카드 아래(본문 흐름)에만 둔다.
           광고 단위가 없으면 CSS 기본값(display:none)으로 아무 자리도 차지하지 않는다. -->
      <div class="ad-band" id="qAdBand" hidden>
        <div class="ad-slot" data-ad="cbt-feed"><div class="ad-inner">광고</div></div>
        <div class="partner-slot" data-partner data-title="쿠팡 추천 상품"></div>
      </div>
      <div class="ad-band" id="resultAd" hidden>
        <div class="ad-slot" data-ad="cbt-result"><div class="ad-inner">광고</div></div>
        <div class="partner-slot" data-partner data-title="쿠팡 추천 상품"></div>
      </div>
    </div>
    <aside class="omr" id="omr">
      <div class="omr-card">
        <h3>답안지 (OMR)</h3>
        <div class="sub">번호를 누르면 해당 문항으로 이동합니다</div>
        <div class="omr-grid" id="omrGrid"></div>
        <div class="omr-legend">
          <span><i style="background:var(--brand)"></i>답함</span>
          <span><i style="background:var(--flag)"></i>나중에</span>
          <span><i style="background:var(--line)"></i>미답</span>
        </div>
        <div class="omr-sub" id="omrStats"></div>
      </div>
      <div class="ad-slot rail-ad" data-ad="cbt-rail"><div class="ad-inner">광고</div></div>
    </aside>
  </div>
</main>

<div class="mobile-bar">
  <button class="btn btn-ghost btn-sm" id="mobilePrev">← 이전</button>
  <button class="btn btn-primary btn-sm" id="mobileSubmit" style="display:none">제출</button>
  <button class="btn btn-ghost btn-sm" id="mobileNext">다음 →</button>
</div>

<div class="modal" id="modal" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
  <div class="modal-card">
    <h3 id="modalTitle">확인</h3>
    <p id="modalBody"></p>
    <div class="row">
      <button class="btn btn-ghost btn-sm" id="modalCancel">취소</button>
      <button class="btn btn-primary btn-sm" id="modalOk">확인</button>
    </div>
  </div>
</div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>

<!-- 채점 결과 화면에 붙는 '머리 식히기' 카드. app.js가 복제해 결과 카드 아래에 넣는다.
     버튼 라벨에 괄호를 쓰지 않는다. 브랜드명은 '하루이음'으로 확정되어 있다. -->
<template id="restCardTpl">
  <div class="rest-card">
    <div class="rest-card-copy">
      <h3 class="rest-card-title">머리 식히기</h3>
      <p class="rest-card-lede">오늘 문제 풀이를 완료하셨습니다! 잠깐 머리를 식히러 가시겠습니까?</p>
    </div>
    <div class="rest-card-actions">
      <button class="btn btn-ghost btn-sm" type="button" id="restStayBtn">다시 풀기 · 오답 검토</button>
      <a class="btn btn-primary btn-sm" id="restGamesBtn" href="https://eum-studio.github.io/Games/?from=cbt" target="_blank" rel="noopener">☕ 하루이음에서 머리 식히기 ↗</a>
    </div>
  </div>
</template>

<script src="./assets/js/data.js?v={ASSET_VER}"></script>
<script src="./assets/js/app.js?v={ASSET_VER}"></script>
<script src="./assets/js/ads.js"></script>
</body>
</html>
"""
    # cbt.html 은 응시 화면이다. 검색 색인은 막지만, 문제 카드 아래(본문 흐름)와 결과 화면에는
    # 광고 슬롯을 둔다(2026-12-15 사용자 지시: 제 기능 우선, 광고는 잘 드러나게).
    write("cbt.html", f"""<!DOCTYPE html>
<html lang="ko" data-theme="light">
<head>
{head_common("./")}<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="noindex,follow">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE}">
<meta property="og:url" content="{BASE_URL}/cbt.html">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{BASE_URL}/assets/img/og.png?v={OG_VER}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{BASE_URL}/assets/img/og.png?v={OG_VER}">
</head>
<body class="cbt">
<a class="skip" href="#questionArea">문제로 바로 가기</a>
{header("./", "study")}
{body}""")


def data_js(exams):
    certs = [{"id": c["id"], "name": c["name"], "kind": c["kind"], "group": c["group"],
              "slug": c["slug"], "status": c["status"], "host": c["host"]} for c in CERTS]
    write("assets/js/data.js",
          "window.CBT_EXAMS = " + json.dumps(exams, ensure_ascii=False, separators=(",", ":")) + ";\n"
          + "window.CBT_CERTS = " + json.dumps(certs, ensure_ascii=False, separators=(",", ":")) + ";\n")


def sitemap(exams):
    today = datetime.date.today().isoformat()
    urls = [("", "1.0")]
    for c in CERTS:
        if c["status"] != "open":
            # 수록 전 자격의 안내 페이지는 noindex,follow로 두고 사이트맵에서 뺀다(2026-12-23).
            continue
        urls.append((f"{c['slug']}/", "0.95"))
    urls += [("about.html", "0.5"), ("privacy.html", "0.3"), ("terms.html", "0.3"), ("contact.html", "0.4")]
    for e in exams:
        urls.append((f"past/{e['id']}/", "0.9"))
        for s in e["subjects"]:
            urls.append((f"past/{e['id']}/{s['id']}.html", "0.9"))
    items = "".join(
        f"<url><loc>{BASE_URL}/{u}</loc><lastmod>{today}</lastmod><changefreq>monthly</changefreq><priority>{p}</priority></url>"
        for u, p in urls)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + items + "</urlset>\n")
    write("robots.txt", f"""User-agent: *
Allow: /
Disallow: /cbt.html
Disallow: /wrong/

Sitemap: {BASE_URL}/sitemap.xml
""")


def sync_static_pages(exams=None):
    """정적 페이지(소개·약관·방침·문의)의 상단 메뉴와 하단 푸터를 새 구조로 맞춘다.

    이 네 페이지는 build.py가 본문을 만들지 않고 손으로 관리되므로, 배포 직전에
    헤더 안의 nav 블록·nav.js 참조·하단 푸터(자격증별 '기출·해설')·og:image 버전만
    같춰 준다(본문은 그대로 둔다).
    """
    pages = (("about.html", "about"), ("privacy.html", ""),
             ("terms.html", ""), ("contact.html", ""))
    footer_block = footer("./", exams or []).split("</footer>")[0] + "</footer>"
    for name, active in pages:
        path = os.path.join(ROOT, name)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            text = f.read()
        new_nav = nav_html("./", active)
        text, n = re.subn(r'<nav class="nav"[\s\S]*?</nav>', new_nav, text, count=1)
        if n != 1:
            print("warn: nav 를 찾지 못함 —", name)
        text = text.replace('href="./cbt.html?exam=j37-1st&amp;mode=wrong">오답노트',
                            'href="./wrong/index.html">오답노트')
        text, fn = re.subn(r'<footer class="site-footer">[\s\S]*?</footer>',
                           lambda m: footer_block, text, count=1)
        if fn != 1:
            print("warn: footer 를 찾지 못함 —", name)
        text = re.sub(r'(property="og:image" content="[^"]*assets/img/og\.png)(?:\?v=\d+)?"',
                      lambda m: m.group(1) + f'?v={OG_VER}"', text)
        text = re.sub(r'(assets/css/site\.css)\?v=[^"]+',
                      lambda m: f'{m.group(1)}?v={ASSET_VER}', text)
        text = re.sub(r'(assets/js/nav\.js)\?v=[^"]+',
                      lambda m: f'{m.group(1)}?v={ASSET_VER}', text)
        if "assets/js/nav.js" not in text:
            text = text.replace("</body>",
                                f'<script src="./assets/js/nav.js?v={ASSET_VER}" defer></script>\n</body>')
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print("synced nav+footer", name)


def main():
    global BASE_URL
    args = sys.argv[1:]
    if "--base" in args:
        BASE_URL = args[args.index("--base") + 1].rstrip("/")
    exams = load_exams()
    load_sources()
    data_js(exams)
    hub_page(exams)
    broker_page(exams)
    for c in CERTS:
        if c["status"] == "open" and c["id"] != "broker":
            open_cert_page(exams, c)
        elif c["status"] != "open":
            soon_cert_page(exams, c)
    wrong_page(exams)
    cbt_page(exams)
    for e in exams:
        round_page(e, exams)
        for s in e["subjects"]:
            subject_page(e, s, exams)
    sitemap(exams)
    sync_static_pages(exams)
    print("done. BASE_URL =", BASE_URL, "| exams:", [e["id"] for e in exams])


if __name__ == "__main__":
    main()
