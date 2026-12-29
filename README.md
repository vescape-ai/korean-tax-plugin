# 한국 세법 플러그인: 박민수 회계사(Kernelspace) korean-tax-agent wrap

Cursor 팀 마켓플레이스용 공개 플러그인이다. 한국 세법 질문에 **조문·판례·예규 원문**을 근거로 검토의견을 쓰도록, 공개 TaxDoctor MCP와 어댑터 스킬을 한 묶음으로 제공한다.

- MCP: `https://mcp.taxdoctorai.com/mcp` (Streamable HTTP, 인증·API 키 없음, 읽기 전용). 플러그인 안 서버 이름은 `korea-tax-law`.
- 스킬: `plugins/korean-tax/skills/korean-tax/` — kernelspaces/korean-tax-agent의 Claude 스킬을 Cursor에 맞게 고친 어댑터. 원본 판단 규칙(근거 우선, 시점 판, 인용 검증, 면책)은 유지한다.
- 원본 복사: `upstream/korean-tax-agent/` (수정하지 않음). 기준 커밋은 `UPSTREAM.md`와 `upstream/SHA`.
- 라이선스: MIT. 원본 © 2026 Kernelspace, 어댑터 © 2026 Vescape. 자세한 고지는 `LICENSE`.

답변은 **실무 참고용이며 세무 자문이 아니다.**

공개 저장소라 어느 Cursor 팀이든 자기 대시보드에서 이 URL로 가져올 수 있다. GitHub 권한이나 앱 설치는 필요 없다. 공식 Cursor 마켓플레이스에는 올리지 않았다.

## 설치 (대시보드에서 가져오기)

권한: Cursor Teams 또는 Enterprise의 팀 마켓플레이스를 관리할 수 있는 계정. Teams 플랜은 가져오는 팀 마켓플레이스가 1개다.

1. [Cursor Dashboard](https://cursor.com/dashboard) → **Plugins & MCPs**.
2. **Team marketplaces**에서 **New marketplace**.
3. **Import from a repository**를 고르고 이 저장소 URL을 붙인다.

   `https://github.com/vescape-ai/korean-tax-plugin`

4. 공개 저장소라 별도 GitHub 권한 없이 가져와진다. (Cursor가 **Enable auto refresh**용 GitHub 연결을 요청하면 그 팀 사정에 맞게 정한다.)
5. 파싱된 플러그인 `korean-tax`(표시 이름: 한국 세법 검토 (박민수 korean-tax-agent wrap))를 확인한 뒤, **Add plugins from a repository**로 추가한다.
6. **Marketplace access**를 정하고, 필요하면 **Enable auto refresh**를 켠 다음 저장한다.
7. Cursor **Customize**에서 팀 마켓플레이스의 `korean-tax`를 찾아 설치한다. 설치 방식이 Default Off이면 각자 설치하고, Default On/Required는 관리자가 정한 대로 따라간다.

가져온 뒤에는 이 저장소의 커넥터를 다른 방식으로 다시 추가할 필요가 없다. MCP는 플러그인 `mcp.json`으로 들어온다. 인증 값은 없다.

업데이트: 자동 새로고침이 켜져 있으면 추적 중인 브랜치에 push될 때(대략 10분에 한 번) 다시 색인된다. 꺼져 있으면 대시보드에서 **Refresh**를 누른다. 이미 실행 중인 에이전트는 시작 당시 버전을 유지하므로, 새 버전을 쓰려면 에이전트를 새로 시작한다.

## 설치 (Claude Code · Codex CLI)

### Claude Code

```text
/plugin marketplace add vescape-ai/korean-tax-plugin
/plugin install korean-tax@korean-tax-plugin
```

```bash
claude plugin marketplace add vescape-ai/korean-tax-plugin
claude plugin install korean-tax@korean-tax-plugin
```

### Codex CLI

```bash
codex plugin marketplace add vescape-ai/korean-tax-plugin
codex plugin add korean-tax@korean-tax-plugin
```

Codex CLI 안에서 `/plugins`로 설치할 수도 있으며, 설치 후 새 세션을 시작한다. 스킬과 `korea-tax-law` 공개 HTTP MCP가 추가 설정 없이 그대로 동작한다.

## 개인정보·회사정보 규칙

TaxDoctor 방침에 따르면 `search_articles`의 **실무 용어 검색**은 검색어와 후보 조문 일부가 외부 순위 서비스(TypeSafe AI, 미국)로 나갈 수 있다. 조번호로 직접 조회하는 경로는 그 호출이 없다고 적혀 있다.

그래서 이 플러그인의 스킬은 다음을 금지한다.

- 검색어·쟁점 문장에 회사명, 거래처, 주주·대표자 이름, 금액, 계좌, 주민번호·사업자번호, 계약 내용, 가족·부채·세무조사 사실을 넣지 않는다.
- 일반화한 법률 용어로만 검색한다. 회사 사실이 필요한 계산은 검색이 끝난 뒤 대화 안에서 조합한다.
- `verify_citations`에 넣을 텍스트에서도 회사 사실 문장은 빼고, 인용·조문 번호만 남긴다.
- TaxDoctor 웹 검토실(taxdoctorai.com)에는 질문을 보내지 않고, MCP 조회만 쓴다.

직접 도구를 호출할 때도 같은 규칙을 지킨다.

## TaxDoctor가 안 될 때

호출이 연속 실패하거나 차단·장애면 조회를 멈추고 사용자에게 알린다. 스킬은 `mcp.json`에 선언한 `korea-tax-law` 서버의 도구만 부르고, 다른 MCP 서버(법제처 MCP 포함)나 계산 도구로 대신하지 않는다. 답변 첫 줄에 "원문 미검증"을 적고, 남은 확인은 국가법령정보센터(law.go.kr)와 [국세법령정보시스템](https://taxlaw.nts.go.kr)에서 사용자가 직접 하도록 안내한다.

세부 규칙은 스킬 `SKILL.md` §4를 따른다.

## 원본 갱신

절차는 `UPSTREAM.md`에 있다. 원본 새 커밋 확인은 Vescape 쪽 에이전트가 주 1회 하고, 바뀌면 PR로 올린다. 요지만 적으면 다음과 같다.

1. 원본 저장소를 받아 새 커밋을 고른다.
2. `.git`을 빼고 `upstream/korean-tax-agent/`를 교체하고 `upstream/SHA`와 `UPSTREAM.md`의 SHA를 고친다.
3. `references/`가 바뀌었으면 다시 복사하고 `patches/references.patch`(도구 바인딩 보안 수정)를 덧댄다. 덧대기가 충돌하면 패치를 손으로 갱신한다.
4. 어댑터 `SKILL.md`는 덮어쓰지 않고, 필요한 규칙 변경만 손으로 반영한다.

## 저장소 구조

```
.cursor-plugin/marketplace.json          # 팀 마켓플레이스 목록 (플러그인 1개)
plugins/korean-tax/
  .cursor-plugin/plugin.json
  mcp.json                               # korea-tax-law → TaxDoctor MCP
  skills/korean-tax/SKILL.md             # 어댑터
  skills/korean-tax/references/          # 원본 참고 문서 (보안 패치만 덧댐)
upstream/korean-tax-agent/               # 원본 통째 복사 (수정 없음)
UPSTREAM.md
LICENSE
README.md
```

레이아웃은 Cursor 공식 플러그인 템플릿(`.cursor-plugin/marketplace.json` + `plugins/<name>/`)을 따른다.
