import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { COURSES, getCourse } from "@/lib/courses";
import { getSection } from "@/lib/sections";

type Props = { params: Promise<{ id: string; module: string }> };

export const dynamicParams = false;

export const generateStaticParams = () =>
  COURSES.flatMap((c) => c.modules.filter((m) => m.slug && m.goal).map((m) => ({ id: c.id, module: m.slug! })));

async function load(params: Props["params"]) {
  const { id, module } = await params;
  const course = getCourse(id);
  const mod = course?.modules.find((m) => m.slug === module && m.goal);
  return course && mod ? { course, mod, index: course.modules.indexOf(mod) } : null;
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const found = await load(params);
  if (!found) return {};
  const { course, mod } = found;
  return {
    title: `${mod.title}: ${course.title}`,
    description: mod.goal,
    alternates: { canonical: `/courses/${course.id}/modules/${mod.slug}` },
  };
}

export default async function Page({ params }: Props) {
  const found = await load(params);
  if (!found) notFound();
  const { course, mod, index } = found;
  const section = getSection(course.section)!;

  return (
    <div className="mx-auto max-w-3xl px-5 py-10">
      <nav aria-label="Breadcrumb" className="mb-4 text-sm text-slate-500 dark:text-slate-400">
        <Link href="/" className="hover:text-brand-700">Home</Link>
        <span className="mx-2">/</span>
        <Link href={`/${section.slug}`} className="hover:text-brand-700">{section.short}</Link>
        <span className="mx-2">/</span>
        <Link href={`/courses/${course.id}`} className="hover:text-brand-700">{course.title}</Link>
      </nav>
      <p className="text-xs font-semibold uppercase tracking-wide text-brand-700 dark:text-brand-300">
        Module {index + 1} · {mod.lessons.length} {mod.lessons.length === 1 ? "lesson" : "lessons"} so far
      </p>
      <h1 className="mt-1 text-3xl font-bold tracking-tight">{mod.title}</h1>

      <h2 className="mb-2 mt-8 text-lg font-bold">Goal</h2>
      <p>{mod.goal}</p>

      {mod.outcomes && (
        <>
          <h2 className="mb-2 mt-8 text-lg font-bold">After this module you can</h2>
          <ul className="list-disc space-y-2 pl-5">
            {mod.outcomes.map((o) => <li key={o}>{o}</li>)}
          </ul>
        </>
      )}

      <h2 className="mb-3 mt-8 text-lg font-bold">Lessons</h2>
      <ol className="space-y-2">
        {mod.lessons.map(({ number, post }) => (
          <li key={post.id} className="flex gap-3">
            <span className="w-7 shrink-0 text-right text-sm text-slate-400">{number}</span>
            <Link href={post.path} className="font-medium hover:text-brand-700 dark:hover:text-brand-300">
              {post.title}
            </Link>
            <span className="ml-auto shrink-0 text-xs text-slate-400">{post.readingMinutes} min</span>
          </li>
        ))}
      </ol>
      <p className="mt-4 text-sm text-slate-500 dark:text-slate-400">More lessons are added as they are published.</p>
    </div>
  );
}
