import json
import subprocess
from pathlib import Path

import collect_contrib as cc

IDS = {"self": ["me@x.com"], "shared_default": ["mac@local"]}


def mkrepo(root: Path, name: str, commits) -> Path:
    r = root / name
    r.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    for i, (email, d, subj) in enumerate(commits):
        (r / f"f{i}.py").write_text("a\nb\n")
        subprocess.run(["git", "-C", str(r), "add", "."], check=True)
        env = {"GIT_AUTHOR_NAME": "n", "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_NAME": "n",
               "GIT_COMMITTER_EMAIL": email, "GIT_AUTHOR_DATE": f"{d}T10:00:00",
               "GIT_COMMITTER_DATE": f"{d}T10:00:00", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"}
        subprocess.run(["git", "-C", str(r), "commit", "-q", "-m", subj], check=True, env=env)
    return r


def cmap(projects):
    return {"identities": IDS, "projects": projects}


def proj(key, repos, period=("2026-01-01", "2026-12-31"), kw=()):
    return {"key": key, "title": key, "period": list(period), "repos": repos, "doc_keywords": list(kw)}


def test_counts_self_shared_other_and_share(tmp_path):
    mkrepo(tmp_path, "a", [("me@x.com", "2026-03-01", "feat: one"), ("mac@local", "2026-03-02", "fix: two"),
                          ("you@x.com", "2026-03-03", "feat: three"), ("me@x.com", "2026-04-01", "test: four")])
    res = cc.collect(cmap([proj("p", [{"path": "a"}])]), [], tmp_path)
    c = res["projects"][0]["commits"]
    assert (c["total"], c["self"], c["shared_default"]) == (4, 2, 1)
    assert c["share"] == 75.0 and c["share_self_only"] == 50.0
    assert c["months"] == {"2026-03": 2, "2026-04": 1}
    assert c["types"] == {"feat": 1, "fix": 1, "test": 1}
    assert c["added"] == 6  # 커밋마다 2줄 파일 하나


def test_same_commit_in_two_clones_counted_once(tmp_path):
    a = mkrepo(tmp_path, "a", [("me@x.com", "2026-03-01", "feat: one")])
    subprocess.run(["git", "clone", "-q", str(a), str(tmp_path / "b")], check=True)
    res = cc.collect(cmap([proj("p", [{"path": "a"}, {"path": "b"}])]), [], tmp_path)
    assert res["projects"][0]["commits"]["total"] == 1


def test_rewritten_copy_in_other_repo_deduped_but_same_repo_duplicates_kept(tmp_path):
    mkrepo(tmp_path, "a", [("me@x.com", "2026-03-01", "docs: x"), ("me@x.com", "2026-03-01", "docs: x")])
    mkrepo(tmp_path, "b", [("me@x.com", "2026-03-01", "docs: x")])
    res = cc.collect(cmap([proj("p", [{"path": "a"}, {"path": "b"}])]), [], tmp_path)
    assert res["projects"][0]["commits"]["total"] == 2


def test_date_split_assigns_commit_to_one_project(tmp_path):
    mkrepo(tmp_path, "a", [("me@x.com", "2026-03-01", "feat: early"), ("me@x.com", "2026-08-01", "feat: late")])
    m = cmap([proj("early", [{"path": "a", "until": "2026-06-30"}]),
              proj("late", [{"path": "a", "since": "2026-07-01"}])])
    res = {p["key"]: p for p in cc.collect(m, [], tmp_path)["projects"]}
    assert res["early"]["commits"]["total"] == 1 and res["late"]["commits"]["total"] == 1


def test_missing_repo_and_empty_project(tmp_path):
    res = cc.collect(cmap([proj("p", [{"path": "nope"}]), proj("q", [])]), [], tmp_path)
    assert res["projects"][0]["commits"]["total"] == 0
    assert res["projects"][0]["commits"]["share"] is None


def test_doc_assignment_needs_keyword_and_period():
    ps = [proj("old", [], ("2024-01-01", "2024-12-31"), ["GraphRAG"]),
          proj("new", [], ("2026-01-01", "2026-12-31"), ["GraphRAG", "AGE"])]
    assert cc.assign_doc({"title": "[GraphRAG] 설계", "created": "2026-05-01"}, ps) == "new"
    assert cc.assign_doc({"title": "[GraphRAG] 메모", "created": "2023-01-01"}, ps) is None  # 기간 밖
    assert cc.assign_doc({"title": "[AgenticRAG] 구조", "created": "2026-05-01"}, ps) is None  # 대소문자 구분
    assert cc.assign_doc({"title": "회의", "created": "2026-05-01"}, ps) is None


def test_docs_attached_and_unassigned_listed(tmp_path):
    docs = [{"title": "[GraphRAG] A", "created": "2026-02-01"}, {"title": "기타", "created": "2026-02-02"}]
    res = cc.collect(cmap([proj("p", [], kw=["GraphRAG"])]), docs, tmp_path)
    assert len(res["projects"][0]["docs"]) == 1 and len(res["docs_unassigned"]) == 1
    assert res["docs_total"] == 2


def test_main_writes_json(tmp_path):
    mkrepo(tmp_path, "a", [("me@x.com", "2026-03-01", "feat: one")])
    m = tmp_path / "m.json"
    m.write_text(json.dumps(cmap([proj("p", [{"path": "a"}])])))
    out = tmp_path / "o.json"
    assert cc.main(["x", str(m), "-", str(out), "--home", str(tmp_path)]) == 0
    assert json.loads(out.read_text())["projects"][0]["commits"]["self"] == 1


def test_clean_docs_strips_control_chars_and_dedupes_copies():
    docs = [{"id": "2", "title": "[A] 문서", "created": "2026-02-02"},
            {"id": "1", "title": "[A]\n문서\x08", "created": "2026-02-01"},
            {"id": "3", "title": "다른 문서", "created": "2026-02-03"}]
    out, dup = cc.clean_docs(docs)
    assert dup == 1 and [d["id"] for d in out] == ["1", "3"] and out[0]["title"] == "[A] 문서"


def test_data_files_excluded_from_line_counts(tmp_path):
    r = mkrepo(tmp_path, "a", [("me@x.com", "2026-03-01", "feat: one")])
    (r / "big.json").write_text("x\n" * 100)
    (r / "code.py").write_text("y\n" * 3)
    subprocess.run(["git", "-C", str(r), "add", "."], check=True)
    subprocess.run(["git", "-C", str(r), "-c", "user.email=me@x.com", "-c", "user.name=n",
                    "commit", "-q", "-m", "feat: data"], check=True)
    res = cc.collect(cmap([proj("p", [{"path": "a"}])]), [], tmp_path)
    assert res["projects"][0]["commits"]["added"] == 2 + 3
