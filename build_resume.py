#!/usr/bin/env python3
"""이력서 HTML 생성기.

사실 묶음(resume.json)만 읽어 A4 이력서 HTML 을 만든다. 수치는 JSON 에만 둔다.
사용: python3 build_resume.py <resume.json> <out.html>
같은 폴더에 contrib.json 이 있으면 역할 줄에 본인 커밋, 작성 문서 수를 붙인다.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

# 이력서에 쓰지 않을 문자, 낱말. resume.json 의 "banned" 배열로 정한다 (없으면 검사하지 않음)
DEFAULT_BANNED: list[str] = []

CSS = """
:root{color-scheme:light;--ink:#1f2328;--sub:#59636e;--line:#d8dee4;--accent:#1f6feb;--soft:#f6f8fa;--team:#8250df}
*{box-sizing:border-box}
html,body{margin:0;background:#eef1f4;color:var(--ink)}
body{font:14px/1.6 "Pretendard","Apple SD Gothic Neo","Noto Sans KR",system-ui,sans-serif}
.sheet{max-width:210mm;margin:24px auto;background:#fff;padding:18mm 16mm;box-shadow:0 1px 4px rgba(0,0,0,.08)}
header{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;border-bottom:2px solid var(--ink);padding-bottom:10px}
h1{font-size:28px;margin:0;letter-spacing:-.5px}
.title{color:var(--accent);font-weight:600;margin-top:2px}
.contacts{list-style:none;margin:0;padding:0;text-align:right;font-size:12.5px;color:var(--sub)}
.contacts a{color:inherit;text-decoration:none}
.headline{font-size:15.5px;font-weight:600;margin:14px 0 6px}
.summary{margin:0;padding-left:18px;color:#333}
.summary li{margin:2px 0}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:14px 0 4px}
.kpi{border:1px solid var(--line);border-radius:8px;padding:8px 10px;background:var(--soft)}
.kpi b{display:block;font-size:22px;color:var(--accent);line-height:1.2}
.kpi span{display:block;font-size:12px;font-weight:600}
.kpi small{display:block;font-size:11px;color:var(--sub)}
h2{font-size:15px;text-transform:none;margin:22px 0 8px;padding-bottom:4px;border-bottom:1px solid var(--line);color:var(--ink)}
.skills{display:grid;grid-template-columns:110px 1fr;gap:4px 12px;font-size:13px}
.skills dt{font-weight:600;color:var(--sub)}
.skills dd{margin:0}
.chip{display:inline-block;border:1px solid var(--line);border-radius:4px;padding:0 6px;margin:1px 3px 1px 0;font-size:12px;background:#fff}
.company{display:flex;justify-content:space-between;align-items:baseline}
.company b{font-size:16px}
.company .meta{color:var(--sub);font-size:12.5px}
.proj{display:grid;grid-template-columns:96px 1fr;gap:12px;padding:10px 0;border-top:1px dashed var(--line);break-inside:avoid}
.proj:first-of-type{border-top:0}
.period{font-size:12px;color:var(--sub);padding-top:2px}
.proj h3{margin:0;font-size:14.5px}
.proj .desc{margin:2px 0 4px;color:var(--sub);font-size:12.5px}
.proj ul{margin:0;padding-left:16px}
.proj li{margin:2px 0}
.proj strong{color:var(--accent)}
.team{display:inline-block;font-size:10.5px;color:var(--team);border:1px solid var(--team);border-radius:3px;padding:0 4px;margin-left:4px;vertical-align:1px}
.tech{margin-top:4px}
.rows{list-style:none;margin:0;padding:0}
.rows li{display:grid;grid-template-columns:96px 1fr;gap:12px;padding:4px 0}
.rows a{color:var(--ink)}
.rows strong{color:var(--accent)}
footer{margin-top:20px;font-size:11px;color:#8c959f;text-align:right}
.role{margin:0 0 4px;font-size:12.5px}
.role b{color:var(--ink)}\n.role .ev{color:var(--sub)}
.dive{border:1px solid var(--line);border-radius:8px;padding:12px 14px;margin:10px 0;break-inside:avoid}
.dive h3{margin:0;font-size:14.5px;display:flex;justify-content:space-between;gap:8px}
.dive h3 small{font-weight:400;color:var(--sub);font-size:12px}
.dive .cols{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:8px}
.dive h4{margin:0 0 4px;font-size:12px;color:var(--sub)}
.dive ul,.dive ol{margin:0;padding-left:16px;font-size:13px}
.bars{margin-top:10px;display:grid;gap:6px}
.bar{display:grid;grid-template-columns:170px 1fr;gap:10px;align-items:center;font-size:12px}
.bar .track{display:grid;gap:2px}
.bar i{display:block;height:14px;border-radius:3px;font-style:normal;font-size:11px;line-height:14px;padding-left:4px;white-space:nowrap;min-width:fit-content}
.bar .b{background:#d0d7de;color:#24292f}
.bar .a{background:var(--accent);color:#fff;font-weight:600}
.dive .note{margin:8px 0 0;font-size:11.5px;color:var(--sub)}
.docs{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:8px}
@page{size:A4;margin:12mm}
@media print{html,body{background:#fff;font-size:12px;line-height:1.45}.proj{padding:6px 0}h2{margin:14px 0 6px}.kpi b{font-size:18px}.sheet{margin:0;padding:0;box-shadow:none;max-width:none}footer{display:none}}
"""


def inline(s: str) -> str:
    """텍스트를 이스케이프하고 **강조** 를 <strong> 으로 바꾼다."""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(s))


def link(title: str, href: str | None) -> str:
    t = html.escape(title)
    return f'<a href="{html.escape(href)}">{t}</a>' if href else t


def chips(items) -> str:
    return "".join(f'<span class="chip">{html.escape(i)}</span>' for i in items)


def bar(m: dict) -> str:
    """전후 비교 막대. 폭은 데이터에서 계산한다."""
    top = m.get("max") or max(m["before"], m["after"]) or 1
    wb = max(m["before"] / top * 100, 0)
    wa = max(m["after"] / top * 100, 0)
    return (f'<div class="bar"><span>{html.escape(m["label"])}</span><div class="track">'
            f'<i class="b" style="width:{wb:.1f}%">전 {html.escape(m["before_label"])}</i>'
            f'<i class="a" style="width:{wa:.1f}%">후 {html.escape(m["after_label"])}</i></div></div>')


def dive(dv: dict) -> str:
    prob = "".join(f"<li>{inline(x)}</li>" for x in dv["problem"])
    appr = "".join(f"<li>{inline(x)}</li>" for x in dv["approach"])
    note = f'<p class="note">{inline(dv["note"])}</p>' if dv.get("note") else ""
    return (f'<section class="dive"><h3>{html.escape(dv["title"])}<small>{html.escape(dv["period"])}, {html.escape(dv["tag"])}</small></h3>'
            f'<div class="cols"><div><h4>문제</h4><ul>{prob}</ul></div><div><h4>접근</h4><ol>{appr}</ol></div></div>'
            f'<div class="bars">{"".join(bar(m) for m in dv["metrics"])}</div>{note}</section>')


def evidence(pr: dict, contrib: dict | None) -> str:
    """기여 근거(contrib.json)의 본인 커밋, 작성 문서 수를 역할 줄 끝에 붙인다."""
    if not contrib:
        return ""
    p = next((x for x in contrib["projects"] if x["title"] == pr["title"]), None)
    if not p:
        return ""
    c = p["commits"]
    parts = []
    if c["total"]:
        parts.append(f'본인 커밋 {c["self"] + c["shared_default"]:,}건')
    if p["docs"]:
        parts.append(f'작성 문서 {len(p["docs"]):,}건')
    return f' <span class="ev">({", ".join(parts)})</span>' if parts else ""


def render(d: dict, contrib: dict | None = None) -> str:
    p = d["profile"]
    out = []
    contacts = "".join(
        f'<li>{html.escape(c["label"])} {link(c["value"], c.get("href"))}</li>' for c in p["contacts"]
    )
    out.append(
        f'<header><div><h1>{html.escape(p["name"])}</h1><div class="title">{html.escape(p["title"])}</div></div>'
        f'<ul class="contacts">{contacts}</ul></header>'
    )
    out.append(f'<p class="headline">{inline(p["headline"])}</p>')
    out.append('<ul class="summary">' + "".join(f"<li>{inline(s)}</li>" for s in d["summary"]) + "</ul>")
    out.append(
        '<div class="kpis">'
        + "".join(
            f'<div class="kpi"><b>{html.escape(k["value"])}</b><span>{html.escape(k["label"])}</span>'
            f'<small>{html.escape(k["detail"])}</small></div>'
            for k in d["highlights"]
        )
        + "</div>"
    )

    out.append("<h2>기술</h2><dl class=\"skills\">")
    for g in d["skills"]:
        out.append(f'<dt>{html.escape(g["group"])}</dt><dd>{chips(g["items"])}</dd>')
    out.append("</dl>")

    c = d["company"]
    out.append("<h2>경력</h2>")
    out.append(
        f'<div class="company"><b>{html.escape(c["name"])}</b>'
        f'<span class="meta">{html.escape(c["team"])}, {html.escape(c["role"])}, {html.escape(c["period"])}</span></div>'
    )
    for pr in d["projects"]:
        lis = "".join(
            f'<li>{inline(b["text"])}{"<span class=team>팀 성과</span>" if b.get("team") else ""}</li>'
            for b in pr["bullets"]
        )
        out.append(
            f'<section class="proj"><div class="period">{html.escape(pr["period"])}</div><div>'
            f'<h3>{html.escape(pr["title"])}</h3><p class="desc">{inline(pr["summary"])}</p>'
            + (f'<p class="role"><b>역할</b> {inline(pr["role"])}{evidence(pr, contrib)}</p>' if pr.get("role") else "")
            + f'<ul>{lis}</ul><div class="tech">{chips(pr["tech"])}</div></div></section>'
        )

    if d.get("deep_dives"):
        out.append("<h2>대표 프로젝트 상세</h2>")
        for dv in d["deep_dives"]:
            out.append(dive(dv))

    if d.get("talks") or d.get("docs") or d.get("team_contrib"):
        out.append(f'<h2>발표, 문서화, 팀 기여 <small style="font-weight:400;color:var(--sub);font-size:12px">{html.escape(d.get("docs_as_of", ""))}</small></h2>')
        if d.get("docs"):
            out.append('<div class="docs">' + "".join(
                f'<div class="kpi"><b>{html.escape(x["value"])}</b><span>{html.escape(x["label"])}</span>'
                + (f'<small>{html.escape(x["detail"])}</small>' if x.get("detail") else "") + "</div>"
                for x in d["docs"]) + "</div>")
        if d.get("talks"):
            out.append('<ul class="rows">' + "".join(
                f'<li><span class="period">{html.escape(t["period"])}</span><span><b>{html.escape(t["title"])}</b>, {html.escape(t["venue"])}</span></li>'
                for t in d["talks"]) + "</ul>")
        if d.get("team_contrib"):
            out.append('<ul class="summary" style="margin-top:6px">' + "".join(f"<li>{inline(x)}</li>" for x in d["team_contrib"]) + "</ul>")

    def rows(title, items, fmt):
        if not items:
            return
        out.append(f"<h2>{title}</h2><ul class=\"rows\">" + "".join(fmt(i) for i in items) + "</ul>")

    rows("특허", d.get("patents"), lambda i: f'<li><span class="period">{html.escape(i["period"])}</span>'
         f'<span>{html.escape(i["title"])} <span class="chip">{html.escape(i["status"])}</span></span></li>')
    rows("오픈소스", d.get("opensource"), lambda i: f'<li><span class="period">{html.escape(i["period"])}</span>'
         f'<span><b>{link(i["title"], i.get("href"))}</b>: {inline(i["text"])}</span></li>')
    rows("개인 프로젝트", d.get("side"), lambda i: f'<li><span class="period"></span>'
         f'<span><b>{link(i["title"], i.get("href"))}</b>: {inline(i["text"])}</span></li>')
    rows("논문", d.get("publications"), lambda i: f'<li><span class="period">{html.escape(i["venue"])}</span>'
         f'<span>{html.escape(i["title"])}</span></li>')
    rows("학력", d.get("education"), lambda i: f'<li><span class="period">{html.escape(i["period"])}</span>'
         f'<span>{html.escape(i["school"])}, {html.escape(i["major"])}</span></li>')

    out.append(f'<footer>{html.escape(d["as_of"])} 기준. resume.json 에서 생성, 손으로 고치지 말 것: '
               f'build_resume.py</footer>')

    return (
        '<!doctype html>\n<html lang="ko"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{html.escape(p["name"])} 이력서</title><style>{CSS}</style></head>'
        f'<body><main class="sheet">{"".join(out)}</main></body></html>\n'
    )


def check(d: dict, doc: str) -> list[str]:
    """게시 전 검사. 문제 목록을 돌려준다(비어 있으면 통과)."""
    errs = []
    visible = re.sub(r"<style>.*?</style>|<[^>]+>", " ", doc, flags=re.S)
    for w in d.get("banned", DEFAULT_BANNED):
        if w in visible:
            errs.append(f"금지 문자, 낱말: {w}")
    for pr in d["projects"]:
        if not any(re.search(r"\*\*[^*]*\d[^*]*\*\*", b["text"]) for b in pr["bullets"]):
            errs.append(f"수치 강조가 없는 프로젝트: {pr['title']}")
    for k in d["highlights"]:
        if k["value"] not in json.dumps(d["projects"], ensure_ascii=False):
            errs.append(f"핵심 수치가 프로젝트 본문에 없음: {k['value']}")
    proj_text = json.dumps(d["projects"], ensure_ascii=False)
    for dv in d.get("deep_dives", []):
        for m in dv["metrics"]:
            for k in ("before_label", "after_label"):
                if m[k] not in proj_text:
                    errs.append(f"상세 수치가 프로젝트 본문에 없음: {dv['title']} {m[k]}")
    return errs


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    d = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    cpath = Path(argv[1]).with_name("contrib.json")
    contrib = json.loads(cpath.read_text(encoding="utf-8")) if cpath.exists() else None
    doc = render(d, contrib)
    errs = check(d, doc)
    if errs:
        print("검사 실패:\n  " + "\n  ".join(errs), file=sys.stderr)
        return 1
    Path(argv[2]).write_text(doc, encoding="utf-8")
    print(f"생성: {argv[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
