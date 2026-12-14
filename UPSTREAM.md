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
| `plugins/korean-tax/skills/korean-tax/references/` | 원본 `skills/tax/references/*.md`를 복사한 뒤 `patches/references.patch`(도구를 `korea-tax-law` 서버에만 묶고, 인용 링크 호스트를 제한하는 보안 수정)만 덧댄 것. |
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

4. 원본 `skills/tax/references/*.md`가 바뀌었으면, 그 파일만 `plugins/korean-tax/skills/korean-tax/references/`에 다시 복사하고 `git apply patches/references.patch`로 보안 수정을 다시 덧댄다. 그 밖의 내용은 수정하지 않는다. `scripts/check-references.sh`로 "원본 + 패치 = 어댑터 references"인지 확인한다. `UPSTREAM-LICENSE-MIT.txt`가 원본 LICENSE와 같은지 확인한다.

5. 어댑터 `SKILL.md`는 덮어쓰지 않는다. 원본 스킬이 규칙을 바꿨으면 차이를 읽고 어댑터에 필요한 부분만 손으로 반영한다.

6. 커밋 메시지에 새 SHA를 적는다.

원본 LICENSE(MIT) 고지는 복사본과 함께 유지한다.

## 주간 자동 갱신 (초안 PR)

`.github/workflows/upstream-sync.yml`이 매주 월요일 09:42(KST)에, 그리고 수동 실행(`workflow_dispatch`)으로 원본(kernelspaces/korean-tax-agent)을 확인합니다. 바뀌었으면 `upstream-sync/auto` 브랜치로 **초안 PR 하나**를 열거나 갱신하고, 가짜 키·목 데이터로 돌린 검증 결과를 PR 본문에 붙입니다. 자동으로 병합하지 않습니다.

- 감지: `upstream/korean-tax-agent/` 전체와 어댑터의 `references/`(원본 `skills/tax/references` 복사본에 `patches/references.patch`를 덧댄 것)를 원본 기본 브랜치 HEAD와 비교합니다. 기록된 SHA는 `upstream/SHA`입니다. 어댑터 `SKILL.md`는 고치지 않으니 PR에서 사람이 맞춥니다.
- 수동 실행에서 `force`를 켜면 변화가 없어도 검증만 돌립니다(PR은 변경이 있을 때만 생깁니다).
- 기본 토큰(`GITHUB_TOKEN`)으로 만든 PR은 다른 워크플로를 깨우지 않아 검증을 같은 워크플로 안에서 돌립니다. 이 PR에서 CI까지 돌리려면 저장소 시크릿 `UPSTREAM_SYNC_TOKEN`(PAT)을 넣습니다.
