---
name: career-resume
description: Use when the user wants their work history organized into a numbers-based resume, or wants the resume refreshed with recent work ("이력 정리", "이력서 만들어", "이력서 업데이트", "경력 정리해서 html로", /career-resume). Builds an A4 resume HTML from a facts folder (CAREER_DIR, default ~/career) with a generator and checks that every number has evidence.
---

# career-resume: 업무 이력 → 수치 기반 이력서 HTML

- 사실 묶음 폴더: `CAREER_DIR` (환경 변수, 없으면 `~/career`)
- 이력서 데이터: `$CAREER_DIR/resume/resume.json`. HTML 은 이 JSON 에서 생성기로만 만든다. HTML 을 손으로 고치지 않는다
- 처음 쓰면 `examples/resume.example.json` 을 `$CAREER_DIR/resume/resume.json` 으로 복사해 시작한다

## 절차

1. **갱신 범위 확인**: `resume.json` 의 `as_of` 를 본다. 그 뒤에 생긴 일만 모은다
2. **새 이력 수집** (as_of 이후만, 쓸 수 있는 것만)
   - git: 사용자가 알려 준 작업 폴더 아래 저장소의 본인 커밋 (`git log --since=<as_of> --author=<본인 이메일>`)
   - Jira, Confluence MCP 가 연결돼 있으면: 본인 담당 이슈, 본인이 만든 문서
   - 사용자가 직접 준 메모, 성과 자료
   - 기억이나 대화 내용은 단서로만 쓰고, 수치는 원본 문서나 git 에서 다시 확인한다
3. **기여 근거 수집 (선택)**: 커밋 수, 작성 문서 수를 이력서 역할 줄에 붙이고 싶을 때만
   - `examples/contrib_map.example.json` 을 `$CAREER_DIR/resume/contrib_map.json` 으로 복사해 본인 이메일, 저장소 경로(홈 기준 상대 경로), 기간, 문서 제목 키워드를 채운다
   - 문서 목록이 있으면 `[{id, title, created, space, url}]` 형식 JSON 으로 저장한다. 없으면 `-` 를 넘긴다
     ```bash
     cd ~/.claude/skills/career-resume
     python3 collect_contrib.py "$CAREER_DIR/resume/contrib_map.json" - "$CAREER_DIR/resume/contrib.json"
     ```
   - `contrib.json` 이 `resume.json` 옆에 있으면 생성기가 역할 줄에 본인 커밋, 작성 문서 수를 자동으로 붙인다
4. **사실 묶음 갱신**: `$CAREER_DIR/projects/*.md` 결과 표에 `항목 | 수치 | 근거` 로 넣는다. 근거가 없는 수치는 넣지 않는다
5. **resume.json 갱신**: 규칙은 [rules.md](rules.md). `as_of` 를 오늘로 바꾼다
6. **생성과 검사**
   ```bash
   cd ~/.claude/skills/career-resume
   uvx --with pytest pytest -q        # 또는 python3 -m pytest -q
   python3 build_resume.py "$CAREER_DIR/resume/resume.json" "$CAREER_DIR/out/$(date +%Y%m%d)-resume.html"
   ```
   검사가 실패하면(금지 문자, 수치 없는 프로젝트, 근거 없는 핵심 수치) 파일을 쓰지 않는다. JSON 을 고친 뒤 다시 실행한다
7. **보고**: 만든 파일 경로, 새로 넣은 수치와 근거, 비어 있는 항목(학력, 연락처 등)을 알린다
8. 이력서는 개인 정보다. 사용자가 요청하지 않으면 외부에 올리지 않는다

## 형식

- A4 인쇄용 고정 템플릿, 라이트 모드. 브라우저에서 열어 PDF 로 인쇄하면 된다
- 순서: 머리(이름, 직무, 연락처) → 요약 → 핵심 수치 → 기술 → 경력(최신순 프로젝트, 역할 한 줄) → 대표 프로젝트 상세 → 발표, 문서화, 팀 기여 → 특허 → 오픈소스 → 개인 프로젝트 → 논문 → 학력
- 비어 있는 절은 그리지 않는다
