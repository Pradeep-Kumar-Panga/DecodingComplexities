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
// - Zero-dependency fallback: falls back to built-in tokenizer/parser when node_modules is not installed
//
// Usage:
//   node scripts/build-daily.mjs                    # build all draft.src.html folders
//   node scripts/build-daily.mjs 2026-12-28-my-post # build a single brief folder
import { existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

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

// Attempt to load shiki and cheerio if installed; otherwise use built-in fallbacks.
let shikiHighlighter = null;
try {
  const { createHighlighter } = await import("shiki");
  shikiHighlighter = await createHighlighter({
    themes: ["github-dark"],
    langs: ["python", "bash", "json", "typescript", "javascript", "sql"],
  });
} catch {
  // Graceful fallback when shiki is not installed in the environment
}

let cheerioLib = null;
try {
  cheerioLib = await import("cheerio");
} catch {
  // Graceful fallback when cheerio is not installed in the environment
}

function fallbackHighlightPython(code) {
  // Clean regex-based Python tokenizer using GitHub Dark color palette
  const lines = code.split("\n");
  const highlightedLines = lines.map((line) => {
    // If full line is a comment
    const commentIdx = line.indexOf("#");
    let codePart = line;
    let commentPart = "";
    if (commentIdx !== -1) {
      codePart = line.slice(0, commentIdx);
      commentPart = line.slice(commentIdx);
    }

    // Tokenize strings, numbers, keywords
    let out = escHtml(codePart);

    // Keywords
    out = out.replace(
      /\b(def|return|class|import|from|if|else|elif|for|while|in|and|or|not|is|None|True|False|with|as|try|except|pass|break|continue)\b/g,
      '<span style="color:#F97583">$1</span>'
    );
    // Builtins & types
    out = out.replace(
      /\b(print|len|sum|range|dict|list|set|tuple|int|float|str|bool|deque|random|round|max|min)\b/g,
      '<span style="color:#79B8FF">$1</span>'
    );
    // Function definition names
    out = out.replace(
      /(<span style="color:#F97583">def<\/span>\s+)([A-Za-z0-9_]+)/g,
      '$1<span style="color:#B392F0">$2</span>'
    );
    // Strings in quotes
    out = out.replace(
      /(f?&quot;.*?&quot;|f?&#39;.*?&#39;|f?&quot;&quot;&quot;.*?&quot;&quot;&quot;)/g,
      '<span style="color:#9ECBFF">$1</span>'
    );
    // Numbers
    out = out.replace(/\b(\d+(?:\.\d+)?)\b/g, '<span style="color:#79B8FF">$1</span>');

    if (commentPart) {
      out += `<span style="color:#6A737D">${escHtml(commentPart)}</span>`;
    }
    return out;
  });

  return highlightedLines.join("\n");
}

function fallbackHighlightBash(code) {
  const lines = code.split("\n");
  return lines
    .map((line) => {
      const trimmed = line.trimStart();
      if (trimmed.startsWith("#")) {
        return `<span style="color:#6A737D">${escHtml(line)}</span>`;
      }
      return escHtml(line)
        .replace(
          /(https?:\/\/[^\s]+)/g,
          '<span style="color:#9ECBFF">$1</span>'
        )
        .replace(/(?<![./-])\b(git|cd|python3|npm|node|npx)\b(?![./-])/g, '<span style="color:#F97583">$1</span>');
    })
    .join("\n");
}

function highlight(code, lang) {
  if (shikiHighlighter) {
    const { tokens } = shikiHighlighter.codeToTokens(code, { lang, theme: "github-dark" });
    return tokens
      .map((line) => line.map((t) => `<span style="color:${t.color}">${escHtml(t.content)}</span>`).join(""))
      .join("\n");
  }

  if (lang === "python") return fallbackHighlightPython(code);
  if (lang === "bash") return fallbackHighlightBash(code);
  return escHtml(code);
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

  const usedIds = new Set();
  const headings = [];
  let html = "";

  if (cheerioLib) {
    const $ = cheerioLib.load(body, null, false);

    // Highlight any inline <pre data-role="code" data-lang="..."> blocks not already highlighted
    $('pre[data-role="code"] > code').each((_, el) => {
      if ($(el).find("span[style]").length > 0) return;
      const lang = $(el).parent().attr("data-lang") ?? "";
      const code = $(el).text().trimEnd();
      $(el).html(highlight(code, lang));
    });

    // Add stable IDs and extract headings (level 2 and 3)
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

    html = $.html().trim();
  } else {
    // Built-in parser fallback
    // 1. Highlight inline <pre data-role="code" data-lang="..."><code>...</code></pre>
    body = body.replace(
      /<pre\s+data-role="code"\s+data-lang="([^"]+)"><code>([\s\S]*?)<\/code><\/pre>/g,
      (match, lang, code) => {
        if (code.includes('style="color:')) return match;
        // unescape html before re-highlighting
        const unescaped = code
          .replace(/&amp;/g, "&")
          .replace(/&lt;/g, "<")
          .replace(/&gt;/g, ">")
          .replace(/&quot;/g, '"')
          .replace(/&#39;/g, "'");
        return `<pre data-role="code" data-lang="${lang}"><code>${highlight(unescaped, lang)}</code></pre>`;
      }
    );

    // 2. Extract and assign IDs to h2 and h3
    html = body.replace(/<(h[23])(\s+[^>]*)?>([\s\S]*?)<\/\1>/gi, (match, tag, attrs = "", content) => {
      const text = content.replace(/<[^>]+>/g, "").trim();
      const existingIdMatch = attrs.match(/id="([^"]+)"/);
      let id = existingIdMatch ? existingIdMatch[1] : slugifyHeading(text);
      const base = id || "section";
      let n = 2;
      while (usedIds.has(id)) id = `${base}-${n++}`;
      usedIds.add(id);

      const level = tag.toLowerCase() === "h3" ? 3 : 2;
      headings.push({ id, text, level });

      if (existingIdMatch) {
        return match;
      }
      return `<${tag} id="${id}"${attrs}>${content}</${tag}>`;
    });
  }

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
