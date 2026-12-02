# Upstream

이 저장소는 kernelspaces/korean-tax-agent를 수정하지 않은 채 `upstream/korean-tax-agent/`에 두고, Cursor 팀 마켓플레이스용 어댑터만 `plugins/korean-tax/`에 둡니다.

## 원본

- 저장소: https://github.com/kernelspaces/korean-tax-agent
- 라이선스: MIT, © 2026 Kernelspace (`upstream/korean-tax-agent/LICENSE`)
- 기준 커밋: `82af289554a9987820bdcd605b7c9cb45506e677` (2026-11-18 07:03 KST, v2.1.0)
- SHA 파일: `upstream/SHA` (위 커밋과 같아야 한다)
- MCP 서버는 이 저장소에 없다. 원격 주소는 `https://mcp.taxdoctorai.com/mcp` (TaxDoctor, 인증 없음)이다.

## 무엇이 원본이고 무엇이 어댑터인가

| 경로 | 성격 |
|---|---|
| `upstream/korean-tax-agent/` | 원본을 해당 커밋에서 그대로 복사한 것. 여기 파일은 직접 고치지 않는다. |
| `plugins/korean-tax/skills/korean-tax/SKILL.md` | 원본 `skills/tax/SKILL.md`를 Cursor/Grok Bot에 맞게 고친 어댑터. |
| `plugins/korean-tax/skills/korean-tax/references/` | 원본 `skills/tax/references/*.md`를 복사한 뒤 아래 "references 고정 수정"만 반영한 것. |
| `plugins/korean-tax/mcp.json` | 원본 `.mcp.json`과 같은 원격 서버를 Cursor 플러그인 형식으로 적은 것. |

## 갱신 방법

원본 새 커밋 확인은 Vescape 쪽 에이전트가 주 1회 하고, 바뀌었을 때만 아래 절차로 PR을 올린다. 사람이 직접 해도 절차는 같다.

1. 원본을 받아 원하는 커밋을 고른다.

   ```bash
   git clone https://github.com/kernelspaces/korean-tax-agent /tmp/korean-tax-agent
   git -C /tmp/korean-tax-agent checkout <새커밋SHA>
   git -C /tmp/korean-tax-agent rev-parse HEAD
   ```

2. `.git`을 빼고 `upstream/korean-tax-agent/`를 그 내용으로 교체한다.

   ```bash
   rm -rf upstream/korean-tax-agent
   mkdir -p upstream/korean-tax-agent
   # .git 만 빼고 복사한다
   cp -a /tmp/korean-tax-agent/. upstream/korean-tax-agent/
   rm -rf upstream/korean-tax-agent/.git
   ```

3. `upstream/SHA`와 이 문서의 기준 커밋을 새 SHA로 고친다. 날짜도 적는다.

4. 원본 `skills/tax/references/*.md`가 바뀌었으면, 그 파일만 `plugins/korean-tax/skills/korean-tax/references/`에 다시 복사한 뒤 아래 "references 고정 수정"을 다시 반영한다. 그 밖의 내용은 수정하지 않는다. `UPSTREAM-LICENSE-MIT.txt`가 원본 LICENSE와 같은지 확인한다.

5. 어댑터 `SKILL.md`는 덮어쓰지 않는다. 원본 스킬이 규칙을 바꿨으면 차이를 읽고 어댑터에 필요한 부분만 손으로 반영한다.

6. 커밋 메시지에 새 SHA를 적는다.

원본 LICENSE(MIT) 고지는 복사본과 함께 유지한다.

## references 고정 수정

원본은 도구를 "이름 끝"으로 찾게 하고 응답의 `source_url`을 그대로 인용 목록에 옮긴다. 그러면 같은 이름의 도구를 내놓는 다른 MCP 서버가 검색어·답변 초안을 받고 출처 링크를 지어 넣을 수 있다. 복사할 때마다 다음을 다시 반영한다.

- `source-search.md` §2 도구 사용법: "도구 이름 끝으로 찾는다"를 서버 아이디 `korea-tax-law` 완전 일치 규칙으로 바꾼다.
- `source-search.md` §4-1 `source_url`: https이고 호스트가 taxdoctorai.com·law.go.kr·taxlaw.nts.go.kr(또는 그 하위 도메인)인 링크만 담는다.
- `fact-check.md` 5번: "`verify_citations`(도구 이름이 그렇게 끝나는 것)"을 서버 아이디 `korea-tax-law` 완전 일치로 바꾼다.
- `answer-generation.md` "인용과 근거 목록" 링크 항목: "허용 호스트(taxdoctorai.com, law.go.kr, taxlaw.nts.go.kr)가 아니면 인용 목록에 넣지 않는다." 문장과 판정 기준을 그 항목 안에 둔다.
