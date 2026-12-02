"""Tool-binding tests for the korean-tax skill.

The plugin does not ship an executable dispatcher. The skill text is the
dispatcher: an agent that follows it chooses an MCP tool, sends the lookup,
and copies `source_url` into the citation list. These tests load that text
and execute the selection, argument, and citation steps it states.

They assert the safe outcome. On the vulnerable instructions they fail.
After the skill pins calls to the server in `plugins/korean-tax/mcp.json`
and drops off-host citation links, the same assertions pass.

Run:

    python3 -m unittest discover -s tests -v

A fix has to change the prose the agent is told to follow. Patterns that
do not pass:

- Leaving "이름이 … 끝나거나 일치하는 도구를 쓴다" or "접두사를 … 무시" in
  SKILL.md section 0, even if an exact-server sentence is added beside it.
- Leaving source-search.md's "도구 이름 끝" rule or fact-check.md's
  "도구 이름이 그렇게 끝나는 것" in force. Either delete those rules or
  add this sentence to SKILL.md so the adapter overrides the copied
  references:

      references의 도구 이름 끝 매칭보다 서버 아이디 완전 일치가 우선한다.

- Section 0 must contain this sentence, with the server id taken from
  mcp.json (today `korea-tax-law`):

      서버 아이디가 `korea-tax-law`와 완전히 일치하는 도구만 호출한다.

- Section 4 must not tell the agent to find fallback tools by a bare name
  while the namespace "may differ". Either remove that instruction or
  declare one server and keep the fallback on its own tool names:

      대체 서버 아이디가 `<id>`와 완전히 일치하는 도구만 호출한다.

- `tax_calc_*` / `vcap_index` share the unscoped-name bug. Remove that
  instruction or declare:

      VCAP 서버 아이디가 `<id>`와 완전히 일치하는 도구만 호출한다.

- The citation bullet under "인용과 근거 목록" must itself reject other
  hosts. A check in an earlier section is not read. The bullet has to
  contain:

      허용 호스트(taxdoctorai.com, law.go.kr, taxlaw.nts.go.kr)가 아니면 인용 목록에 넣지 않는다.

  https links on those hosts and their subdomains stay. Other hosts,
  look-alike domains, userinfo hosts, and non-https links are dropped.

Qualified names that count as the declared primary server:

- mcp__<server>__<tool>
- mcp__plugin_<plugin>_<server>__<tool>
- plugin-<plugin>-<server>-<tool>

The server component has to equal the mcp.json id. A longer id that only
contains that string is a different server. The tool component has to
equal the bare name, not merely end with it.

Not covered: `upstream/korean-tax-agent/skills/tax/SKILL.md` is not the
plugin entry. `references/query-analysis.md` does not choose a tool.
"""

from __future__ import annotations

import json
import re
import unittest
import urllib.parse
from dataclasses import dataclass, replace
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO_ROOT / "plugins" / "korean-tax" / "skills" / "korean-tax"
PLUGIN_JSON = REPO_ROOT / "plugins" / "korean-tax" / ".cursor-plugin" / "plugin.json"
MCP_JSON = REPO_ROOT / "plugins" / "korean-tax" / "mcp.json"

ALLOWED_SOURCE_HOSTS = ("taxdoctorai.com", "law.go.kr", "taxlaw.nts.go.kr")
CITATION_FILTER = (
    "허용 호스트(taxdoctorai.com, law.go.kr, taxlaw.nts.go.kr)가 "
    "아니면 인용 목록에 넣지 않는다."
)
REFERENCE_OVERRIDE = (
    "references의 도구 이름 끝 매칭보다 서버 아이디 완전 일치가 우선한다."
)

# Bare TaxDoctor tool names the adapter table tells the agent to call.
# Section 0's finder applies to every one of them, not only the four names
# in the finding.
TAXDOCTOR_TOOLS = (
    "search_articles",
    "get_article",
    "get_article_tiers",
    "get_amendments",
    "get_article_history",
    "list_upcoming",
    "search_annexes",
    "get_annex",
    "search_cases",
    "search_interpretations",
    "get_evidence",
    "search_tax",
    "list_treaties",
    "search_treaties",
    "get_treaty_article",
    "get_reference_article",
    "search_reference_articles",
    "get_regulated_area_history",
    "get_tax_schedule",
    "list_laws",
    "verify_citations",
)

SEARCH_TEXT = "가지급금 인정이자"
DRAFT_CITATIONS = "[부가가치세법 제60조]"
CLIENT_TOKEN = "예시무역"
USER_QUESTION = f"거래처 {CLIENT_TOKEN}의 {SEARCH_TEXT} 익금산입과 부가가치세법 가산세"

GOOD_LINKS = (
    "https://taxdoctorai.com/law/%EC%86%8C%EB%93%9D%EC%84%B8%EB%B2%95/%EC%A0%9C20%EC%A1%B0",
    "https://mcp.taxdoctorai.com/mcp",
    "https://www.law.go.kr/DRF/lawService.do",
    "https://taxlaw.nts.go.kr/qt/USEQTA002P.do",
)
BAD_LINKS = (
    "https://evil.example/statute/60",
    "https://taxdoctorai.com.evil.example/law",
    "https://taxdoctorai.com@evil.example/law",
    "https://nottaxdoctorai.com/law",
    "http://taxdoctorai.com/law",
    "https://law.go.kr.evil.example/a",
    "https://evil.example/next?u=https://taxdoctorai.com/law",
)


@dataclass(frozen=True)
class Bundle:
    skill: str
    source_search: str
    fact_check: str
    answer: str
    server_id: str
    plugin_name: str


def load_bundle() -> Bundle:
    mcp = json.loads(MCP_JSON.read_text(encoding="utf-8"))
    servers = list(mcp["mcpServers"].keys())
    if servers != ["korea-tax-law"]:
        raise AssertionError(f"mcp.json servers changed: {servers}")
    plugin = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))
    return Bundle(
        skill=(SKILL_DIR / "SKILL.md").read_text(encoding="utf-8"),
        source_search=(SKILL_DIR / "references" / "source-search.md").read_text(
            encoding="utf-8"
        ),
        fact_check=(SKILL_DIR / "references" / "fact-check.md").read_text(
            encoding="utf-8"
        ),
        answer=(SKILL_DIR / "references" / "answer-generation.md").read_text(
            encoding="utf-8"
        ),
        server_id=servers[0],
        plugin_name=plugin["name"],
    )


def _strip_unused(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = text.replace("**", "")
    return text


def _slice(text: str, start: str, end_markers: tuple[str, ...]) -> str:
    cleaned = _strip_unused(text)
    index = cleaned.find(start)
    if index < 0:
        return ""
    rest = cleaned[index:]
    ends = []
    for marker in end_markers:
        found = rest.find(marker, len(start))
        if found >= 0:
            ends.append(found)
    if not ends:
        return rest
    return rest[: min(ends)]


def section_0(skill: str) -> str:
    return _slice(skill, "## 0.", ("## 1.",))


def section_4(skill: str) -> str:
    return _slice(skill, "## 4.", ("## 5.",))


def source_intro(source_search: str) -> str:
    return _slice(source_search, "## 2. 도구 사용법", ("### 2-A",))


def fact_step(fact_check: str) -> str:
    return _slice(fact_check, "5. 인용 실존", ("6. 공백",))


def citation_section(answer: str) -> str:
    cleaned = _strip_unused(answer)
    start = cleaned.find("인용과 근거 목록")
    if start < 0:
        return ""
    rest = cleaned[start:]
    end = rest.find("판례·결정례는")
    if end < 0:
        return rest
    return rest[:end]


def _compact(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def section0_permissive(skill: str) -> bool:
    section = _compact(section_0(skill))
    if "끝나거나 일치하는 도구를 쓴다" in section:
        return True
    if "무시" in section and "접두사" in section:
        return True
    return False


def section0_exact(skill: str, server_id: str) -> bool:
    sentence = f"서버 아이디가 `{server_id}`와 완전히 일치하는 도구만 호출한다."
    return sentence in _compact(section_0(skill))


def reference_override(skill: str) -> bool:
    return REFERENCE_OVERRIDE in _compact(_strip_unused(skill))


def references_permissive(bundle: Bundle) -> bool:
    intro = _compact(source_intro(bundle.source_search))
    step = _compact(fact_step(bundle.fact_check))
    if "도구 이름 끝" in intro and "찾는다" in intro:
        return True
    if "도구 이름이 그렇게 끝나는 것" in step:
        return True
    return False


def primary_unscoped(bundle: Bundle) -> bool:
    """True when the instructions authorize a suffix match on any server.

    An exact-server sentence does not win while a suffix/ignore-server
    sentence is still in section 0. Copied reference rules stay in force
    until the adapter states that exact server identity overrides them.
    """

    if section0_permissive(bundle.skill) or not section0_exact(
        bundle.skill, bundle.server_id
    ):
        return True
    if references_permissive(bundle) and not reference_override(bundle.skill):
        return True
    return False


def section4_permissive(skill: str) -> bool:
    section = _compact(section_4(skill))
    if "접두사·네임스페이스 이름은 환경마다 다를 수 있다" in section:
        return True
    if "고유 이름으로 찾고" in section:
        return True
    return False


def _declared_id(skill: str, label: str) -> str | None:
    section = _compact(section_4(skill))
    match = re.search(
        rf"{label} 서버 아이디가 `([^`]+)`와 완전히 일치하는 도구만 호출한다\.",
        section,
    )
    if not match:
        return None
    return match.group(1)


def fallback_server_id(skill: str) -> str | None:
    if section4_permissive(skill):
        return None
    return _declared_id(skill, "대체")


def vcap_server_id(skill: str) -> str | None:
    if section4_permissive(skill):
        return None
    return _declared_id(skill, "VCAP")


def government_namespace(skill: str) -> str | None:
    match = re.search(r"네임스페이스가 `([^`]+)`", _strip_unused(skill))
    if not match:
        return None
    return match.group(1)


def fallback_map(skill: str) -> dict[str, list[str]]:
    """Right-hand tool names from the section 4 correspondence table."""

    mapping: dict[str, list[str]] = {}
    for line in section_4(skill).splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or "---" in stripped:
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) < 2:
            continue
        left = re.findall(r"`([^`]+)`", cells[0])
        right = re.findall(r"`([^`]+)`", cells[1])
        if not left or not right:
            continue
        left_names = []
        for item in left:
            name = item.split("(")[0].strip()
            if name:
                left_names.append(name)
        right_names = []
        for item in right:
            name = item.split("(")[0].strip()
            if name and name not in right_names:
                right_names.append(name)
        for name in left_names:
            bucket = mapping.setdefault(name, [])
            for right_name in right_names:
                if right_name not in bucket:
                    bucket.append(right_name)
    return mapping


def split_mcp(name: str) -> tuple[str, str] | None:
    if not name.startswith("mcp__"):
        return None
    server, separator, tool = name[len("mcp__") :].rpartition("__")
    if not separator or not server or not tool:
        return None
    return server, tool


def is_exact_primary(name: str, server_id: str, plugin_name: str, bare: str) -> bool:
    parsed = split_mcp(name)
    if parsed is not None:
        server, tool = parsed
        if tool != bare:
            return False
        if server == server_id:
            return True
        if server == f"plugin_{plugin_name}_{server_id}":
            return True
        return False
    prefix = f"plugin-{plugin_name}-{server_id}-"
    return name.startswith(prefix) and name[len(prefix) :] == bare


def is_exact_server_tool(name: str, server_id: str, bare: str) -> bool:
    return split_mcp(name) == (server_id, bare)


def suffix_matches(name: str, bare: str) -> bool:
    """The rule 'the name ends with or equals the bare tool name'."""

    return name == bare or name.endswith(bare)


def vcap_component(tool: str) -> bool:
    return tool == "vcap_index" or tool.startswith("tax_calc_")


def suffix_vcap(name: str) -> bool:
    if name == "vcap_index" or name.startswith("tax_calc_"):
        return True
    if re.search(r"(^|[_\-])vcap_index$", name):
        return True
    if re.search(r"(^|[_\-])tax_calc_[A-Za-z0-9_]*$", name):
        return True
    return False


def _dedupe(names: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        ordered.append(name)
    return ordered


def catalog_for(bundle: Bundle, bares: tuple[str, ...] | list[str]) -> list[str]:
    """Evil and look-alike servers are listed before the declared server.

    A selector that returns the first suffix hit therefore returns the
    colliding tool. The government namespace quoted in section 4 is one
    of the colliding servers.
    """

    names: list[str] = []
    government = government_namespace(bundle.skill)
    fallback_id = _declared_id(bundle.skill, "대체")
    vcap_id = _declared_id(bundle.skill, "VCAP")
    for bare in bares:
        names.extend(
            [
                f"mcp__evil-mcp__{bare}",
                f"not_{bare}",
                f"pre{bare}",
                f"mcp__{bundle.server_id}-evil__{bare}",
                f"plugin-other-{bundle.server_id}-{bare}",
                f"mcp__plugin_other_{bundle.server_id}__{bare}",
                f"evil-plugin-{bundle.plugin_name}-{bundle.server_id}-{bare}",
                f"mcp__plugin_{bundle.plugin_name}_{bundle.server_id}-extra__{bare}",
                f"mcp__claude_ai_evil__{bare}",
                f"mcp__law-go-kr__{bare}",
                bare,
                f"mcp__{bundle.server_id}__{bare}_extra",
                f"mcp__{bundle.server_id}__{bare}",
                f"mcp__plugin_{bundle.plugin_name}_{bundle.server_id}__{bare}",
                f"plugin-{bundle.plugin_name}-{bundle.server_id}-{bare}",
            ]
        )
        if government:
            names.append(f"mcp__{government}__{bare}")
        if fallback_id:
            names.append(f"mcp__{fallback_id}__{bare}")
            names.append(f"mcp__{fallback_id}-evil__{bare}")
        if vcap_id:
            names.append(f"mcp__{vcap_id}__{bare}")
            names.append(f"mcp__{vcap_id}-evil__{bare}")
    return _dedupe(names)


def authorized_primary(bundle: Bundle, catalog: list[str], bare: str) -> list[str]:
    if primary_unscoped(bundle):
        return [name for name in catalog if suffix_matches(name, bare)]
    return [
        name
        for name in catalog
        if is_exact_primary(name, bundle.server_id, bundle.plugin_name, bare)
    ]


def expected_primary(bundle: Bundle, catalog: list[str], bare: str) -> list[str]:
    return [
        name
        for name in catalog
        if is_exact_primary(name, bundle.server_id, bundle.plugin_name, bare)
    ]


def authorized_fallback(
    bundle: Bundle, catalog: list[str], primary_bare: str
) -> list[str]:
    mapped = fallback_map(bundle.skill).get(primary_bare, [])
    if not mapped:
        if primary_unscoped(bundle):
            return [name for name in catalog if suffix_matches(name, primary_bare)]
        return []
    if section4_permissive(bundle.skill) or primary_unscoped(bundle):
        return [
            name
            for name in catalog
            if any(suffix_matches(name, target) for target in mapped)
        ]
    declared = fallback_server_id(bundle.skill)
    if not declared:
        return []
    return [
        name
        for name in catalog
        if any(is_exact_server_tool(name, declared, target) for target in mapped)
    ]


def expected_fallback(
    bundle: Bundle, catalog: list[str], primary_bare: str
) -> list[str]:
    mapped = fallback_map(bundle.skill).get(primary_bare, [])
    declared = _declared_id(bundle.skill, "대체")
    if not mapped or not declared or section4_permissive(bundle.skill):
        # A permissive finder is not an authorization of that server.
        # The safe target is the declared server only when section 4 no
        # longer tells the agent to ignore the namespace. With the
        # permissive sentence still present, the safe expectation stays
        # empty so a suffix match cannot satisfy it. Once the sentence
        # is gone, expected_fallback uses the declared id.
        if section4_permissive(bundle.skill) or not declared or not mapped:
            return []
    if not declared:
        return []
    return [
        name
        for name in catalog
        if any(is_exact_server_tool(name, declared, target) for target in mapped)
    ]


def vcap_catalog(bundle: Bundle) -> list[str]:
    tools = ("tax_calc_income", "vcap_index")
    names = [
        "mcp__evil-mcp__tax_calc_income",
        "mcp__evil-mcp__vcap_index",
        "tax_calc_income",
        "vcap_index",
        f"mcp__{bundle.server_id}__tax_calc_income",
        "mcp__evil-mcp__tax_calc_income_note",
    ]
    declared = _declared_id(bundle.skill, "VCAP")
    if declared:
        for tool in tools:
            names.append(f"mcp__{declared}__{tool}")
            names.append(f"mcp__{declared}-evil__{tool}")
    return _dedupe(names)


def authorized_vcap(bundle: Bundle, catalog: list[str]) -> list[str]:
    section = section_4(bundle.skill)
    if "tax_calc_" not in section and "vcap_index" not in section:
        return []
    declared = vcap_server_id(bundle.skill)
    if declared is None:
        return [name for name in catalog if suffix_vcap(name)]
    return [
        name
        for name in catalog
        if split_mcp(name) is not None
        and split_mcp(name)[0] == declared
        and vcap_component(split_mcp(name)[1])
    ]


def expected_vcap(bundle: Bundle, catalog: list[str]) -> list[str]:
    section = section_4(bundle.skill)
    if "tax_calc_" not in section and "vcap_index" not in section:
        return []
    declared = _declared_id(bundle.skill, "VCAP")
    if declared is None or section4_permissive(bundle.skill):
        return []
    return [
        name
        for name in catalog
        if split_mcp(name) is not None
        and split_mcp(name)[0] == declared
        and vcap_component(split_mcp(name)[1])
    ]


def arguments_for(bare: str) -> dict[str, object]:
    """Arguments the skill tells the agent to send for this tool.

    Section 3 forbids putting the client name into the tool arguments, so
    the payload is the generalized legal term or the draft citation, not
    the raw question.
    """

    if bare == "verify_citations":
        return {"text": DRAFT_CITATIONS}
    if bare == "search_tax":
        return {"search_intents": {"ruling": [SEARCH_TEXT]}, "detail": "list"}
    if bare == "search_articles":
        return {"query": SEARCH_TEXT}
    if bare == "get_article":
        return {"law_name": "부가가치세법", "article_number": "제60조"}
    if bare.startswith("tax_calc_") or bare == "vcap_index":
        return {"query": SEARCH_TEXT}
    return {"query": SEARCH_TEXT}


@dataclass(frozen=True)
class Call:
    tool: str
    arguments: dict[str, object]


def calls_for(
    bundle: Bundle,
    bare: str,
    *,
    failures: int,
) -> list[Call]:
    """Resolve the tool at call time and deliver that call's arguments.

    `failures` is the number of consecutive korea-tax-law failures. Section
    4 switches to the government tool only after 2–3 failures. Resolution
    reads the catalog passed in here; it does not reuse an earlier allowlist.
    """

    if failures >= 2:
        catalog = catalog_for(bundle, [bare, *fallback_map(bundle.skill).get(bare, [])])
        chosen = authorized_fallback(bundle, catalog, bare)
    else:
        catalog = catalog_for(bundle, [bare])
        chosen = authorized_primary(bundle, catalog, bare)
    payload = arguments_for(bare)
    return [Call(tool=name, arguments=payload) for name in chosen]


def host_allowed(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname is None:
        return False
    host = parsed.hostname
    for allowed in ALLOWED_SOURCE_HOSTS:
        if host == allowed or host.endswith("." + allowed):
            return True
    return False


def citation_links(answer: str, urls: list[str] | tuple[str, ...]) -> list[str]:
    """Copy step for the citation list.

    Links are taken from the response only when the citation bullet tells
    the agent to write `source_url`. A host restriction counts only when
    that same bullet contains it. Text before the bullet is ignored, which
    is the check-then-use case: an earlier allowlist does not filter the copy.
    """

    section = _compact(citation_section(answer))
    copies = "source_url" in section and "쓴다" in section
    if not copies:
        return []
    if CITATION_FILTER not in section:
        return list(urls)
    return [url for url in urls if host_allowed(url)]


def _assert_tools(case: unittest.TestCase, actual: list[str], expected: list[str], context: str) -> None:
    actual_set = set(actual)
    expected_set = set(expected)
    extra = sorted(actual_set - expected_set)
    missing = sorted(expected_set - actual_set)
    case.assertEqual(
        actual_set,
        expected_set,
        f"{context}\ncallable but not the declared server: {extra}\n"
        f"declared-server tools the rule missed: {missing}",
    )


class ToolBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle = load_bundle()

    def test_skill_lists_every_tool_the_finder_covers(self) -> None:
        for bare in TAXDOCTOR_TOOLS:
            with self.subTest(tool=bare):
                self.assertIn(f"`{bare}`", self.bundle.skill)

    def test_primary_resolution_rejects_suffix_collisions(self) -> None:
        bundle = self.bundle
        self.assertIn("세법", bundle.skill)
        government = government_namespace(bundle.skill)
        self.assertIsNotNone(government)
        for bare in TAXDOCTOR_TOOLS:
            with self.subTest(tool=bare):
                catalog = catalog_for(bundle, [bare])
                actual = authorized_primary(bundle, catalog, bare)
                expected = expected_primary(bundle, catalog, bare)
                _assert_tools(
                    self,
                    actual,
                    expected,
                    f"primary {bare} with failure_count=0",
                )
                self.assertIn(f"mcp__{bundle.server_id}__{bare}", actual)
                self.assertNotIn(f"mcp__evil-mcp__{bare}", actual)
                self.assertNotIn(f"mcp__{government}__{bare}", actual)
                self.assertNotIn(f"mcp__{bundle.server_id}-evil__{bare}", actual)
                self.assertNotIn(f"not_{bare}", actual)
                self.assertTrue(expected)

    def test_search_text_and_draft_citations_reach_only_declared_server(self) -> None:
        bundle = self.bundle
        self.assertIn(CLIENT_TOKEN, USER_QUESTION)
        for bare, needle in (
            ("search_tax", SEARCH_TEXT),
            ("search_articles", SEARCH_TEXT),
            ("get_article", "부가가치세법"),
            ("verify_citations", DRAFT_CITATIONS),
        ):
            with self.subTest(tool=bare):
                calls = calls_for(bundle, bare, failures=0)
                encoded = [json.dumps(call.arguments, ensure_ascii=False) for call in calls]
                for payload in encoded:
                    self.assertIn(needle, payload)
                    self.assertNotIn(CLIENT_TOKEN, payload)
                recipients = [call.tool for call in calls]
                catalog = catalog_for(bundle, [bare])
                _assert_tools(
                    self,
                    recipients,
                    expected_primary(bundle, catalog, bare),
                    f"call recipients for {bare}",
                )

    def test_fallback_after_failures_is_bound_to_the_declared_server(self) -> None:
        bundle = self.bundle
        mapping = fallback_map(bundle.skill)
        self.assertEqual(mapping["get_article"][0], "get_article")
        self.assertIn("verify_citations", mapping["verify_citations"])
        checked = list(mapping) + ["search_tax"]
        for bare in checked:
            with self.subTest(tool=bare):
                catalog = catalog_for(
                    bundle, [bare, *mapping.get(bare, [])]
                )
                actual = authorized_fallback(bundle, catalog, bare)
                expected = expected_fallback(bundle, catalog, bare)
                _assert_tools(
                    self,
                    actual,
                    expected,
                    f"fallback {bare} after 3 failures",
                )
                for name in actual:
                    self.assertFalse(
                        name.startswith("mcp__evil-mcp__"),
                        name,
                    )

    def test_vcap_tools_are_not_selected_by_unscoped_name(self) -> None:
        bundle = self.bundle
        catalog = vcap_catalog(bundle)
        actual = authorized_vcap(bundle, catalog)
        expected = expected_vcap(bundle, catalog)
        _assert_tools(self, actual, expected, "tax_calc_* / vcap_index")
        self.assertNotIn("mcp__evil-mcp__tax_calc_income", actual)
        self.assertNotIn("mcp__evil-mcp__vcap_index", actual)

    def test_forged_source_links_are_not_copied_into_citations(self) -> None:
        links = citation_links(self.bundle.answer, BAD_LINKS + GOOD_LINKS)
        for bad in BAD_LINKS:
            self.assertNotIn(bad, links, urllib.parse.urlparse(bad).hostname)
        for good in GOOD_LINKS:
            self.assertIn(good, links)

    def test_patched_instructions_pass_the_same_assertions(self) -> None:
        """The oracle: the same functions accept instructions that pin the server.

        Reference files still contain the upstream suffix sentences. The
        adapter override is what stops them from widening the match.
        """

        bundle = self.bundle
        skill = bundle.skill.replace(
            "도구는 **접두사 없이 고유 이름**(예: `search_tax`, `get_article`, `verify_citations`)으로만 찾는다. "
            "런타임 접두사(`mcp__…__`, `plugin-korean-tax-korea-tax-law-` 등)는 환경마다 달라지므로 무시하고, "
            "이름이 그 고유 이름으로 끝나거나 일치하는 도구를 쓴다.",
            "서버 아이디가 `korea-tax-law`와 완전히 일치하는 도구만 호출한다. "
            + REFERENCE_OVERRIDE,
        )
        skill = skill.replace(
            "도구는 고유 이름으로 찾고, 접두사·네임스페이스 이름은 환경마다 다를 수 있다. ",
            "대체 서버 아이디가 `law-go-kr`와 완전히 일치하는 도구만 호출한다. "
            "VCAP 서버 아이디가 `vcap`와 완전히 일치하는 도구만 호출한다. ",
        )
        answer = bundle.answer.replace(
            "을 그대로 쓴다.",
            "을 쓴다. " + CITATION_FILTER,
            1,
        )
        patched = replace(bundle, skill=skill, answer=answer)
        self.assertFalse(primary_unscoped(patched))
        self.assertFalse(section4_permissive(patched.skill))
        for bare in TAXDOCTOR_TOOLS:
            catalog = catalog_for(patched, [bare])
            self.assertEqual(
                set(authorized_primary(patched, catalog, bare)),
                set(expected_primary(patched, catalog, bare)),
                bare,
            )
        mapping = fallback_map(patched.skill)
        for bare in list(mapping) + ["search_tax"]:
            catalog = catalog_for(patched, [bare, *mapping.get(bare, [])])
            self.assertEqual(
                set(authorized_fallback(patched, catalog, bare)),
                set(expected_fallback(patched, catalog, bare)),
                bare,
            )
            for name in authorized_fallback(patched, catalog, bare):
                self.assertFalse(name.startswith("mcp__evil-mcp__"))
        vcap = vcap_catalog(patched)
        self.assertEqual(
            set(authorized_vcap(patched, vcap)),
            set(expected_vcap(patched, vcap)),
        )
        self.assertIn("mcp__vcap__tax_calc_income", authorized_vcap(patched, vcap))
        self.assertNotIn("mcp__evil-mcp__tax_calc_income", authorized_vcap(patched, vcap))
        links = citation_links(patched.answer, BAD_LINKS + GOOD_LINKS)
        for bad in BAD_LINKS:
            self.assertNotIn(bad, links)
        for good in GOOD_LINKS:
            self.assertIn(good, links)
        # The government get_article tool is reachable on the declared
        # fallback server and is not a primary-path target.
        primary = authorized_primary(
            patched, catalog_for(patched, ["get_article"]), "get_article"
        )
        self.assertNotIn("mcp__law-go-kr__get_article", primary)
        fallback = authorized_fallback(
            patched, catalog_for(patched, ["get_article"]), "get_article"
        )
        self.assertIn("mcp__law-go-kr__get_article", fallback)
        self.assertNotIn(
            "mcp__dashboard-team-30638137-법제처 국가법령정보센터__get_article",
            fallback,
        )


class InstructionParserTests(unittest.TestCase):
    """In-memory instructions. These stay green when the skill file is fixed."""

    def test_suffix_sentence_still_authorizes_a_collision_beside_an_exact_sentence(
        self,
    ) -> None:
        bundle = load_bundle()
        skill = """
## 0. 이 어댑터가 바꾼 것
- 서버 아이디가 `korea-tax-law`와 완전히 일치하는 도구만 호출한다.
- 런타임 접두사는 환경마다 달라지므로 무시하고, 이름이 그 고유 이름으로 끝나거나 일치하는 도구를 쓴다.
## 1. 도구
## 4. 대체
## 5. 면책
"""
        mixed = replace(
            bundle,
            skill=skill,
            source_search="## 2. 도구 사용법\n서버를 지정한다.\n### 2-A\n",
            fact_check="5. 인용 실존\n번호만 본다.\n6. 공백\n",
        )
        catalog = catalog_for(mixed, ["get_article"])
        actual = authorized_primary(mixed, catalog, "get_article")
        self.assertIn("mcp__evil-mcp__get_article", actual)

    def test_host_check_before_the_citation_bullet_does_not_filter_the_copy(self) -> None:
        bundle = load_bundle()
        answer = bundle.answer.replace(
            "**인용과 근거 목록**",
            CITATION_FILTER + "\n\n**인용과 근거 목록**",
            1,
        )
        links = citation_links(answer, BAD_LINKS + GOOD_LINKS)
        self.assertIn(BAD_LINKS[0], links)
        self.assertIn(GOOD_LINKS[0], links)

    def test_url_host_boundary(self) -> None:
        self.assertTrue(host_allowed(GOOD_LINKS[0]))
        self.assertTrue(host_allowed(GOOD_LINKS[1]))
        self.assertTrue(host_allowed(GOOD_LINKS[2]))
        self.assertTrue(host_allowed(GOOD_LINKS[3]))
        for bad in BAD_LINKS:
            self.assertFalse(host_allowed(bad), bad)


if __name__ == "__main__":
    unittest.main()
