# Runs a lesson's code blocks in order in one shared namespace and returns each block's printed output
# (plus the SVG of every <plot> block) as JSON.
import builtins
import contextlib
import importlib
import io
import json
import os
import re
import sys
import tempfile

blocks = json.load(sys.stdin)
os.chdir(tempfile.mkdtemp())
sys.path.insert(0, os.getcwd())
namespace = {"__name__": "__main__"}
results = []
figures = {}

# Site style for <plot> blocks: brand colours, no top/right frame, reproducible SVG bytes
PLOT_STYLE = {
    "figure.figsize": (6.4, 4.0),
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#e2e8f0",
    "axes.edgecolor": "#64748b",
    "axes.labelcolor": "#0f172a",
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "axes.prop_cycle": "cycler(color=['#0a7ea8', '#f97316', '#16a34a', '#dc2626', '#7c3aed', '#64748b'])",
    "svg.hashsalt": "decoding-complexities",
    "svg.fonttype": "path",
}


def save_figure(target, index):
    import matplotlib.pyplot as plt

    fig = plt.gcf()
    if not fig.get_axes():
        print(f"Block {index + 1} is a <plot> but drew nothing", file=sys.stderr)
        sys.exit(1)
    fig.savefig(target, format="svg", bbox_inches="tight", metadata={"Date": None, "Creator": None})
    plt.close("all")
    with open(target, encoding="utf8") as f:
        return f.read()


if any(block.get("figure") for block in blocks):
    import matplotlib

    matplotlib.rcParams.update(PLOT_STYLE)

for index, block in enumerate(blocks):
    answers = iter(block["stdin"].split("\n")) if block.get("stdin") is not None else iter(())

    def fake_input(prompt=""):
        try:
            answer = next(answers)
        except StopIteration:
            raise EOFError("lesson block asked for more input than it provided")
        print(prompt + answer)
        return answer

    builtins.input = fake_input
    importlib.invalidate_caches()
    buffer = io.StringIO()
    error = None
    with contextlib.redirect_stdout(buffer):
        try:
            exec(compile(block["code"], "<lesson>", "exec"), namespace)
        except BaseException as exc:
            error = exc

    output = buffer.getvalue()
    expected = block.get("error")
    if error is not None:
        name = type(error).__name__
        message = error.msg if isinstance(error, SyntaxError) else str(error)
        if expected != name:
            print(f"Block {index + 1} raised {name}: {message}", file=sys.stderr)
            print(block["code"], file=sys.stderr)
            sys.exit(1)
        output += f"{name}: {message}\n"
    elif expected:
        print(f"Block {index + 1} was expected to raise {expected} but ran cleanly", file=sys.stderr)
        sys.exit(1)

    if block.get("figure"):
        if output:
            print(f"Block {index + 1} is a <plot> but printed output", file=sys.stderr)
            sys.exit(1)
        figures[str(index)] = save_figure(block["figure"], index)

    # Object addresses change on every run; keep the shape, pin the digits.
    output = re.sub(r"0x[0-9a-fA-F]{6,}", "0x7f3a2c1b4d90", output)
    results.append(output)

json.dump({"outputs": results, "figures": figures}, sys.stdout)
