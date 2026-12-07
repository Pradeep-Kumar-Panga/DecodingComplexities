import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { COURSES, getCourse } from "@/lib/courses";
import { getSection } from "@/lib/sections";

type Props = { params: Promise<{ id: string }> };

export const dynamicParams = false;

export const generateStaticParams = () => COURSES.filter((c) => c.start).map((c) => ({ id: c.id }));

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const course = getCourse((await params).id);
  if (!course?.start) return {};
  return {
    title: `Start here: ${course.title}`,
    description: `Who ${course.title} is for, what it assumes, how to set up Python and the roadmap.`,
    alternates: { canonical: `/courses/${course.id}/start` },
  };
}

const H2 = "mb-3 mt-10 border-b border-slate-200 pb-2 text-lg font-bold dark:border-slate-800";
const LINK = "font-medium text-brand-700 hover:underline dark:text-brand-300";

export default async function Page({ params }: Props) {
  const course = getCourse((await params).id);
  if (!course?.start) notFound();
  const { start } = course;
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
      <h1 className="text-3xl font-bold tracking-tight">Start here</h1>
      <p className="mt-3 text-slate-600 dark:text-slate-400">{course.description}</p>

      <h2 className={H2}>Who this course is for</h2>
      <ul className="list-disc space-y-2 pl-5">
        {start.audience.map((t) => <li key={t}>{t}</li>)}
      </ul>

      <h2 className={H2}>What it assumes</h2>
      <ul className="list-disc space-y-2 pl-5">
        {start.assumes.map((a) => (
          <li key={a.text}>
            {a.text}
            {a.href && <> <Link href={a.href} className={LINK}>Learn it here.</Link></>}
          </li>
        ))}
      </ul>

      <h2 className={H2}>Set up Python</h2>
      <ol className="list-decimal space-y-3 pl-5">
        {start.setup.map((s) => (
          <li key={s.text}>
            {s.text}
            {s.href && <> <Link href={s.href} className={LINK}>How.</Link></>}
            {s.code && (
              <pre className="mt-2 overflow-x-auto rounded-lg bg-slate-900 px-4 py-3 text-sm text-slate-100"><code>{s.code}</code></pre>
            )}
          </li>
        ))}
      </ol>

      <h2 className={H2}>Roadmap</h2>
      <p className="mb-4 text-sm text-slate-600 dark:text-slate-400">
        Seven modules. Lessons are added as they are published, and the order of later modules may change.
      </p>
      <ol className="space-y-4">
        {start.roadmap.map((r, i) => (
          <li key={r.title} className="flex gap-3">
            <span className="w-16 shrink-0 text-sm text-slate-400">Module {i + 1}</span>
            <div>
              <p className="font-semibold">{r.title}</p>
              <p className="text-sm text-slate-600 dark:text-slate-400">{r.summary}</p>
            </div>
          </li>
        ))}
      </ol>

      <Link
        href={course.lessons[0].path}
        className="mt-10 inline-block rounded-full bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
      >
        Start lesson 1
      </Link>
    </div>
  );
}
