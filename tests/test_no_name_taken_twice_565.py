"""25 Dec 2026 (flag 565): a repair of flag 529 gave its own words the name SAYS_OPEN, which the guard above it already had. Python says nothing: the later one
takes the earlier one's place, and "Monday's session is happening in India" passed the guard after the close. Every name at the top of a module is bound once,
but for the ones below, which build on the first on purpose or are named with what they are."""
import ast
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEANT = {("jarvis/india/ask.py", "SYSTEM"): "the prompt in use is chosen between two",
         ("jarvis/service/runcheck_parts.py", "PARTS"): "the same list, its hours moved to Indian time",
         ("jarvis/service/app.py", "_owner_only"): "two of one meaning since 23 Oct, with two sentences for a guest"}


def _bound(p: Path) -> Counter:
    c: Counter = Counter()
    for n in ast.parse(p.read_text()).body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            c[n.name] += 1
        elif isinstance(n, ast.Assign):
            c.update(x.id for t in n.targets for x in ([t] if isinstance(t, ast.Name) else getattr(t, "elts", [])) if isinstance(x, ast.Name))
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            c[n.target.id] += 1
    return c


def test_no_name_at_the_top_of_a_module_is_taken_twice():
    files = sorted(p for d in ("jarvis", "src", "scripts") for p in (ROOT / d).rglob("*.py") if "node_modules" not in p.parts)
    assert len(files) > 200
    twice = {(str(p.relative_to(ROOT)), k) for p in files for k, n in _bound(p).items() if n > 1 and k != "_"}
    assert twice - set(MEANT) == set(), "a later name takes the earlier one's place in silence: give the new one its own name"
