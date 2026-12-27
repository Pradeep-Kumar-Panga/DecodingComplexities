# Daily Blog Blueprint & Homepage Plan

Status: **Draft Plan** (branch: `daily-blog/2026-12-27-day-one`)

This document captures the **post structure, voice, Python-code convention, and homepage/site changes** needed to run a daily AI/ML, LLM/Agents, and emerging tech blog on `Decoding Complexities` (`pradeeppanga.com`).

---

## 1. Existing Post Format & Style Spec (Daily Posts Match This)

### File & JSON schema
Each daily post lives directly in `website/content/posts/YYYY-MM-<slug>.json` and matches the `Post` type in `website/src/lib/posts.ts`:

```json
{
  "id": "dc-daily-2026-12-27-<slug>",
  "year": "2026",
  "month": "12",
  "slug": "<slug>",
  "path": "/2026/12/<slug>.html",
  "title": "Clear, Specific Title",
  "published": "2026-12-27T04:00:00Z",
  "updated": "2026-12-27T04:00:00Z",
  "labels": ["Daily Brief", "LLM", "Artificial Intelligence"],
  "excerpt": "1-2 crisp sentences (~120-160 chars) summarizing the core finding with concrete numbers.",
  "readingMinutes": 5,
  "youtubeId": null,
  "youtubeThumb": false,
  "coverImage": null,
  "headings": [
    { "id": "section-slug", "text": "Section Heading", "level": 2 }
  ],
  "html": "<article>...</article>"
}
```

Notes:
- `website/scripts/migrate-blogger.mjs` now skips deleting any `.json` file in `website/content/posts/` whose `id` starts with `"dc-daily-"`, so running `/publish-lesson` will not delete daily briefs.
- Do not hand-maintain highlighted HTML, `headings`, and `readingMinutes` long-term: before scaling past Day 1, adopt a `.src.html` source pipeline (similar to `website/scripts/build-lessons.mjs`) that compiles daily briefs into `website/content/posts/*.json`.
- `readingMinutes` follows the repo formula: `Math.max(1, Math.round(words / 220))`.
- Use `shiki` with the `github-dark` theme for Python code blocks so syntax colors match existing posts identically.
- `path` is automatically routed by `website/src/app/[year]/[month]/[slug]/page.tsx` and included in `sitemap.xml` / `/feed.xml`.

### HTML conventions (matching `website/src/app/globals.css`)
- Wrap body in `<article>` with `<div>` blocks under each `<h2 id="...">`.
- Highlight key insights sparingly with `<b>...</b>` (typically 1 punchy takeaway sentence per major section).
- Python code blocks:
  - Code: `<pre data-role="code" data-lang="python"><code>...</code></pre>` (Shiki `github-dark` spans; auto-gets copy button via `CopyCodeButtons`).
  - Output: `<pre data-role="output"><code>...</code></pre>` (styled automatically with the light-blue left accent bar and `"OUTPUT"` label).
- Optional deeper notes/math derivations: `<details><summary>...</summary>...</details>`.
- Math (when helpful): KaTeX `.math-display` / `.math-inline`.
- **Cover image / summary illustration (recommended for every daily brief):**
  - Save a `16:9` asset under `website/public/images/daily/<slug>-cover.jpg` (or `.png`) and set `"coverImage": "/images/daily/<slug>-cover.jpg"` so it automatically appears on the **homepage hero**, **`/daily` cards**, and **`Keep reading` cards**.
  - Reuse it inside a `<figure>` + `<figcaption>` in `## Summary` so readers see the visual takeaway inside the post as well.
  - Design rule: use **text-free editorial/conceptual art** for generated images (avoids garbled AI text and stays legible at thumbnail size); use Python/SVG charts when showing exact measured numbers.

### Voice & Narrative Arc (matching `KVCache`, `Top-k`, `RAG Chunking`, `MCP Docstrings`)
1. **Concrete opening hook** (2–3 short paragraphs) — start with a real intuition or surprising observation, define jargon immediately in parentheses, state the core thesis in bold.
2. **What actually happens / The mechanism** — break the paper or announcement into clear pieces, plain English, no hype.
3. **The concrete numbers** — distinguish clearly between (a) what the primary paper/lab actually measured, and (b) what our illustrative toy Python script computes.
4. **Honest caveats / Trade-offs** — never pretend a trick or paper solves everything; note assumptions, limits, or where an idea doesn't apply.
5. **Python walkthrough (whenever relevant)** — include a focused, rerunnable script that makes the core mechanism tangible (no API keys, deterministic seed, minimal dependencies: Python stdlib or NumPy).
   - Store under `Content/DailyBlog/YYYY-MM-DD-<slug>/script/<script_name>.py`
   - Link in `## Get the Code` to `https://github.com/Pradeep-Kumar-Panga/DecodingComplexities/blob/main/Content/DailyBlog/YYYY-MM-DD-<slug>/script/<script_name>.py`
   - Paste exact captured stdout into `<pre data-role="output"><code>...</code></pre>`.
6. **## Summary** — concise 3–5 sentence recap that stands alone.
7. **## Sources** — link directly to primary arXiv paper / official lab blog (with publication date).

---

## 2. Homepage & Site Modifications Plan

### Why the current homepage breaks under daily posting
1. **Homepage takeover (`website/src/app/page.tsx`):** Today the homepage pulls `1 + 4 + 6 = 11` posts straight from `getLatestPosts()`. At 1 post/day, in **11 days** daily news/papers push every evergreen tutorial (ML, Math, Python, IBM i) off the homepage.
2. **Silent `ibm-i` fallback (`website/src/lib/sections.ts:39`):**
   ```ts
   const slug = post.labels.some((l) => ML_LABELS.has(l)) ? "ml-and-math" : post.labels.includes("Python") ? "python" : "ibm-i";
   ```
   A daily post about quantum computing, chips, robotics, or biotech without an `ML_LABELS` tag will silently land in **IBM i**.
3. **Series navigation (`website/src/lib/posts.ts:92`):** `primaryTopic()` picks the *most-frequent label across the whole site*. So on a daily post tagged `["Daily Brief", "LLM", "Artificial Intelligence"]`, the bottom `← Earlier in / Later in →` links would follow `Machine Learning` / `Artificial Intelligence` instead of stepping day-by-day through daily briefs.

### Proposed Site Changes (File-by-File)

| File | Change | Why |
|---|---|---|
| `website/src/lib/sections.ts` | Add a `"daily"` section (`slug: "daily"`, `name: "Daily Briefs"`, `short: "Daily"`, description covering AI/ML, LLM/Agents, papers & emerging tech). Add `isDailyPost(post)` checking `post.labels.includes("Daily Brief")`. Route daily posts to `daily` *first* (before `ml-and-math` / `python` / `ibm-i`) so non-ML tech never falls into IBM i. | Keeps daily content cleanly separated without migrating 200+ existing JSON files. |
| `website/src/lib/feed.ts` | Added `getLatestDailyPosts()` and `getLatestEvergreenPosts()` alongside `getLatestPosts()`. `/feed.xml` stays backed by `getLatestPosts()` so it includes daily briefs. | Lets the homepage separate daily briefs and evergreen guides while keeping RSS unified. |
| `website/src/app/page.tsx` | Restructure top-to-bottom (details below): Hero with `Daily briefs` CTA → `Today's Daily Brief` (3/5) + `Recent daily briefs` rail (2/5, next 5 days) → `Latest guides & tutorials` (3–6 cards from `getLatestEvergreenPosts()`) → `New here? Start here` → `Most read` → `Browse by subject` → `Browse by topic`. | Returning daily readers see today's brief above the fold; evergreen tutorials & courses remain visible and never get buried. |
| `website/src/app/daily/page.tsx` *(built)* | Dedicated `/daily` archive page displaying daily briefs newest-first with topic chips and searchable `ArchiveList`. Grouping by month and source-type filters (Paper, Big Tech, Agents, Emerging Tech) are **deferred**. | Gives the daily blog a permanent home URL (`pradeeppanga.com/daily`) to share and bookmark. |
| `website/src/components/SiteHeader.tsx` | Automatically picks up `Daily` from `SECTIONS`. | One-click access from every page. |
| `website/src/components/PostCover.tsx` | Added `daily` gradient style in `COVER_STYLE` for fallback cards when `coverImage` is null. | Clean visual identity even without custom art. |
| `website/src/components/SectionCards.tsx` | Updated grid to `sm:grid-cols-2 lg:grid-cols-4` with singular/plural post wording and non-wrapping counts. | Balanced 4-column desktop layout. |
| `website/src/components/PostView.tsx` | For `isDailyPost(post)`: shows a `"Daily Brief · Research & Engineering"` badge above the title, uses sequential `← Earlier / Later →` navigation ordered by `getLatestDailyPosts()`, and shows breadcrumb `Home / Daily`. | Proper sequential browsing across daily posts. |
| `website/src/app/blog/page.tsx` | No change needed — `/blog` keeps showing all posts with `"Daily Brief"` available as a topic filter in `ArchiveList`. | Full searchable archive stays intact. |
| `website/src/app/sitemap.ts` | Automatically picks up `/daily` from `SECTIONS` and daily posts from `getAllPosts()`. | Ensures search indexing of the new hub. |

### Proposed Homepage Wireframe

```text
┌──────────────────────────────────────────────────────────┐
│ Hero: Tagline + short description                        │
│ [ Daily briefs ] [ AI & ML ] [ Python ] [ IBM i ]        │
├──────────────────────────────┬───────────────────────────┤
│ LATEST DAILY BRIEF (3/5)     │ RECENT DAILY BRIEFS (2/5) │
│  • 16:9 cover illustration   │  • Previous daily briefs  │
│  • Date · X min read         │    (backfilled with       │
│  • Title + excerpt           │     recent posts while    │
│  • Read the brief →          │     daily volume grows)   │
│                              │  All briefs →             │
├──────────────────────────────┴───────────────────────────┤
│ Latest guides & tutorials (evergreen, 6 PostCards)       │
│   (never buried by daily posts)   Browse all posts →     │
├──────────────────────────────────────────────────────────┤
│ New here? Start here (courses & learning paths)          │
├──────────────────────────────────────────────────────────┤
│ Most read (AI/ML & Math | Python | IBM i)                │
├──────────────────────────────────────────────────────────┤
│ Browse by subject (Daily | ML & Math | Python | IBM i)   │
├──────────────────────────────────────────────────────────┤
│ Browse by topic (topic chips)                            │
└──────────────────────────────────────────────────────────┘
```

### Label Strategy for Dual-Categorization
Every daily post gets `"Daily Brief"` **plus** 1–2 subject tags (e.g. `["Daily Brief", "LLM", "Artificial Intelligence"]` or `["Daily Brief", "Cryptography"]`):
- Because `sectionOf()` checks `Daily Brief` first, it always routes to `/daily` (even for non-ML topics like Quantum or Chips).
- Because it *also* carries `"LLM"` / `"RAG"` / `"Cryptography"`, it still shows up in topic pages (`/topics/llm`), `Keep reading` related matches, and the Cryptography hub (`hubs.ts`).

---

## 3. Settled Decisions (Day 1)

1. **Homepage top section:** **Latest daily brief** takes the featured 3/5 hero slot; evergreen tutorials sit separately in **Latest guides & tutorials** below.
2. **RSS feed (`/feed.xml`):** Includes daily briefs alongside evergreen standalone posts.
3. **Section card layout:** 4-column desktop grid (`Daily Briefs`, `Machine Learning & Math`, `Python`, `IBM i`).
4. **Cross-listing on `/ml-and-math`:** Not cross-listed — daily briefs live under `/daily` (and still appear on shared `/topics/*` pages and hubs).
5. **Post badge:** Every brief currently shows the uniform `"Daily Brief · Research & Engineering"` badge.
6. **Day 1 post:** *HarnessTax* (`arXiv:2612.05657`) with `harness_tax_sim.py` and `harness-tax-cover.jpg`.

## 4. Day 2+ Automation & Deferred Items

- **Built (`chore/daily-brief-pipeline`):**
  - `website/scripts/build-daily.mjs` compiles `Content/DailyBlog/<YYYY-MM-DD-slug>/draft.src.html` (with `<pyfile src="..." />` auto-run + Shiki `github-dark` highlighting + `dc-daily-` ID guard + `coverImage` check) into `website/content/posts/YYYY-MM-<slug>.json`.
  - `Content/DailyBlog/2026-12-27-harness-tax/draft.src.html` backfilled for Day 1.
  - `Content/DailyBlog/carryover.md` keeps a capped pool (max 5 items, 14-day expiry) compared fresh each day.
  - Reusable skills: **`daily-brief-publish`** (Option A: scan → rank vs. carryover → skip if weak → draft → build & verify locally → draft PR with Claim Verification Table) and **`daily-brief-review`** (explicit Day-1-derived pre-PR review checklist).
  - Daily schedule: **7:00 AM IST** (`0 7 * * *`, `Asia/Kolkata`).
- **Deferred:**
  - `/daily` archive enhancements: month grouping, source-type filters (Paper / Big Tech / Agents / Emerging Tech), and per-type badge labels.
  - External plan alignment: record the daily series decision in external `current-plan.md` (not stored in this repository) so future sessions and `/publish-lesson` stay aligned.
