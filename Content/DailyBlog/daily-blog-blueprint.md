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
- **Do not run** `website/scripts/migrate-blogger.mjs` for daily posts — it overwrites `website/content/posts/` from the local Blogger export.
- `readingMinutes` follows the repo formula: `Math.max(1, Math.round(words / 220))`.
- Use `shiki` with the `github-dark` theme for Python code blocks so syntax colors match existing posts identically.
- `path` is automatically routed by `website/src/app/[year]/[month]/[slug]/page.tsx` (or equivalent dynamic route) and included in `sitemap.xml` / RSS.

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
| `website/src/lib/feed.ts` | Add `getLatestDailyPosts()` and `getLatestEvergreenPosts()` alongside `getLatestPosts()`. Decide whether `/feed.xml` includes both or stays evergreen-only (plus add `/daily/feed.xml`). | Lets the homepage and RSS treat daily briefs and evergreen guides independently. |
| `website/src/app/page.tsx` | Restructure top-to-bottom (details below): Hero with `Daily briefs` CTA → `Today's Daily Brief` (3/5) + `Recent daily briefs` rail (2/5, next 5 days) → `Latest guides & tutorials` (3–6 cards from `getLatestEvergreenPosts()`) → `New here? Start here` → `Most read` → `Browse by subject` → `Browse by topic`. | Returning daily readers see today's brief above the fold; evergreen tutorials & courses remain visible and never get buried. |
| `website/src/app/daily/page.tsx` *(new)* | Dedicated `/daily` archive page displaying daily briefs newest-first, grouped by month, with simple label/type filter (Paper, Big Tech, Agents, Emerging Tech). | Gives the daily blog a permanent home URL (`pradeeppanga.com/daily`) to share and bookmark. |
| `website/src/components/SiteHeader.tsx` | Add `Daily` in the top nav (auto-included if it lives in `SECTIONS`, or placed right before `ML & Math`). | One-click access from every page. |
| `website/src/components/PostCover.tsx` | Add `daily` gradient style in `COVER_STYLE` (distinct from ML/Python/IBM i) and optionally render a short `"Daily Brief · Dec 27"` pill so daily cards look instantly recognizable without requiring custom cover images every day. | Zero daily asset bottleneck while keeping visual polish high. |
| `website/src/components/SectionCards.tsx` | Adjust grid from `md:grid-cols-3` to `sm:grid-cols-2 lg:grid-cols-4` (or keep 3 evergreen cards + a sleek banner card for Daily Briefs). | Avoids an orphan 4th card on desktop. |
| `website/src/components/PostView.tsx` | For `isDailyPost(post)`: show a `"Daily Brief"` pill above the title, use `← Previous brief / Next brief →` ordered by `getLatestDailyPosts()` instead of `primaryTopic()`, and include a compact breadcrumb (`Home / Daily`). | Proper sequential browsing across daily posts and cleaner context for readers landing from search/social. |
| `website/src/app/blog/page.tsx` | No breaking change needed — `/blog` keeps showing all posts with `"Daily Brief"` available as a topic filter in `ArchiveList`. | Full searchable archive stays intact. |
| `website/src/app/sitemap.ts` | Add `/daily` (individual posts are already auto-discovered from `getAllPosts()`). | Ensures search indexing of the new hub. |

### Proposed Homepage Wireframe

```text
┌──────────────────────────────────────────────────────────┐
│ Hero: Tagline + short description                        │
│ [ Today's Daily Brief ] [ AI & ML ] [ Python ] [ IBM i ] │
├──────────────────────────────┬───────────────────────────┤
│ TODAY'S DAILY BRIEF (3/5)    │ RECENT DAILY BRIEFS (2/5) │
│  • Gradient cover + badge    │  • Day -1 brief           │
│  • Date · X min read · tags  │  • Day -2 brief           │
│  • Title + excerpt           │  • Day -3 brief           │
│  • Read brief →              │  • Day -4 brief           │
│                              │  • Day -5 brief           │
│                              │  All daily briefs →       │
├──────────────────────────────┴───────────────────────────┤
│ Latest guides & tutorials (evergreen, 3-6 PostCards)     │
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
- Wait: check `website/src/lib/sections.ts` and `getPostsBySection()` — if someone visits `/ml-and-math`, do you want daily AI briefs to also appear in a small `"Recent AI Daily Briefs"` strip there, or keep `/ml-and-math` strictly evergreen? Easy toggle either way.

---

## 3. Small Open Decisions Before Implementing

1. **Homepage top section:** Should **Daily Brief** take the featured hero slot (as sketched above), or should evergreen posts stay featured with Daily Briefs as a strip underneath?
2. **RSS feed (`/feed.xml`):** Include daily briefs in the main feed, or offer a separate `/daily/feed.xml`?
3. **Section card layout:** 4-column grid (`Daily`, `ML & Math`, `Python`, `IBM i`) or keep 3 subject cards + a separate Daily Brief callout bar?
4. **Cross-listing:** Should AI/LLM daily briefs also appear in a compact section on `/ml-and-math`?
5. **Day 1 topic confirmation:** Ready to draft **#1 *HarnessTax* (`arXiv:2612.05657`)** with a companion Python cost-simulation script (`Content/DailyBlog/2026-12-27-harness-tax/script/harness_tax_sim.py`), or prefer a different pick from `2026-12-27-topic-shortlist.md`?
