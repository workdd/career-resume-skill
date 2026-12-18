#!/usr/bin/env python3
"""기여 근거 수집기: 로컬 git 커밋과 Confluence 작성 문서 목록을 프로젝트별로 집계한다.

사용: python3 collect_contrib.py <contrib_map.json> <confluence_docs.json|-> <out contrib.json> [--home DIR]
- 같은 커밋이 여러 클론, 워크트리에 있어도 해시로 한 번만 센다
- 히스토리를 다시 쓴 다른 저장소의 사본은 (날짜, 작성자 이메일, 제목)이 같으면 같은 커밋으로 본다
- 한 커밋은 contrib_map 의 프로젝트 순서상 먼저 맞는 프로젝트 하나에만 들어간다
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

SEP = "\x1f"
# 줄 수에서 빼는 데이터, 생성물 확장자 (적재 데이터, 생성된 HTML 이 줄 수를 부풀린다)
DATA_EXT = (".json", ".jsonl", ".csv", ".tsv", ".html", ".svg", ".lock", ".ipynb", ".ttl", ".xml", ".txt", ".sql", ".log")
TYPE_RE = re.compile(r"^(feat|fix|test|docs|refactor|chore|style|perf|ci|build)(\([^)]*\))?!?:", re.I)


def git_commits(repo: Path) -> list[dict]:
    """저장소의 모든 브랜치 커밋(머지 제외)과 추가, 삭제 줄 수."""
    if not (repo / ".git").exists():
        return []
    out = subprocess.run(
        ["git", "-C", str(repo), "log", "--all", "--no-merges", "--numstat",
         f"--format=@@{SEP}%H{SEP}%ae{SEP}%an{SEP}%as{SEP}%s"],
        capture_output=True, text=True, check=True).stdout
    commits, cur = [], None
    for line in out.splitlines():
        if line.startswith("@@" + SEP):
            _, h, ae, an, d, s = line.split(SEP, 5)
            cur = {"hash": h, "email": ae.lower(), "name": an, "date": d, "subject": s, "add": 0, "del": 0}
            commits.append(cur)
        elif line.strip() and cur is not None:
            a, dl, *rest = line.split("\t")
            if rest and rest[-1].rstrip('"}').lower().endswith(DATA_EXT):
                continue
            cur["add"] += int(a) if a.isdigit() else 0
            cur["del"] += int(dl) if dl.isdigit() else 0
    return commits


def kind_of(email: str, ids: dict) -> str:
    if email in {e.lower() for e in ids["self"]}:
        return "self"
    if email in {e.lower() for e in ids.get("shared_default", [])}:
        return "shared_default"
    return "other"


def commit_type(subject: str) -> str:
    m = TYPE_RE.match(subject)
    return m.group(1).lower() if m else "other"


def in_range(d: str, since: str | None, until: str | None) -> bool:
    return (since is None or d >= since) and (until is None or d <= until)


def assign_doc(doc: dict, projects: list[dict]) -> str | None:
    """제목에 키워드가 있고(대소문자 구분) 작성일이 기간 안인 첫 프로젝트. 없으면 미분류."""
    for p in projects:
        s, e = p["period"]
        if s <= doc["created"] <= e and any(k in doc["title"] for k in p.get("doc_keywords", [])):
            return p["key"]
    return None


def clean_docs(docs: list[dict]) -> tuple[list[dict], int]:
    """제목의 제어 문자와 줄바꿈을 지우고, 다른 공간에 복사된 같은 제목 문서는 먼저 만든 것만 남긴다."""
    out, seen = [], set()
    for d in sorted(docs, key=lambda x: (x["created"], str(x.get("id", "")))):
        t = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f]", " ", d["title"])).strip()
        if t in seen:
            continue
        seen.add(t)
        out.append({**d, "title": t})
    return out, len(docs) - len(out)


def collect(cmap: dict, docs: list[dict], home: Path) -> dict:
    ids = cmap["identities"]
    docs, dup_docs = clean_docs(docs)
    seen_hash: set[str] = set()
    seen_key: dict[tuple, str] = {}  # (날짜, 이메일, 제목) -> 처음 본 저장소
    per = {p["key"]: [] for p in cmap["projects"]}
    cache: dict[str, list[dict]] = {}
    for p in cmap["projects"]:
        for r in p["repos"]:
            path = r["path"]
            if path not in cache:
                cache[path] = git_commits(home / path)
            for c in cache[path]:
                if not in_range(c["date"], r.get("since"), r.get("until")):
                    continue
                key = (c["date"], c["email"], c["subject"])
                # 다른 저장소에 같은 커밋이 다시 쓰인 사본만 건너뛴다. 같은 저장소 안의 동명 커밋은 센다
                if c["hash"] in seen_hash or seen_key.get(key, path) != path:
                    continue
                seen_hash.add(c["hash"])
                seen_key.setdefault(key, path)
                per[p["key"]].append({**c, "repo": path, "kind": kind_of(c["email"], ids)})

    doc_per: dict[str, list[dict]] = {p["key"]: [] for p in cmap["projects"]}
    unassigned = []
    for d in docs:
        k = assign_doc(d, cmap["projects"])
        (doc_per[k] if k else unassigned).append(d)

    projects = []
    for p in cmap["projects"]:
        cs = per[p["key"]]
        mine = [c for c in cs if c["kind"] == "self"]
        shared = [c for c in cs if c["kind"] == "shared_default"]
        own = mine + shared
        total = len(cs)
        repos = []
        for r in dict.fromkeys(x["path"] for x in p["repos"]):
            rc = [c for c in cs if c["repo"] == r]
            if rc:
                repos.append({"path": r, "total": len(rc),
                              "self": sum(c["kind"] == "self" for c in rc),
                              "shared_default": sum(c["kind"] == "shared_default" for c in rc)})
        months = Counter(c["date"][:7] for c in own)
        types = Counter(commit_type(c["subject"]) for c in own)
        feats = sorted((c for c in own if commit_type(c["subject"]) == "feat"),
                       key=lambda c: c["add"] + c["del"], reverse=True)[:8]
        projects.append({
            "key": p["key"], "title": p["title"], "in_resume": p.get("in_resume", False),
            "period": p["period"],
            "commits": {"total": total, "self": len(mine), "shared_default": len(shared),
                        "share": round(len(own) / total * 100, 1) if total else None,
                        "share_self_only": round(len(mine) / total * 100, 1) if total else None,
                        "added": sum(c["add"] for c in own), "deleted": sum(c["del"] for c in own),
                        "first": min((c["date"] for c in own), default=None),
                        "last": max((c["date"] for c in own), default=None),
                        "months": dict(sorted(months.items())),
                        "types": dict(types.most_common()),
                        "authors": len({c["email"] for c in cs})},
            "repos": repos,
            "top_feats": [{"date": c["date"], "subject": c["subject"], "lines": c["add"] + c["del"],
                           "repo": c["repo"]} for c in feats],
            "docs": sorted(doc_per[p["key"]], key=lambda d: d["created"]),
        })
    return {"as_of": date.today().isoformat(), "identities": ids, "projects": projects,
            "docs_total": len(docs), "docs_duplicates": dup_docs, "docs_unassigned": sorted(unassigned, key=lambda d: d["created"])}


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        print(__doc__)
        return 2
    home = Path(argv[argv.index("--home") + 1]) if "--home" in argv else Path.home()
    cmap = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    docs = [] if argv[2] == "-" else json.loads(Path(argv[2]).read_text(encoding="utf-8"))
    res = collect(cmap, docs, home)
    Path(argv[3]).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    for p in res["projects"]:
        c = p["commits"]
        print(f'{p["key"]:13} 커밋 {c["self"]}+{c["shared_default"]}/{c["total"]} ({c["share"]}%) 문서 {len(p["docs"])}')
    print(f'문서 전체 {res["docs_total"]}, 미분류 {len(res["docs_unassigned"])}')
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
