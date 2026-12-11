// 의존성 없는 구조 검증. 원본 복사본(upstream/)은 건드리지 않고 이 저장소가 직접 쓴 파일만 본다.
// 쓰임: node scripts/validate-plugin.mjs  (주간 upstream-sync 워크플로가 검증 단계에서 실행한다)
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";

const SKIP = new Set([".git", "node_modules", "upstream"]);
const errors = [];
const fail = (msg) => errors.push(msg);

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    if (SKIP.has(name)) continue;
    const full = path.join(dir, name);
    if (statSync(full).isDirectory()) walk(full, out);
    else out.push(full);
  }
  return out;
}

function readJson(file) {
  try {
    return JSON.parse(readFileSync(file, "utf8"));
  } catch (error) {
    fail(`${file}: JSON 파싱 실패 (${error.message})`);
    return null;
  }
}

const files = walk(".");
let plugins = 0;
let skills = 0;
let servers = 0;

for (const file of files) {
  const base = path.basename(file);
  if (base === "plugin.json") {
    plugins += 1;
    const json = readJson(file);
    if (json) {
      for (const key of ["name", "description"]) {
        if (typeof json[key] !== "string" || !json[key].trim()) fail(`${file}: ${key} 없음`);
      }
    }
  } else if (base === "marketplace.json") {
    const json = readJson(file);
    for (const entry of json?.plugins ?? []) {
      const dir = path.resolve(path.dirname(path.dirname(file)), entry.source ?? "");
      if (!entry.source || !existsSync(dir)) fail(`${file}: 플러그인 ${entry.name} 경로(${entry.source})가 없음`);
    }
  } else if (base === "mcp.json") {
    const json = readJson(file);
    for (const [name, server] of Object.entries(json?.mcpServers ?? {})) {
      servers += 1;
      if (!server.command && !server.url) fail(`${file}: 서버 ${name}에 command나 url이 없음`);
      if (JSON.stringify(server).match(/sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}/)) fail(`${file}: 비밀값처럼 보이는 문자열`);
    }
  } else if (base === "SKILL.md" && !file.includes(`${path.sep}references${path.sep}`)) {
    skills += 1;
    const text = readFileSync(file, "utf8");
    const match = text.match(/^---\r?\n([\s\S]*?)\r?\n---/);
    if (!match) {
      fail(`${file}: frontmatter 없음`);
      continue;
    }
    const name = match[1].match(/^name:\s*(.+)$/m)?.[1]?.trim();
    if (!name) fail(`${file}: frontmatter에 name 없음`);
    else if (name !== path.basename(path.dirname(file))) fail(`${file}: name(${name})과 폴더 이름이 다름`);
    if (!/^description:/m.test(match[1])) fail(`${file}: frontmatter에 description 없음`);
  }
}

if (plugins === 0) fail("plugin.json을 찾지 못함");
if (skills === 0) fail("SKILL.md를 찾지 못함");

// 기록된 원본 SHA가 40자리 16진수이고 UPSTREAM.md에도 적혀 있어야 한다.
const upstreamDir = "upstream";
if (existsSync(upstreamDir)) {
  const shaFiles = readdirSync(upstreamDir).filter((n) => n === "SHA" || n.endsWith(".SHA"));
  const doc = existsSync("UPSTREAM.md") ? readFileSync("UPSTREAM.md", "utf8") : "";
  if (shaFiles.length === 0) fail("upstream/ 아래에 SHA 파일이 없음");
  for (const n of shaFiles) {
    const sha = readFileSync(path.join(upstreamDir, n), "utf8").trim();
    if (!/^[0-9a-f]{40}$/.test(sha)) fail(`upstream/${n}: 40자리 SHA가 아님`);
    else if (!doc.includes(sha)) fail(`upstream/${n}: UPSTREAM.md에 같은 SHA가 없음`);
  }
}

if (errors.length) {
  console.error(errors.map((e) => `- ${e}`).join("\n"));
  process.exit(1);
}
console.log(JSON.stringify({ ok: true, plugins, skills, mcpServers: servers }));
