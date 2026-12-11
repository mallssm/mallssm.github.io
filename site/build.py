#!/usr/bin/env python3
"""말씀자료실 사이트 짓기: data/ → _site/ (GitHub Pages). 표준 라이브러리만 쓴다.

python3 site/build.py            # _site/ 에 쓴다
python3 site/build.py --out DIR  # 다른 곳에 쓴다
"""
import html
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BASE = "https://mallssm.github.io"
REPO = "https://github.com/mallssm/mallssm.github.io"
OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "_site"
CSS = (Path(__file__).parent / "style.css").read_text(encoding="utf-8")

E = html.escape
SIG = {"확실": ("s-sure", "on on on"), "유력": ("s-likely", "on on off"), "약함": ("s-weak", "on off off"), "논쟁": ("s-debate", "half half half")}
GRADE = {"A": "발굴보고서·학술지·소장 기록", "B": "학술서·사전", "C": "대중 자료"}
CARD_KEYS = ["id", "종류", "이름", "구절", "osis", "무엇", "언제", "어디", "발굴", "소장", "요지", "출처", "반론", "신호", "설교거리", "확인일"]
PASSAGE_KEYS = ["id", "book", "범위", "osis", "제목", "한줄답", "강조", "그시대", "강단", "틀린말", "바른말", "문답", "카드", "자료실견해", "작성", "확인", "상태"]


def load():
    books = json.loads((DATA / "books.json").read_text(encoding="utf-8"))
    cards = {}
    for f in sorted((DATA / "cards").glob("*.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        miss = [k for k in CARD_KEYS if k not in c]
        if miss:
            sys.exit(f"{f.name}: 빠진 칸 {miss}")
        cards[c["id"]] = c
    passages = []
    for f in sorted((DATA / "passages").glob("*/*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        miss = [k for k in PASSAGE_KEYS if k not in p]
        if miss:
            sys.exit(f"{f.name}: 빠진 칸 {miss}")
        for cid in p["카드"]:
            if cid not in cards:
                sys.exit(f"{f.name}: 없는 카드 {cid}")
        passages.append(p)
    return books, cards, passages


def sig(s, extra=""):
    cls, dots = SIG[s]
    ds = "".join(f'<i class="{d}"></i>' for d in dots.split() if d != "off") + "".join("<i></i>" for d in dots.split() if d == "off")
    return f'<span class="sig {cls}{extra}"><span class="dots">{ds}</span>{E(s)}</span>'


def page(title, desc, body, path):
    url = f"{BASE}{path}"
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}"><meta property="og:type" content="article"><link rel="canonical" href="{url}">
<style>{CSS}</style></head>
<body><div class="page">
<nav class="crumb"><a href="/">말씀자료실</a></nav>
{body}
<footer class="foot">데이터 <a href="{REPO}/blob/main/LICENSE-DATA.md">CC BY 4.0</a> · 코드 MIT · <a href="{REPO}">GitHub</a></footer>
</div></body></html>
"""


def write(path, text):
    f = OUT / path.strip("/") / "index.html" if not path.endswith(".html") else OUT / path.strip("/")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


def sources_html(c):
    rows = []
    for s in c["출처"]:
        t = E(s["서지"])
        if s.get("주소"):
            t = f'<a href="{E(s["주소"])}" rel="nofollow">{t}</a>'
        rows.append(f'<li><span class="gr">출처 {E(s["등급"])} · {E(GRADE.get(s["등급"], ""))}</span>{t}</li>')
    return f'<ul class="src">{"".join(rows)}</ul>'


def counter_html(c):
    if not c["반론"]:
        return ""
    rows = "".join(f'<li><b>{E(r["학자"])}</b> — {E(r["요지"])} <span class="gr">{E(r["서지"])}</span></li>' for r in c["반론"])
    return f'<h3>반론과 다른 견해</h3><ul class="src">{rows}</ul>'


def facts_html(c):
    items = [("무엇", c["무엇"]), ("언제", c["언제"]), ("어디", c["어디"]), ("발굴", c["발굴"]), ("소장", c["소장"])]
    return "<dl>" + "".join(f"<dt>{k}</dt><dd>{E(v)}</dd>" for k, v in items if v) + "</dl>"


def best_grade(c):
    gs = sorted(s["등급"] for s in c["출처"])
    return gs[0] if gs else "-"


def legend():
    return '<div class="legend">' + "".join(sig(s) for s in SIG) + "</div>"


def build_passage(p, cards, bookname):
    answer = E(p["한줄답"])
    if p.get("강조") and p["강조"] in p["한줄답"]:
        answer = answer.replace(E(p["강조"]), f"<em>{E(p['강조'])}</em>", 1)
    era = p["그시대"]
    era_sig = f' {sig(cards[p["그시대카드"]]["신호"], " inline-sig")}' if p.get("그시대카드") in cards else ""
    era_html = "".join(f"<p>{E(t)}{era_sig if i == 0 else ''}</p>" for i, t in enumerate(era))
    wrong = "".join(f'<div class="row wrong"><span class="tag">틀린 말</span><p>{E(w)}</p></div>' for w in p["틀린말"])
    qa = "".join(f'<div class="qa"><p class="q">“{E(x["q"])}”</p><p class="a">{E(x["a"])}</p></div>' for x in p["문답"])
    ev = []
    for cid in p["카드"]:
        c = cards[cid]
        ev.append(f"""<details class="glass"><summary><span><span class="t">{E(c["이름"])}</span>
<span class="grade">{E(c["종류"])} · 출처 {best_grade(c)}</span></span>{sig(c["신호"])}</summary>
<div class="body">{facts_html(c)}<p class="gist">{E(c["요지"])}</p>{sources_html(c)}{counter_html(c)}
<p class="more"><a href="/card/{E(cid)}/">카드 한 장으로 보기</a></p></div></details>""")
    checked = p["확인"] or "출처 원문 대조 전"
    status = '<p class="note">이 단락은 0판 견본입니다. 출처 원문 대조가 끝나면 신호가 바뀔 수 있습니다.</p>' if p["상태"] == "견본" else ""
    issue = f'{REPO}/issues/new?template=error-report.yml&title={E("[오류] " + p["범위"])}'
    body = f"""<p class="ref">{E(p["범위"])}</p>
<h1>{E(p["제목"])}</h1>
<p class="answer">{answer}</p>
{status}
<section><h2>그 시대 눈으로 보면</h2><div class="glass card">{era_html}</div></section>
<section><h2>강단에서 쓰기</h2><div class="glass card"><p class="quote">{E(p["강단"])}</p></div></section>
<section><h2>이렇게 말하면 틀린다</h2><div class="glass card">{wrong}
<div class="row right"><span class="tag">바른 말</span><p>{E(p["바른말"])}</p></div>
{f'<p class="tone">{E(p["말투"])}</p>' if p.get("말투") else ""}</div></section>
<section><h2>교인이 물으면</h2><div class="glass card">{qa}</div></section>
<section><h2>근거</h2>{"".join(ev)}{legend()}
<div class="verdict"><b>자료실은 이렇게 본다</b>{E(p["자료실견해"])}</div></section>
<div class="audit">작성 {E(p["작성"])} · 마지막 확인 {E(checked)}<br>
<a href="{REPO}/blob/main/data/passages/{E(p["book"])}/{E(p["id"].split("-", 1)[1])}.json">이 단락 데이터</a> ·
<a href="{REPO}/commits/main/data/passages/{E(p["book"])}">고친 기록</a><br>
<a class="report" href="{issue}">틀린 곳 알려 주기</a></div>"""
    path = f"/{p['book']}/{p['id'].split('-', 1)[1]}/"
    write(path, page(f"{bookname} {p['범위'].split(' ', 1)[1]} {p['제목']} · 말씀자료실", p["한줄답"], body, path))
    return path


def build_card(c, used_in):
    links = "".join(f'<li><a href="{u}">{E(t)}</a></li>' for u, t in used_in) or "<li>아직 없음</li>"
    refs = " · ".join(E(r) for r in c["구절"])
    body = f"""<p class="ref">{E(c["종류"])} · {refs}</p>
<h1>{E(c["이름"])}</h1>
<p class="sigline">{sig(c["신호"])}</p>
<section><div class="glass card"><p class="gist big">{E(c["요지"])}</p></div></section>
<section><h2>사실</h2><div class="glass card body-solo">{facts_html(c)}</div></section>
<section><h2>출처</h2><div class="glass card body-solo">{sources_html(c)}{counter_html(c)}</div></section>
<section><h2>설교에서</h2><div class="glass card"><p>{E(c["설교거리"])}</p></div></section>
<section><h2>이 카드를 쓴 단락</h2><ul class="list">{links}</ul></section>
{legend()}
<div class="audit">마지막 확인 {E(c["확인일"] or "출처 원문 대조 전")} ·
<a href="{REPO}/blob/main/data/cards/{E(c["id"])}.json">카드 데이터</a><br>
<a class="report" href="{REPO}/issues/new?template=error-report.yml&title={E("[오류] " + c["이름"])}">틀린 곳 알려 주기</a></div>"""
    path = f"/card/{c['id']}/"
    write(path, page(f"{c['이름']} · 말씀자료실", c["요지"], body, path))
    return path


def build_book(b, ps):
    rows = "".join(f'<li><a href="/{b["slug"]}/{p["id"].split("-", 1)[1]}/"><span class="r">{E(p["범위"])}</span>'
                   f'<b>{E(p["제목"])}</b><span class="s">{E(p["한줄답"])}</span></a></li>' for p in ps)
    body = f'<h1 class="bookh">{E(b["이름"])}</h1><p class="ref">{b["장"]}장 · 설교 단락 {len(ps)}개</p><ul class="plist">{rows}</ul>'
    path = f"/{b['slug']}/"
    write(path, page(f"{b['이름']} · 말씀자료실", f"{b['이름']} 설교 단락별 고고학·배경 자료", body, path))
    return path


def build_home(books, by_book, ncards):
    def grid(ot):
        cells = []
        for b in books:
            if b["구약"] != ot:
                continue
            if by_book.get(b["slug"]):
                cells.append(f'<a class="bk on" href="/{b["slug"]}/">{E(b["이름"])}</a>')
            else:
                cells.append(f'<span class="bk">{E(b["이름"])}</span>')
        return "".join(cells)
    nps = sum(len(v) for v in by_book.values())
    body = f"""<h1 class="home">설교 단락 하나를<br>한 장으로.</h1>
<p class="lead">고고학·역사·지리 자료를 출처와 확신도까지 달아 둔 목회자·신학생용 자료실입니다. 지금 단락 {nps}개, 근거 카드 {ncards}장.</p>
<input id="q" class="search" type="search" placeholder="구절·유물·지명 찾기 (예: 창 24, 낙타)" autocomplete="off">
<ul id="hits" class="plist"></ul>
<section><h2>구약</h2><div class="grid">{grid(True)}</div></section>
<section><h2>신약</h2><div class="grid">{grid(False)}</div></section>
<section><h2>신호 읽는 법</h2>{legend()}<p class="note">확실은 직접 다룬 1차 출처가 있을 때, 논쟁은 학자들이 갈릴 때입니다. 논쟁은 틀렸다는 뜻이 아닙니다.</p></section>
<script>
let D=null;const q=document.getElementById('q'),h=document.getElementById('hits');
q.addEventListener('input',async()=>{{if(!D)D=await (await fetch('/search.json')).json();const t=q.value.trim().toLowerCase();
h.innerHTML='';if(!t)return;D.filter(x=>x.k.toLowerCase().includes(t)).slice(0,20).forEach(x=>{{const li=document.createElement('li');
const a=document.createElement('a');a.href=x.u;a.textContent=x.t;li.appendChild(a);h.appendChild(li);}});}});
</script>"""
    write("/", page("말씀자료실 — 설교 단락별 고고학·배경 자료", "설교 단락 하나를 한 장으로. 출처와 확신도를 단 성경 고고학·배경 자료실.", body, "/"))


def main():
    books, cards, passages = load()
    # 장·절 차례로 (id "gen-11-27-12-5" → (11, 27)). 글자 차례면 1·11·24·3 순이 된다.
    passages.sort(key=lambda p: (p["book"], *[int(x) for x in p["id"].split("-")[1:3]]))
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    bslug = {b["slug"]: b for b in books}
    by_book, used, urls, search = {}, {}, ["/"], []
    for p in passages:
        by_book.setdefault(p["book"], []).append(p)
        u = build_passage(p, cards, bslug[p["book"]]["이름"])
        urls.append(u)
        search.append({"t": f'{p["범위"]} {p["제목"]}', "u": u, "k": f'{p["범위"]} {p["제목"]} {p["한줄답"]} {bslug[p["book"]]["이름"]}'})
        for cid in p["카드"]:
            used.setdefault(cid, []).append((u, f'{p["범위"]} {p["제목"]}'))
    for b in books:
        if by_book.get(b["slug"]):
            urls.append(build_book(b, by_book[b["slug"]]))
    for c in cards.values():
        u = build_card(c, used.get(c["id"], []))
        urls.append(u)
        search.append({"t": f'{c["이름"]} ({c["종류"]})', "u": u, "k": f'{c["이름"]} {c["종류"]} {" ".join(c["구절"])} {c["어디"] or ""}'})
    build_home(books, by_book, len(cards))
    (OUT / "search.json").write_text(json.dumps(search, ensure_ascii=False), encoding="utf-8")
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "".join(f"<url><loc>{BASE}{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    write("/404.html", page("찾는 쪽이 없습니다 · 말씀자료실", "없는 주소", '<h1>찾는 쪽이 없습니다</h1><p><a href="/">처음으로</a></p>', "/404.html"))
    print(f"지음 → {OUT}: 단락 {len(passages)} · 카드 {len(cards)} · 주소 {len(urls)}")


if __name__ == "__main__":
    main()
