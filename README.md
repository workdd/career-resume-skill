# career-resume (Claude Code 스킬)

업무 이력을 근거가 있는 수치 중심의 A4 이력서 HTML 로 만드는 Claude Code 스킬입니다.
수치가 프로젝트 본문에 근거 없이 들어가면 생성기가 파일을 쓰지 않습니다.

## 설치

```bash
git clone https://github.com/workdd/career-resume-skill ~/.claude/skills/career-resume
mkdir -p ~/career/resume ~/career/projects ~/career/out
cp ~/.claude/skills/career-resume/examples/resume.example.json ~/career/resume/resume.json
```

다른 폴더를 쓰려면 `export CAREER_DIR=/원하는/경로` 를 셸 설정에 넣습니다.

## 사용

Claude Code 에서 "이력서 만들어", "이력서 업데이트" 라고 하거나 `/career-resume` 을 입력합니다.

직접 돌릴 때:

```bash
cd ~/.claude/skills/career-resume
python3 build_resume.py ~/career/resume/resume.json ~/career/out/resume.html
```

## 파일

| 파일 | 역할 |
| --- | --- |
| `SKILL.md`, `rules.md` | Claude 가 따르는 절차와 작성 규칙 |
| `build_resume.py` | resume.json → 이력서 HTML, 게시 전 검사 |
| `collect_contrib.py` | (선택) 로컬 git 커밋, 문서 목록을 프로젝트별로 집계 |
| `examples/` | resume.json, contrib_map.json 예시 |
| `test_*.py` | `python3 -m pytest -q` 또는 `uvx --with pytest pytest -q` |

Python 3.10 이상, 표준 라이브러리만 씁니다.
