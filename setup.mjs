#!/usr/bin/env node
// Installs or updates these skills for every coding agent found on this computer.
//   node setup.mjs                install or update the skills
//   node setup.mjs --with-rules   also add rules/RULES.md to each agent's global instructions
//   node setup.mjs --no-wiremap   skip WireMap, the code map in wiremap/ (needs uv)
//   node setup.mjs --dry-run      show what would happen, change nothing
// It never touches a skill it did not install, or one that was edited after it was installed.
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const args = process.argv.slice(2);
const unknown = args.filter((a) => !["--with-rules", "--no-wiremap", "--dry-run"].includes(a));
if (unknown.length) { console.error(`Unknown option: ${unknown.join(" ")}`); process.exit(2); }
const dry = args.includes("--dry-run"), withRules = args.includes("--with-rules");

const root = path.dirname(fileURLToPath(import.meta.url));
const home = os.homedir();
const agents = [
  { name: "Claude Code", dir: ".claude", skills: ".claude/skills", rules: ".claude/CLAUDE.md" },
  { name: "Codex", dir: ".codex", skills: ".codex/skills", rules: ".codex/AGENTS.md" },
  { name: "Antigravity", dir: ".gemini/config", skills: ".gemini/config/skills", rules: ".gemini/config/GEMINI.md" },
].filter((a) => fs.existsSync(path.join(home, a.dir)));
if (!agents.length) { console.error("Found no Claude Code, Codex or Antigravity on this computer. Open one of them once, then run this again."); process.exit(1); }

const MARK = ".installed-by-subagent-delegate";
const BEGIN = "<!-- BEGIN subagent-delegate rules -->", END = "<!-- END subagent-delegate rules -->";
const files = (dir, base = dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
  e.isDirectory() ? files(path.join(dir, e.name), base) : e.name === MARK ? [] : [path.relative(base, path.join(dir, e.name)).replace(/\\/g, "/")]).sort();
const hash = (dir) => {
  const h = createHash("sha256");
  for (const f of files(dir)) h.update(f + "\0").update(fs.readFileSync(path.join(dir, f), "utf8").replace(/\r\n/g, "\n") + "\0");
  return h.digest("hex");
};

const skillNames = fs.readdirSync(path.join(root, "skills"));
for (const agent of agents) {
  const done = { installed: [], updated: [], "already up to date": [] }, kept = [];
  for (const skill of skillNames) {
    const from = path.join(root, "skills", skill), to = path.join(home, agent.skills, skill), mark = path.join(to, MARK);
    const present = fs.lstatSync(to, { throwIfNoEntry: false });
    if (present) {
      const ours = !present.isSymbolicLink() && fs.existsSync(mark);
      if (!ours) { kept.push(`${skill} (you already had one)`); continue; }
      if (fs.readFileSync(mark, "utf8").trim() !== hash(to)) { kept.push(`${skill} (you edited it)`); continue; }
      if (hash(from) === hash(to)) { done["already up to date"].push(skill); continue; }
    }
    if (!dry) {
      if (present) fs.rmSync(to, { recursive: true });
      fs.cpSync(from, to, { recursive: true });
      fs.writeFileSync(mark, hash(to) + "\n");
    }
    done[present ? "updated" : "installed"].push(skill);
  }
  console.log(`\n${agent.name}${dry ? " (dry run, nothing changed)" : ""}`);
  for (const [what, list] of Object.entries(done)) if (list.length) console.log(`  ${what}: ${list.join(", ")}`);
  if (kept.length) console.log(`  left alone: ${kept.join(", ")}`);

  if (withRules) {
    const file = path.join(home, agent.rules);
    const old = fs.existsSync(file) ? fs.readFileSync(file, "utf8") : "";
    const block = `${BEGIN}\n${fs.readFileSync(path.join(root, "rules/RULES.md"), "utf8").replace(/\r\n/g, "\n").trim()}\n${END}`;
    const i = old.indexOf(BEGIN), j = old.indexOf(END);
    const next = i >= 0 && j > i ? old.slice(0, i) + block + old.slice(j + END.length) : `${old.trim() ? old.trimEnd() + "\n\n" : ""}${block}\n`;
    if (!dry && next !== old) fs.writeFileSync(file, next);
    console.log(`  rules: ${next === old ? "already up to date" : "added to"} ${file}`);
  }
}
if (!args.includes("--no-wiremap")) console.log(`\nWireMap${dry ? " (dry run, nothing changed)" : ""}\n  ${wiremap()}`);

function wiremap() {
  const local = path.join(home, ".local/bin", process.platform === "win32" ? "uv.exe" : "uv"); // uv installed moments ago isn't on PATH yet
  const uv = ["uv", local].find((c) => spawnSync(c, ["--version"]).status === 0);
  if (!uv) return "skipped: it needs uv (https://docs.astral.sh/uv/getting-started/installation/). Install uv and run this again.";
  const run = (...a) => spawnSync(uv, a, { encoding: "utf8" });
  const present = /^wiremap /m.test(run("tool", "list").stdout);
  if (present) {
    const receipt = path.join(run("tool", "dir").stdout.trim(), "wiremap", "uv-receipt.toml");
    if (!fs.existsSync(receipt) || !fs.readFileSync(receipt, "utf8").includes("Mirtraxxx/agent-skills")) return "left alone: you already had it";
  }
  if (dry) return present ? "would check for updates" : "would be installed";
  const r = present ? run("tool", "upgrade", "wiremap") : run("tool", "install", "git+https://github.com/Mirtraxxx/agent-skills#subdirectory=wiremap");
  if (r.status !== 0) return `could not be ${present ? "updated" : "installed"}, everything else is fine:\n${(r.stderr || String(r.error)).trim()}`;
  if (!present) run("tool", "update-shell");
  return present ? "up to date" : "installed (open a new terminal to use the wiremap command)";
}
console.log("\nOpen a new chat for the skills to show up.");
