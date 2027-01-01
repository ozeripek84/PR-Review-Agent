"""What a pull request changes: functions, not lines. Found with Python's own parser."""

import ast
import difflib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Changed:
    file: str
    name: str  # "price", or "Stock.take" for a method
    first: int
    last: int
    code: str
    before: str  # the old version, empty for a new function
    lines: list[int]  # numbers of the changed lines
    promise: str  # signature and docstring, without the code
    outline: str  # the whole file in the same way: constants and promises, without the code
    callers: list[str] = field(default_factory=list)

    def numbered(self) -> str:
        rows = self.code.splitlines()
        return "\n".join(f"{n:4} {'+' if n in self.lines else ' '} {row}" for n, row in enumerate(rows, self.first))


def _functions(source: str) -> dict[str, ast.FunctionDef]:
    found = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            found[node.name] = node
        elif isinstance(node, ast.ClassDef):
            found |= {f"{node.name}.{m.name}": m for m in node.body if isinstance(m, ast.FunctionDef)}
    return found


def _source(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _cut(source: str, node: ast.AST) -> str:
    return "\n".join(source.splitlines()[node.lineno - 1 : node.end_lineno])


def _promise(source: str, node: ast.FunctionDef) -> str:
    """What the function says about itself. Everything below the docstring is left out."""
    last = node.body[0].end_lineno if ast.get_docstring(node) else node.body[0].lineno - 1
    return "\n".join(source.splitlines()[node.lineno - 1 : max(last, node.lineno)])


def _outline(source: str) -> str:
    """A file without the insides of its functions: imports, constants and promises."""
    out = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            out.append(_promise(source, node))
        elif isinstance(node, ast.ClassDef):
            methods = [_promise(source, m) for m in node.body if isinstance(m, ast.FunctionDef)]
            out.append("\n".join([source.splitlines()[node.lineno - 1], *methods]))
        else:
            out.append(_cut(source, node))
    return "\n\n".join(out)


def _is_test(name: Path) -> bool:
    return "tests" in name.parts or name.name.startswith("test_")


def python_files(root: Path) -> list[Path]:
    hidden = {".venv", ".git", "node_modules"}
    return [p for p in sorted(root.rglob("*.py")) if not hidden & set(p.relative_to(root).parts)]


def changed_functions(before: Path, after: Path) -> list[Changed]:
    """Every function outside the tests whose lines are not the same as before."""
    out = []
    for path in python_files(after):
        name = path.relative_to(after)
        new, old = _source(path), _source(before / name)
        if new == old or _is_test(name):
            continue
        moved = difflib.SequenceMatcher(None, old.splitlines(), new.splitlines(), autojunk=False).get_opcodes()
        touched = {n + 1 for op, _, _, a, b in moved if op != "equal" for n in range(a, max(b, a + 1))}
        was = _functions(old)
        for key, node in _functions(new).items():
            code = _cut(new, node)
            earlier = _cut(old, was[key]) if key in was else ""
            if code == earlier:
                continue
            lines = sorted(touched & set(range(node.lineno, node.end_lineno + 1))) or [node.lineno]
            who = callers(after, name, key)
            out.append(
                Changed(
                    str(name),
                    key,
                    node.lineno,
                    node.end_lineno,
                    code,
                    earlier,
                    lines,
                    _promise(new, node),
                    _outline(new),
                    who,
                )
            )
    return out


def callers(root: Path, home: Path, key: str) -> list[str]:
    """Functions elsewhere that call this one. A change can break code that did not change."""
    short, out = key.split(".")[-1], []
    for path in python_files(root):
        name = path.relative_to(root)
        if _is_test(name):
            continue
        source = _source(path)
        for other, node in _functions(source).items():
            calls = (n.func for n in ast.walk(node) if isinstance(n, ast.Call))
            names = {c.id if isinstance(c, ast.Name) else getattr(c, "attr", "") for c in calls}
            if short in names and (name, other) != (home, key):
                out.append(f"# {name}\n{_cut(source, node)}")
    return out[:3]


def imports(file: str) -> str:
    return file.removesuffix(".py").removeprefix("src/").replace("/", ".").removesuffix(".__init__")
