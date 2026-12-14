---
name: korean-tax
description: >-
  한국 세법 질문(법인세·부가세·소득세·원천세·양도·상속증여·조특법 감면, 가산세, 경정청구, 조세조약)을
  조문·판례·예규 번호가 붙은 검토의견으로 답할 때 쓴다. TaxDoctor 공개 MCP(조문·시행일·예규 본문·인용 검증)만
  쓰고, 안 되면 조회를 멈추고 "원문 미검증"으로 알린다. 회사 사실·개인정보는 검색어에 넣지 않는다. 실무 참고용이며 세무대리가 아니다.
---

# 세법 검토 — korean-tax-agent 어댑터

원본: kernelspaces/korean-tax-agent `skills/tax/` (MIT, 기준 커밋 82af289). 원본의 판단 규칙(근거 우선, 시점 판 확인, 반대 근거 병기, 인용 검증)을 그대로 따르고, Claude 전용 부분만 바꿨다. 같은 폴더 `references/`에 원본 4개 문서가 복사돼 있으면 해당 단계에서 읽고 따른다. 없으면 아래 요약만으로 진행한다.

## 0. 이 어댑터가 바꾼 것
- `$ARGUMENTS`·`argument-hint`·`/tax` 명령은 쓰지 않는다. 사용자의 말을 그대로 질문으로 본다. 모드는 사용자가 "정밀", "딥하게", "hard"라고 하거나 복합·고액·과거 과세기간이면 hard, 아니면 easy.
- 원본 hard 모드의 Claude 서브에이전트는 쓰지 않는다. 같은 대화에서 1→2→3→4 단계를 순서대로 직접 한다(단계를 합치거나 건너뛰지 않는다).
- 이 플러그인의 MCP 서버 아이디는 `korea-tax-law`이다(플러그인 `mcp.json`, 주소 `https://mcp.taxdoctorai.com/mcp`). 서버 아이디가 `korea-tax-law`와 완전히 일치하는 도구만 호출한다.
- 런타임이 보여 주는 이름(`mcp__korea-tax-law__get_article`, `mcp__plugin_korean-tax_korea-tax-law__get_article`, `plugin-korean-tax-korea-tax-law-get_article`)도 서버 부분이 정확히 `korea-tax-law`이고 도구 부분이 아래 표의 이름(예: `search_tax`, `get_article`, `verify_citations`)과 정확히 같을 때만 같은 도구로 본다. `korea-tax-law-extra`처럼 서버 이름이 더 길거나, 도구 이름 일부만 같은 다른 서버의 도구는 호출하지 않는다.
- 호출 직전에 도구 목록을 다시 읽었더라도 같은 서버(`korea-tax-law`)의 도구인지 다시 확인하고, 다른 서버의 같은 이름 도구로 바꿔 부르지 않는다.
- 원본이 "자체 지식으로 세법 답을 만들지 마라"고 한 규칙은 그대로다. 도구가 전혀 안 되면 §4대로 조회를 멈추고 "원문 미검증"이라 첫 줄에 쓴다.

## 1. 도구 (TaxDoctor MCP, 읽기 전용 21개)
서버 아이디 `korea-tax-law`, 주소 `https://mcp.taxdoctorai.com/mcp`(Streamable HTTP, 인증 없음). 아래 이름은 모두 이 서버 안의 도구 이름이다.

| 찾는 것 | 도구 |
|---|---|
| 약칭+조번호를 아는 조문 | `search_articles`("부가세법 60조") 또는 바로 `get_article(law_name, article_number)` |
| 번호 모르는 조문 | `search_articles`(실무 용어 — §3 개인정보 규칙 적용) → 제목·본문 보고 고른 뒤 `get_article`로 확인 |
| 지난 사업연도·거래일 판 | `get_article(..., as_of="YYYY-MM-DD")`. `[NOT_COVERED]`·'확인 불가'면 현행으로 대신하지 말고 한계를 밝힌다 |
| 법·령·칙 3단 | `get_article_tiers` |
| 적용례·경과조치 | `get_amendments(law_name, article_number, period_start, period_end)` |
| 개정 연혁 / 시행 예정 | `get_article_history` / `list_upcoming` |
| 세율표·한도(별표 위임) | `search_annexes` → `get_annex` |
| 판례·조세심판원 | `search_cases` (단일 핵심 키워드) |
| 예규·해석례 | `search_interpretations` → 긴 본문은 `get_evidence` |
| 쟁점 하나로 한꺼번에 | `search_tax`(`detail:"list"`로 목록 먼저, 필요한 것만 원문) |
| 조약 | `list_treaties` → `search_treaties` → `get_treaty_article` |
| 민법·주택법 등 전제 조문 | `get_reference_article` / `search_reference_articles` ("세법 아님" 표시) |
| 조정대상지역 이력 / 신고기한 | `get_regulated_area_history` / `get_tax_schedule` |
| 수록 범위 확인 | `list_laws` |
| 인용 검증 | `verify_citations` |

호출이 막힐 때: "잠시 뒤 다시" 안내가 오면 그만큼 기다린다. 무시하고 계속 부르면 10분 차단된다. 독립 검색은 묶어 부르되 분당 한도를 넘기지 않는다.

## 2. 순서
**easy**: ① 질문에서 사실관계·방향("누가 누구에게")·기산일을 고정한다 → ② 위 표대로 8~10회 안팎으로 검색 → ③ 답변 작성 → ④ `verify_citations`에 답변(본문+인용 목록)을 한 번 넣는다.
**hard**: 위에 앞뒤로 ⓐ 질문 분석(쟁점 나누기·가설·꼭 물어야 할 빠진 사실; 빠진 사실이 결론을 가르면 검색 전에 사용자에게 먼저 묻는다) ⓑ 근거 검증(쟁점마다 근거가 충분한가, 충돌하는 근거와 공백은 무엇인가; 공백은 보충 검색 최대 1회)을 순서대로 추가한다. 원본 `references/query-analysis.md`, `fact-check.md`, `answer-generation.md`가 있으면 단계마다 읽는다.

핵심 규칙(원본 요약):
1. 조문 번호·세율·한도를 기억으로 쓰지 않는다. 번호가 불확실하면 `search_articles`, 수치는 `get_article`·`get_annex` 원문에서만.
2. 기한 질문은 기산일 조문, 조특법 감면·공제는 공통 제한(제127·132·133조)과 사후관리, 비과세 제외분은 계산 조문까지 본다. 비거주자·외국법인은 국내법과 조약을 함께 본다.
3. 지난 과세기간은 그날 시행 판으로 판단한다. 못 열면 현행 조문을 참고로 제시하고 "기준일 판 미확인, 적용 여부 보류"로 둔다("확인 불가"는 "적용 안 됨"이 아니다).
4. 결론은 근거 강도에 맞춘 조건부 표현(단정 / 가능성 높음 / 볼 여지 큼 / 단정 어려움 — 조건별 분기), 반대 근거가 실재하면 병기한다.
5. 인용은 `[소득세법 시행령 제38조]`처럼 정식 법령명으로 쓴다(법령명 생략 표기는 검증이 안 된다). 문서·사건번호는 근거에 적힌 그대로.
6. `verify_citations`는 "그 번호가 있는지·제목이 맞는지"만 본다. 내용이 맞는지는 원문으로 본다. `not_found`·`title_check: mismatch`·옛 번호는 답변 끝에 **인용 확인 메모**로 적는다(easy는 먼저 `get_article`로 다시 확인해 고치거나 뺀다).
7. 수록 범위 밖 법령(참조 법령 목록에도 없는 법령·조례)이나 시점은 "확인하지 못했다"고 쓰고 law.go.kr 확인을 안내한다.
8. 답변을 받은 쪽이 이상하다고 느낄 만큼 근거가 빈약하면 고쳐 쓰지 말고 그 사실을 말한다.

## 3. 개인정보·회사정보 규칙 (이 어댑터가 추가한 것, 위반 금지)
- `search_articles`의 실무 용어 검색은 검색어와 후보 조문 일부가 외부 순위 서비스(TypeSafe AI, 미국)로 나간다(TaxDoctor 방침). 조번호 직접 조회는 모델 호출이 없다고 적혀 있다.
- 따라서 검색어·쟁점 문장에는 **회사명·거래처·주주·대표자 이름, 금액, 계좌, 주민번호·사업자번호, 계약 내용, 가족·부채·세무조사 사실**을 넣지 않는다. 일반화한 법률 용어로만 검색한다("가지급금 인정이자", "특수관계인 저가양도").
- 회사 사실이 필요한 계산은 검색이 끝난 뒤 이 대화 안에서 우리가 조합한다. 사실을 도구 인자로 보내지 않는다.
- `verify_citations(text=…)`에는 답변 초안을 넣게 돼 있으므로, 인용 목록과 조문·번호만 남기고 회사 사실 문장은 빼서 넣는다.
- TaxDoctor의 웹 검토(taxdoctorai.com 검토실)에는 질문을 보내지 않는다. MCP 조회만 쓴다.

## 4. TaxDoctor가 안 될 때 (조회 멈춤)
호출 연속 실패(2~3회), 차단, 서버 장애면 조회를 멈추고 사용자에게 알린다. "잠시 뒤 다시" 안내는 장애가 아니므로 §1대로 기다린 뒤 같은 서버로 다시 부른다.
- 이 스킬은 `korea-tax-law` 밖의 MCP 서버를 대신 호출하지 않는다. 법제처 MCP처럼 보이는 서버(예: 네임스페이스가 `dashboard-team-30638137-법제처 국가법령정보센터`인 서버)가 연결돼 있어도 이 스킬은 그 도구를 호출하지 않는다. 계산 도구도 호출하지 않는다.
- 답변 첫 줄에 "원문 미검증 (TaxDoctor 조회 실패)"를 쓴다. 이미 원문을 확인한 조문까지만 근거로 쓰고, 확인하지 못한 조문·판례·예규는 결론을 보류하고 그 사실을 적는다.
- 남은 확인은 사용자가 직접 하도록 안내한다. 법령 원문·판례는 국가법령정보센터(law.go.kr), 국세청 예규 본문은 국세법령정보시스템(taxlaw.nts.go.kr)이다. 아래 표는 사용자가 무엇을 찾아야 하는지 알려 주는 대응표다.
- 세금 계산이 필요하면 외부 계산 도구에 맡기지 않는다. 원문을 확인한 조문의 세율·공제·한도로 대화 안에서 식과 숫자를 보이며 직접 계산하고, 각 숫자에 근거 조문을 붙인다. 금액·거래처·계좌 같은 회사 사실은 어떤 도구 인자로도 보내지 않는다.

| TaxDoctor 도구 | 법제처 쪽 대응 (이 스킬은 호출하지 않음, 사용자가 직접 확인할 때 참고) |
|---|---|
| `get_article` | `get_article` (조문 원문) |
| `get_article(as_of)` | `get_law_as_of_date` (그날 시행 판) |
| `get_article_tiers` | `get_three_tier_comparison` (3단 비교) |
| `get_amendments` / `list_upcoming` | `get_upcoming_changes`, `compare_law_versions` (개정·신구 대비) |
| `search_articles`(실무 용어) | `search_law_text`, `search_articles_in_law`, `search_law_name` (본문·법령명 검색) |
| `search_cases` | `search_precedent` → `get_precedent` (판례) |
| `verify_citations` | `verify_citations` (조 단위 인용 확인) |

## 5. 면책(답변 끝에 항상)
*"본 답변은 AI가 공개 법령정보를 검색해 작성한 참고 의견이며 세무대리인의 검토를 대체하지 않습니다. 실제 신고·처분 대응 전 반드시 회계사 또는 세무사와 상담하세요. 답변의 정확성·완전성은 보장되지 않으며 이를 근거로 한 의사결정의 책임은 사용자에게 있습니다."*

## 라이선스
이 문서는 MIT 라이선스 원본(© 2026 Kernelspace, https://github.com/kernelspaces/korean-tax-agent)을 수정한 것이다. 원본의 저작권·허가 고지는 같은 폴더의 `UPSTREAM-LICENSE-MIT.txt`와 저장소 루트 `LICENSE`에 있다. `references/`는 원본을 복사한 뒤 도구 바인딩·인용 링크 보안 수정(저장소 `patches/references.patch`)만 덧댄 것이다.
