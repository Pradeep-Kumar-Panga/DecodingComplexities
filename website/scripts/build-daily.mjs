// Builds Daily Brief posts from Content/DailyBlog/<YYYY-MM-DD-slug>/draft.src.html
// into website/content/posts/YYYY-MM-<slug>.json.
//
// Features:
// - Reads JSON frontmatter from leading <!-- { ... } --> comment
// - Enforces "Daily Brief" label and dc-daily-<date>-<slug> id (preserved by migrate-blogger.mjs)
// - Expands <pyfile src="script/foo.py" /> by running python3, Shiki-highlighting code, and embedding exact stdout
// - Highlights any inline <pre data-role="code" data-lang="..."><code>...</code></pre> blocks with Shiki (github-dark)
// - Adds deterministic heading IDs, extracts headings list, and computes readingMinutes (prose words / 220)
// - Verifies coverImage exists under website/public/ when provided
//
// Usage:
//   node scripts/build-daily.mjs                    # build all draft.src.html folders
//   node scripts/build-daily.mjs 2026-12-28-my-post # build a single brief folder
import { existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import * as cheerio from "cheerio";
import { createHighlighter } from "shiki";

const websiteRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const repoRoot = path.resolve(process.env.WORKSPACE_ROOT ?? path.join(websiteRoot, ".."));
const dailyRoot = path.join(repoRoot, "Content/DailyBlog");
const postsDir = path.join(websiteRoot, "content/posts");

const escHtml = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const slugifyHeading = (s) =>
  s
    .toLowerCase()
    .replace(/&[a-z]+;/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");

const highlighter = await createHighlighter({
  themes: ["github-dark"],
  langs: ["python", "bash", "json", "typescript", "javascript", "sql"],
});
const SUPPORTED_LANGS = new Set(["python", "bash", "json", "typescript", "javascript", "sql"]);

function highlight(code, lang) {
  if (!SUPPORTED_LANGS.has(lang)) return escHtml(code);
  const { tokens } = highlighter.codeToTokens(code, { lang, theme: "github-dark" });
  return tokens
    .map((line) => line.map((t) => `<span style="color:${t.color}">${escHtml(t.content)}</span>`).join(""))
    .join("\n");
}

function buildFolder(folder) {
  const folderDir = path.join(dailyRoot, folder);
  const srcPath = path.join(folderDir, "draft.src.html");
  if (!existsSync(srcPath)) return false;

  const raw = readFileSync(srcPath, "utf8");
  const metaMatch = raw.match(/^<!--\s*([\s\S]*?)\s*-->/);
  if (!metaMatch) throw new Error(`${folder}: draft.src.html must begin with a <!-- { ... } --> JSON metadata block`);

  const meta = JSON.parse(metaMatch[1]);
  for (const key of ["slug", "date", "title", "labels", "excerpt"]) {
    if (!meta[key] || (Array.isArray(meta[key]) && meta[key].length === 0)) {
      throw new Error(`${folder}: missing required metadata field "${key}"`);
    }
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(meta.date)) {
    throw new Error(`${folder}: "date" must be YYYY-MM-DD (got "${meta.date}")`);
  }
  if (!Array.isArray(meta.labels) || !meta.labels.includes("Daily Brief")) {
    throw new Error(`${folder}: "labels" must include "Daily Brief"`);
  }
  if (meta.coverImage) {
    const imgPath = path.join(websiteRoot, "public", meta.coverImage.replace(/^\//, ""));
    if (!existsSync(imgPath)) {
      throw new Error(`${folder}: coverImage not found at ${imgPath}`);
    }
  }

  let body = raw.replace(/^<!--[\s\S]*?-->\s*/, "").trim();

  // Expand <pyfile src="script/example.py" /> (or with data-no-run="true")
  body = body.replace(/<pyfile\s+([^>]*?)\/?\s*>/g, (_, attrs) => {
    const srcAttr = attrs.match(/src="([^"]+)"/)?.[1];
    if (!srcAttr) throw new Error(`${folder}: <pyfile> requires a src="..." attribute`);
    const scriptPath = path.resolve(folderDir, srcAttr);
    if (!existsSync(scriptPath)) throw new Error(`${folder}: <pyfile> script not found: ${scriptPath}`);
    const noRun = /data-no-run="true"/.test(attrs);
    const code = readFileSync(scriptPath, "utf8").trimEnd();
    const codeBlock = `<pre data-role="code" data-lang="python"><code>${highlight(code, "python")}</code></pre>`;
    if (noRun) return codeBlock;

    const run = spawnSync("python3", [scriptPath], { encoding: "utf8", cwd: repoRoot });
    if (run.status !== 0) {
      throw new Error(`${folder}: python3 ${srcAttr} failed (exit ${run.status}):\n${run.stderr}`);
    }
    const out = run.stdout.trimEnd();
    return out ? `${codeBlock}\n<pre data-role="output"><code>${escHtml(out)}</code></pre>` : codeBlock;
  });

  const $ = cheerio.load(body, null, false);

  // Highlight any inline <pre data-role="code" data-lang="..."> blocks not already highlighted
  $('pre[data-role="code"] > code').each((_, el) => {
    if ($(el).find("span[style]").length > 0) return;
    const lang = $(el).parent().attr("data-lang") ?? "";
    const code = $(el).text().trimEnd();
    $(el).html(highlight(code, lang));
  });

  // Add stable IDs and extract headings (level 2 and 3)
  const usedIds = new Set();
  const headings = [];
  $("h2, h3").each((_, el) => {
    const text = $(el).text().trim();
    let id = $(el).attr("id") || slugifyHeading(text);
    const base = id || "section";
    let n = 2;
    while (usedIds.has(id)) id = `${base}-${n++}`;
    usedIds.add(id);
    $(el).attr("id", id);
    const level = el.tagName.toLowerCase() === "h3" ? 3 : 2;
    headings.push({ id, text, level });
  });

  const html = $.html().trim();
  const proseOnly = html
    .replace(/<pre[\s\S]*?<\/pre>/g, " ")
    .replace(/<[^>]+>/g, " ")
    .replace(/&[a-z]+;/g, " ");
  const words = proseOnly.trim().split(/\s+/).filter(Boolean).length;
  const readingMinutes = Math.max(1, Math.round(words / 220));

  const [year, month] = meta.date.split("-");
  const published = meta.published ?? `${meta.date}T01:30:00Z`;
  const post = {
    id: `dc-daily-${meta.date}-${meta.slug}`,
    year,
    month,
    slug: meta.slug,
    path: `/${year}/${month}/${meta.slug}.html`,
    title: meta.title,
    published,
    updated: meta.updated ?? published,
    labels: meta.labels,
    excerpt: meta.excerpt,
    readingMinutes,
    youtubeId: null,
    youtubeThumb: false,
    coverImage: meta.coverImage ?? null,
    headings,
    html,
  };

  const outPath = path.join(postsDir, `${year}-${month}-${meta.slug}.json`);
  writeFileSync(outPath, JSON.stringify(post));
  console.log(`Built ${path.relative(repoRoot, outPath)} (${words} prose words, ${readingMinutes} min read, ${headings.length} headings)`);
  return true;
}

const args = process.argv.slice(2);
const targets =
  args.length > 0
    ? args
    : existsSync(dailyRoot)
      ? readdirSync(dailyRoot, { withFileTypes: true })
          .filter((d) => d.isDirectory())
          .map((d) => d.name)
          .sort()
      : [];

let built = 0;
for (const folder of targets) {
  if (buildFolder(folder)) built++;
}
console.log(`Daily briefs built: ${built}`);
