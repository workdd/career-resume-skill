import copy
import json
from pathlib import Path

import build_resume as br

EXAMPLE = Path(__file__).parent / "examples/resume.example.json"


def base():
    return {
        "as_of": "2026-12-09",
        "profile": {"name": "홍길동", "title": "엔지니어", "headline": "요약 한 줄",
                    "contacts": [{"label": "Email", "value": "a@b.c", "href": "mailto:a@b.c"}]},
        "summary": ["첫 줄"],
        "highlights": [{"value": "50%", "label": "속도", "detail": "p50"}],
        "skills": [{"group": "언어", "items": ["Python"]}],
        "company": {"name": "회사", "team": "팀", "role": "역할", "period": "2020 ~"},
        "projects": [{"title": "P1", "period": "2021", "summary": "설명",
                      "bullets": [{"text": "응답속도 **50%** 단축"}, {"text": "협업 개선", "team": True}],
                      "tech": ["X"]}],
        "education": [],
        "banned": ["·", "원천"],
    }


def test_render_is_standalone_light_html():
    doc = br.render(base())
    assert doc.startswith("<!doctype html>")
    assert '<html lang="ko">' in doc and '<meta charset="utf-8">' in doc and 'name="viewport"' in doc
    assert "color-scheme:light" in doc and "prefers-color-scheme" not in doc


def test_metric_is_emphasized_and_team_badge_shown():
    doc = br.render(base())
    assert "<strong>50%</strong>" in doc
    assert "팀 성과" in doc


def test_empty_sections_are_omitted():
    doc = br.render(base())
    assert "<h2>학력</h2>" not in doc and "<h2>특허</h2>" not in doc


def test_text_is_escaped():
    d = base()
    d["summary"] = ["<script>x</script>"]
    assert "<script>x" not in br.render(d)


def test_check_passes_clean_data():
    d = base()
    assert br.check(d, br.render(d)) == []


def test_check_flags_banned_char():
    d = base()
    d["summary"] = ["설계·구현"]
    assert any("·" in e for e in br.check(d, br.render(d)))


def test_check_flags_project_without_metric():
    d = base()
    d["projects"][0]["bullets"] = [{"text": "**설계** 담당"}]
    assert any("P1" in e for e in br.check(d, br.render(d)))


def test_check_flags_highlight_not_backed_by_project():
    d = base()
    d["highlights"][0]["value"] = "99%"
    assert any("99%" in e for e in br.check(d, br.render(d)))


def test_example_resume_passes_check():
    d = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    assert br.check(d, br.render(d)) == []


def test_main_writes_file(tmp_path):
    src = tmp_path / "r.json"
    src.write_text(json.dumps(base(), ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "o.html"
    assert br.main(["x", str(src), str(out)]) == 0
    assert out.read_text(encoding="utf-8").startswith("<!doctype html>")


def test_main_refuses_on_failed_check(tmp_path):
    d = copy.deepcopy(base())
    d["summary"] = ["원천 데이터"]
    src = tmp_path / "r.json"
    src.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "o.html"
    assert br.main(["x", str(src), str(out)]) == 1
    assert not out.exists()


def with_dive():
    d = base()
    d["projects"][0]["role"] = "구조 설계 담당"
    d["deep_dives"] = [{"title": "D1", "period": "2021", "tag": "팀",
                        "problem": ["느림"], "approach": ["줄임"],
                        "metrics": [{"label": "속도", "before": 100, "after": 50,
                                     "before_label": "50%", "after_label": "50%", "lower_better": True}]}]
    d["talks"] = [{"period": "2021", "title": "발표1", "venue": "사내"}]
    d["docs"] = [{"value": "10건", "label": "문서"}]
    d["team_contrib"] = ["제안"]
    return d


def test_role_line_rendered():
    assert "<b>역할</b> 구조 설계 담당" in br.render(with_dive())


def test_dive_bar_width_from_data():
    doc = br.render(with_dive())
    assert "대표 프로젝트 상세" in doc
    assert 'style="width:100.0%">전' in doc and 'style="width:50.0%">후' in doc


def test_talks_and_docs_rendered():
    doc = br.render(with_dive())
    assert "발표1" in doc and "10건" in doc and "제안" in doc


def test_check_flags_dive_metric_not_in_projects():
    d = with_dive()
    d["deep_dives"][0]["metrics"][0]["after_label"] = "77초"
    assert any("77초" in e for e in br.check(d, br.render(d)))


def test_dive_sections_omitted_when_absent():
    doc = br.render(base())
    assert "대표 프로젝트 상세" not in doc and "발표, 문서화" not in doc


def test_no_banned_check_without_list():
    d = base()
    del d["banned"]
    d["summary"] = ["설계·구현"]
    assert br.check(d, br.render(d)) == []
