// Copies ~/.agents/RULES.md into every agent's global instruction file, so they all follow the same rules.
//   node sync-rules.mjs           write the copies
//   node sync-rules.mjs --check   only report copies that differ (exit 1 if any do)
// Text outside the markers belongs to that agent and is kept. Agents that aren't installed are skipped.
// A local agent that writes code itself gets the rules without the <!-- cloud-only --> part:
// set LOCAL_AGENT_RULES to its instruction file (default ~/.pi/agent/AGENTS.md).
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
const H = os.homedir();
const BEGIN = "<!-- BEGIN SHARED RULES: edit ~/.agents/RULES.md, then run sync-rules.mjs -->";
const END = "<!-- END SHARED RULES -->";
const LOCAL = process.env.LOCAL_AGENT_RULES || path.join(H, ".pi/agent/AGENTS.md");
const targets = [
  path.join(H, ".claude/CLAUDE.md"),
  path.join(H, ".codex/AGENTS.md"),
  path.join(H, ".gemini/config/GEMINI.md"),
  path.join(H, ".grok/rules/shared-rules.md"),
  LOCAL,
].filter((f) => fs.existsSync(path.dirname(f)));
const rules = fs.readFileSync(path.join(H, ".agents/RULES.md"), "utf8").replace(/\r\n/g, "\n").trim();
if (rules.length > 11500) { console.error(`RULES.md is ${rules.length} characters; Antigravity cuts rule files at 12000.`); process.exit(1); }
const cloudOnly = /<!-- cloud-only -->\n([\s\S]*?)<!-- \/cloud-only -->\n/g;
if (!cloudOnly.test(rules)) { console.error("RULES.md lost its cloud-only markers; the local agent would get the delegation rules."); process.exit(1); }
const block = (text) => `${BEGIN}\n${text}\n${END}`;
const cloudBlock = block(rules.replace(cloudOnly, "$1"));
const localBlock = block(rules.replace(cloudOnly, "").replace(/\n{3,}/g, "\n\n"));
let differs = 0;
for (const f of targets) {
  const wanted = f === LOCAL ? localBlock : cloudBlock;
  const old = fs.existsSync(f) ? fs.readFileSync(f, "utf8") : "";
  const i = old.indexOf(BEGIN), j = old.indexOf(END);
  const next = i >= 0 && j > i ? old.slice(0, i) + wanted + old.slice(j + END.length) : `${old.trim() ? old.trimEnd() + "\n\n" : ""}${wanted}\n`;
  if (next === old) { console.log("same    ", f); continue; }
  if (process.argv.includes("--check")) { console.log("DIFFERS ", f); differs = 1; continue; }
  fs.writeFileSync(f, next);
  console.log("updated ", f);
}
process.exit(differs);
