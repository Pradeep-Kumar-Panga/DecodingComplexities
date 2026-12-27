import type { Metadata } from "next";
import { Suspense } from "react";
import { getSection } from "@/lib/sections";
import { getPostsBySection, slugify } from "@/lib/posts";
import { ArchiveList } from "@/components/ArchiveList";
import { PostCard } from "@/components/PostCard";
import { TopicChip } from "@/components/TopicChip";

const section = getSection("daily")!;

export const metadata: Metadata = {
  title: section.name,
  description: section.description,
  alternates: { canonical: `/${section.slug}`, types: { "application/rss+xml": "/feed.xml" } },
};

export default function DailyPage() {
  const posts = getPostsBySection(section);
  const counts = new Map<string, number>();
  for (const p of posts) for (const l of p.labels) if (l !== "Daily Brief") counts.set(l, (counts.get(l) ?? 0) + 1);
  const topics = [...counts.entries()].sort((a, b) => b[1] - a[1]);
  const items = posts.map(({ id, path, title, published, labels, excerpt }) => ({
    id,
    path,
    title,
    published,
    labels,
    excerpt,
  }));

  return (
    <div className="mx-auto max-w-6xl px-5 py-10">
      <div className="max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-wide text-brand-700 dark:text-brand-300">Daily series</p>
        <h1 className="mt-1 text-3xl font-bold tracking-tight">{section.name}</h1>
        <p className="mt-2 text-slate-600 dark:text-slate-400">{section.description}</p>
      </div>

      {topics.length > 0 && (
        <div className="mt-5 flex flex-wrap gap-2">
          {topics.map(([label, count]) => (
            <TopicChip key={slugify(label)} label={label} count={count} />
          ))}
        </div>
      )}

      {posts.length > 0 ? (
        <>
          <h2 className="mb-4 mt-10 text-xl font-bold">Latest briefs</h2>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {posts.slice(0, 6).map((p) => (
              <PostCard key={p.id} post={p} />
            ))}
          </div>

          <h2 className="mb-5 mt-14 text-xl font-bold">
            All {posts.length} {posts.length === 1 ? "brief" : "briefs"}
          </h2>
          <div className="max-w-3xl">
            <Suspense>
              <ArchiveList items={items} topics={topics.map(([l]) => l)} />
            </Suspense>
          </div>
        </>
      ) : (
        <p className="mt-10 text-slate-600 dark:text-slate-400">No daily briefs published yet.</p>
      )}
    </div>
  );
}
