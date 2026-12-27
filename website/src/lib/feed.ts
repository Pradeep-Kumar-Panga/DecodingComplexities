import { getAllPosts, type Post } from "./posts";
import { COURSES } from "./courses";
import { isDailyPost } from "./sections";

const lessonSlugs = new Set(COURSES.flatMap((c) => c.modules.flatMap((m) => m.slugs)));

// Home page hero and RSS include daily briefs; course lessons are reached through their course.
export const getLatestPosts = (): Post[] => getAllPosts().filter((p) => !lessonSlugs.has(p.slug));
export const getLatestDailyPosts = (): Post[] => getLatestPosts().filter(isDailyPost);
export const getLatestEvergreenPosts = (): Post[] => getLatestPosts().filter((p) => !isDailyPost(p));
