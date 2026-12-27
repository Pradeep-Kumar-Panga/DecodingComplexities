import { getAllPosts, type Post } from "./posts";

export type CourseModule = {
  title: string;
  slugs: string[];
  // Modules with a slug and goal get an overview page.
  slug?: string;
  goal?: string;
  outcomes?: string[];
};

export type CourseStart = {
  audience: string[];
  assumes: { text: string; href?: string }[];
  setup: { text: string; href?: string; code?: string }[];
  roadmap: { title: string; summary: string }[];
};

export type Course = {
  id: string;
  section: string;
  title: string;
  description: string;
  start?: CourseStart;
  modules: CourseModule[];
};

export const COURSES: Course[] = [
  {
    id: "python-for-beginners",
    section: "python",
    title: "Python for Beginners",
    description: "A step-by-step Python course: data types, strings, collections, control flow, functions, files, modules and classes, finishing with a small project. One lesson at a time.",
    modules: [
      {
        title: "Getting started",
        slugs: [
          "getting-started-with-python",
          "python-print-function-what-parameters",
          "python-syntax-comments",
          "variables-in-python",
          "python-input-function",
        ],
      },
      {
        title: "Data types and operators",
        slugs: ["data-types-in-python", "numeric-data-types-in-python", "python-type-conversion", "operators-in-python"],
      },
      {
        title: "Working with strings",
        slugs: [
          "mastering-string-manipulation-in-python",
          "python-slicing",
          "python-f-strings",
          "case-conversion-in-python-upper-case",
          "split-join-strings-in-python",
          "string-method-zfill-in-python",
        ],
      },
      {
        title: "Lists, tuples, dictionaries and sets",
        slugs: [
          "working-with-lists-in-python",
          "removing-elements-from-list-in-python",
          "python-copy-lists",
          "mastering-art-of-tuples-in-python",
          "tuple-unpacking-in-python",
          "working-with-dictionaries-in-python_9",
          "working-with-dictionaries-in-python",
          "dictionary-merge-update-operators-in",
          "what-is-use-of-setdefault-method-in",
          "working-with-sets-in-python",
          "removing-element-from-set-remove-vs",
        ],
      },
      {
        title: "Control flow and comprehensions",
        slugs: [
          "if-condition-in-python",
          "python-truthiness-none",
          "for-loop-in-python",
          "while-loop-in-python",
          "how-to-iterate-over-list-and-get",
          "python-zip-function",
          "list-comprehension-in-python",
          "using-if-else-statements-in-list",
        ],
      },
      {
        title: "Functions",
        slugs: [
          "python-functions",
          "python-default-keyword-arguments",
          "python-args-kwargs",
          "python-variable-scope",
          "python-lambda-functions",
          "python-docstrings-type-hints",
          "usage-of-map-function-in-python",
          "different-ways-of-sorting-data-in-list",
        ],
      },
      {
        title: "Files and errors",
        slugs: [
          "exception-handling-in-python-try-except",
          "opening-and-closing-file-in-python",
          "python-file-io-reading-writing-and",
        ],
      },
      {
        title: "Modules and the standard library",
        slugs: ["python-import-modules", "python-pip-virtual-environments", "python-datetime", "python-json"],
      },
      {
        title: "Object-oriented basics",
        slugs: [
          "python-classes-objects",
          "python-init-attributes",
          "python-methods",
          "python-inheritance",
          "python-str-dunder-methods",
        ],
      },
      {
        title: "Beyond the basics",
        slugs: ["generators-in-python", "decorators-in-python"],
      },
      {
        title: "Project",
        slugs: ["python-word-counter-project"],
      },
    ],
  },
  {
    id: "machine-learning-a-to-z",
    section: "ml-and-math",
    title: "Machine Learning A to Z",
    description: "A beginner course in machine learning, from what a model is to running one in production. Python code you can run, with the maths taught from the basics as each lesson needs it.",
    start: {
      audience: [
        "You are new to machine learning and want to understand how it works, not only call a library.",
        "You can write basic Python and remember school maths. Everything else, including the maths, is taught as each lesson needs it.",
      ],
      assumes: [
        { text: "Basic Python: variables, loops, functions and lists.", href: "/courses/python-for-beginners" },
        { text: "School maths: arithmetic, fractions, percentages and reading a graph." },
      ],
      setup: [
        { text: "Install Python 3 and create a virtual environment for the course.", href: "/courses/python-for-beginners/python-pip-virtual-environments" },
        { text: "Install scikit-learn (it brings NumPy with it). Each lesson names any library it adds.", code: "pip install scikit-learn" },
        { text: "Install pandas for the data exploration and missing values lessons.", code: "pip install pandas" },
        { text: "Run each lesson's code blocks top to bottom in one notebook or session, because they share variables." },
      ],
      roadmap: [
        { title: "Foundations and your first model", summary: "What machine learning is, loss functions, linear regression built and solved two ways, and the vectors, matrices and derivatives it needs." },
        { title: "Data and honest evaluation", summary: "Data exploration, preprocessing, held-out evaluation, cross-validation and pipelines." },
        { title: "Generalization", summary: "Overfitting, the bias-variance tradeoff, ridge and lasso regularization, and hyperparameter tuning." },
        { title: "Classification", summary: "Probability, Naive Bayes, logistic regression, evaluation metrics, nearest neighbors, trees, forests and support vector machines." },
        { title: "Unsupervised learning and the linear algebra behind it", summary: "k-means, PCA, eigenvalues, SVD and low-rank approximation." },
        { title: "Neural networks", summary: "The perceptron, activation functions, backpropagation, a network from scratch, and attention as matrix multiplication." },
        { title: "From notebook to production", summary: "Reproducibility, saving models, serving predictions, data validation, testing, monitoring and an end-to-end project." },
      ],
    },
    modules: [
      {
        title: "Foundations and your first model",
        slug: "foundations-and-your-first-model",
        goal: "Understand what machine learning is, then build a first model and solve it two ways.",
        outcomes: [
          "Explain how learning from examples differs from writing rules, and name the parts of a supervised problem.",
          "Turn a model's errors into a single number with a loss function, and report them with MAE, RMSE and R-squared.",
          "Fit a linear regression with gradient descent and by solving the normal equation.",
          "Use vectors, matrices, derivatives and gradients as the working parts of a model.",
        ],
        slugs: [
          "what-is-machine-learning",
          "ai-vs-ml-vs-deep-learning",
          "types-of-machine-learning",
          "features-labels-and-the-model",
          "loss-functions",
          "linear-regression",
          "datasets-as-matrices",
          "derivatives",
          "gradients",
          "gradient-descent-and-the-learning-rate",
          "linear-regression-in-python",
          "mae-and-rmse",
          "r-squared",
          "solving-ax-equals-b",
          "the-normal-equation",
        ],
      },
      {
        title: "Data and honest evaluation",
        slug: "data-and-honest-evaluation",
        goal: "Prepare data for a model and measure how well it works on examples it hasn't seen.",
        outcomes: [
          "Use training, validation and test sets for distinct tasks, and choose folds for cross-validation.",
          "Inspect distributions and missing values before choosing how to prepare the data.",
          "Encode categories and scale numeric features, and recognize when feature scales make a calculation sensitive.",
          "Prevent preprocessing leakage by fitting transformations on training data and reusing them in a pipeline.",
        ],
        slugs: [
          "train-validation-and-test-sets",
          "exploratory-data-analysis",
          "handling-missing-values",
          "one-hot-encoding-for-categorical-features",
          "scaling-numeric-features",
          "the-condition-number",
          "data-leakage-in-preprocessing",
          "cross-validation",
          "pipelines",
        ],
      },
      {
        title: "Generalization",
        slug: "generalization",
        goal: "Diagnose when a model fails to generalize and use regularization and validation to improve it.",
        outcomes: [
          "Distinguish overfitting from underfitting using training and validation errors.",
          "Explain how bias, variance, and irreducible noise contribute to prediction error.",
          "Compare how ridge and lasso penalties affect regression weights.",
          "Tune hyperparameters with cross-validation before evaluating on a final test set.",
        ],
        slugs: [
          "overfitting-and-underfitting",
          "bias-variance-tradeoff",
          "ridge-regularization",
          "lasso-regularization",
          "hyperparameter-tuning",
        ],
      },
      {
        title: "Classification",
        slug: "classification",
        goal: "Predict class labels and choose evaluation metrics that match the costs of mistakes.",
        outcomes: [
          "Use conditional probability to reason about predictions and explain how a classifier turns a score into a label.",
          "Choose classification metrics and interpret how changing a threshold changes the errors.",
          "Explain how neighbors, trees, forests and a linear support vector machine make decisions.",
        ],
        slugs: [
          "conditional-probability",
          "bayes-theorem",
          "naive-bayes",
          "logistic-regression",
          "cross-entropy-loss",
          "confusion-matrix",
          "precision-and-recall",
          "f1-score",
          "roc-curve-and-auc",
          "class-imbalance",
          "k-nearest-neighbors",
          "how-a-decision-tree-picks-a-split",
          "random-forests",
          "support-vector-machines",
        ],
      },
    ],
  },
];

export type ResolvedModule = Omit<CourseModule, "slugs"> & { lessons: { number: number; post: Post }[] };

export type ResolvedCourse = Omit<Course, "modules"> & {
  modules: ResolvedModule[];
  lessons: Post[];
  minutes: number;
};

function resolve(course: Course): ResolvedCourse {
  const all = getAllPosts();
  let n = 0;
  const modules = course.modules.map(({ slugs, ...m }) => ({
    ...m,
    lessons: slugs.map((slug) => {
      const post = all.find((p) => p.slug === slug);
      if (!post) throw new Error(`Course "${course.id}" references unknown post slug "${slug}"`);
      return { number: ++n, post };
    }),
  }));
  const lessons = modules.flatMap((m) => m.lessons.map((l) => l.post));
  return { ...course, modules, lessons, minutes: lessons.reduce((sum, p) => sum + p.readingMinutes, 0) };
}

export const getCourses = (sectionSlug?: string) =>
  COURSES.filter((c) => !sectionSlug || c.section === sectionSlug).map(resolve);

export const getCourse = (id: string) => {
  const course = COURSES.find((c) => c.id === id);
  return course ? resolve(course) : undefined;
};

export function getCourseContext(post: Post) {
  const course = COURSES.find((c) => c.modules.some((m) => m.slugs.includes(post.slug)));
  if (!course) return null;
  const resolved = resolve(course);
  const index = resolved.lessons.findIndex((p) => p.id === post.id);
  const current = resolved.modules.find((m) => m.lessons.some((l) => l.post.id === post.id))!;
  return {
    course: resolved,
    module: current.title,
    index,
    total: resolved.lessons.length,
    prev: resolved.lessons[index - 1],
    next: resolved.lessons[index + 1],
  };
}
