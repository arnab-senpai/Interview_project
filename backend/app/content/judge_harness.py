"""Judges a learner's answer to a lesson exercise. Pure Python, no imports beyond the standard library.

The same file runs in two places:
- in the learner's browser, inside Pyodide (the frontend fetches it from /api/prep/judge-harness), and
- in the backend test suite, which proves every exercise's reference answer passes and its starter fails.

judge() runs the lesson's earlier code (the prelude), then the learner's code, then the exercise's tests,
then its design checks, and returns a JSON-safe dict. Only the tests decide a pass; a design check can
stop a pass only when it is a contract check (a class or method the tests rely on) or the author marked
it with "!".

Check vocabulary (one per line in an exercise's "--- checks" part):
    class X                 X is defined and is a class                         (blocking)
    implements X Y          X is a subclass of Y                                (blocking)
    has-method X m          X has a method m                                    (blocking)
    abstract X              X is abstract: it cannot be instantiated            (blocking)
    unchanged X             your code does not redefine or patch X              (blocking)
    no-if X                 class X makes no if/elif/match decisions            (advice)
    no-type-check [X]       no isinstance() or type() checks (in X, or anywhere) (advice)
    private-state X         X keeps its fields private (self._name)             (advice)
    max-method-lines X N    no method of X is longer than N lines               (advice)
A leading "!" makes an advice check blocking.
"""

from __future__ import annotations

import ast
import inspect
import io
import sys
import threading
import traceback
import types
from collections.abc import Callable, Iterator
from contextlib import contextmanager, redirect_stdout

CODE_FILE = "<your code>"
MAX_OUTPUT = 4000

CHECKS = {
    # name: (number of arguments allowed, blocking by default)
    "class": ((1,), True),
    "implements": ((2,), True),
    "has-method": ((2,), True),
    "abstract": ((1,), True),
    "unchanged": ((1,), True),
    "no-if": ((1,), False),
    "no-type-check": ((0, 1), False),
    "private-state": ((1,), False),
    "max-method-lines": ((2,), False),
}


def parse_check(line: str) -> tuple[str, list[str], bool] | None:
    """'!no-if Notifier' -> ('no-if', ['Notifier'], True). None for a line that is not a known check."""
    words = line.split()
    if not words:
        return None
    forced = words[0].startswith("!")
    name = words[0].lstrip("!")
    if name not in CHECKS:
        return None
    counts, blocking = CHECKS[name]
    if len(words) - 1 not in counts:
        return None
    if name == "max-method-lines" and not words[2].isdigit():
        return None
    return name, words[1:], blocking or forced


def _test_names(source: str) -> list[tuple[str, int]]:
    """Top-level test_* functions in the order they are written, with their line numbers."""
    tree = ast.parse(source)
    return [(n.name, n.lineno) for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")]


def _describe(fn: object, name: str) -> str:
    doc = inspect.getdoc(fn) if callable(fn) else None
    if doc:
        return doc.strip().splitlines()[0]
    return name[len("test_"):].replace("_", " ").capitalize()


def _code_line(tb: types.TracebackType | None) -> int | None:
    """The last line of the learner's own code in a traceback, if the error passed through it."""
    line = None
    for frame, lineno in traceback.walk_tb(tb):
        if frame.f_code.co_filename == CODE_FILE:
            line = lineno
    return line


def _failed_assert_source(tb: types.TracebackType | None, filename: str, source: str) -> str | None:
    line = None
    for frame, lineno in traceback.walk_tb(tb):
        if frame.f_code.co_filename == filename:
            line = lineno
    if line is None:
        return None
    lines = source.splitlines()
    return lines[line - 1].strip() if 0 < line <= len(lines) else None


def _error_text(exc: BaseException) -> str:
    msg = str(exc)
    return f"{type(exc).__name__}: {msg}" if msg else type(exc).__name__


def _run_group(ns: dict, source: str, filename: str, visible: bool,
               on_test: Callable[[str, dict], object] | None = None) -> tuple[list[dict], dict | None]:
    """Defines a group's test functions in the namespace and runs each one. ``on_test`` hears "start" and "end"
    for each, so a page that has to stop a slow run still knows which tests had passed."""
    if not source.strip():
        return [], None
    try:
        names = _test_names(source)
        exec(compile(source, filename, "exec"), ns)  # noqa: S102 - the exercise's own tests
    except Exception as exc:  # a broken test file is a content bug, not the learner's
        return [], {"kind": "tests", "message": f"The exercise's tests could not load: {_error_text(exc)}", "line": None}
    results = []
    for name, _ in names:
        fn = ns.get(name)
        item = {"name": name, "description": _describe(fn, name), "visible": visible, "passed": False, "message": "",
                "group": filename.strip("<>")}
        if on_test:
            on_test("start", item)
        try:
            fn()
            item["passed"] = True
        except AssertionError as exc:
            msg = str(exc)
            if not msg and visible:
                src = _failed_assert_source(exc.__traceback__, filename, source)
                msg = f"Failed: {src}" if src else "An assertion failed"
            item["message"] = msg or "The result was not what this test expects"
            line = _code_line(exc.__traceback__)
            if line:
                item["line"] = line
        except Exception as exc:
            item["message"] = _error_text(exc)
            line = _code_line(exc.__traceback__)
            if line:
                item["line"] = line
        results.append(item)
        if on_test:
            on_test("end", item)
    return results, None


def _class_node(tree: ast.Module, name: str) -> ast.ClassDef | None:
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == name:
            return node
    return None


def _check(name: str, args: list[str], ns: dict, tree: ast.Module) -> str | None:
    """None when the check holds, otherwise what the learner should hear."""
    def obj(n: str) -> object:
        return ns.get(n)

    if name == "class":
        return None if inspect.isclass(obj(args[0])) else f"Define a class named {args[0]}."
    if name == "implements":
        x, y = obj(args[0]), obj(args[1])
        if not inspect.isclass(x):
            return f"Define a class named {args[0]}."
        if not inspect.isclass(y):
            return None  # the lesson defines it; a missing name is a content bug the backend test catches
        try:
            if issubclass(x, y):
                return None
        except TypeError:
            pass  # a Protocol without @runtime_checkable: compare the methods instead
        if getattr(y, "_is_protocol", False):
            wanted = [m for m, v in vars(y).items() if callable(v) and not m.startswith("_")]
            missing = [m for m in wanted if not callable(getattr(x, m, None))]
            return None if not missing else f"{args[0]} must fit {args[1]}: it needs {', '.join(m + '()' for m in missing)}."
        return f"{args[0]} should be a {args[1]}: declare it as class {args[0]}({args[1]})."
    if name == "has-method":
        x = obj(args[0])
        if not inspect.isclass(x):
            return f"Define a class named {args[0]}."
        return None if callable(getattr(x, args[1], None)) else f"{args[0]} needs a method {args[1]}()."
    if name == "abstract":
        x = obj(args[0])
        if not inspect.isclass(x):
            return f"Define a class named {args[0]}."
        return None if inspect.isabstract(x) else (
            f"{args[0]} should be abstract: inherit from ABC and mark the shared method with @abstractmethod.")
    if name == "unchanged":
        target = args[0]
        for node in ast.walk(tree):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name == target:
                return f"Leave {target} as it is. The point is to add new code, not to edit {target}."
            if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for t in targets:
                    base = t
                    while isinstance(base, ast.Attribute):
                        base = base.value
                    if isinstance(base, ast.Name) and base.id == target:
                        return f"Leave {target} as it is. The point is to add new code, not to change {target}."
        return None
    if name == "no-if":
        node = _class_node(tree, args[0])
        if node is None:
            return None  # the class check reports a missing class
        if any(isinstance(n, (ast.If, ast.IfExp, ast.Match)) for n in ast.walk(node)):
            return f"{args[0]} still makes a decision with if. Let the part it holds decide instead."
        return None
    if name == "no-type-check":
        scope = _class_node(tree, args[0]) if args else tree
        if scope is None:
            return None
        for n in ast.walk(scope):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("isinstance", "type"):
                where = f" in {args[0]}" if args else ""
                return (f"Line {n.lineno} checks a type{where}. Asking each object to do its own part "
                        "(polymorphism) keeps new types from needing edits here.")
        return None
    if name == "private-state":
        node = _class_node(tree, args[0])
        if node is None:
            return None
        for n in ast.walk(node):
            targets = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, (ast.AnnAssign, ast.AugAssign)) else []
            for t in targets:
                if (isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self"
                        and not t.attr.startswith("_")):
                    return (f"{args[0]} sets a public field self.{t.attr} (line {n.lineno}). Keep state private "
                            f"(self._{t.attr}) and offer a method or a read-only property.")
        return None
    if name == "max-method-lines":
        node = _class_node(tree, args[0])
        if node is None:
            return None
        limit = int(args[1])
        for n in node.body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                length = (n.end_lineno or n.lineno) - n.lineno + 1
                if length > limit:
                    return f"{args[0]}.{n.name} is {length} lines long. Try to keep each method under {limit} lines."
        return None
    return None


def _edited_classes(base_code: str, code: str) -> list[str]:
    """Classes that existed in the learner's earlier passing answer and are now different."""
    try:
        before, after = ast.parse(base_code), ast.parse(code)
    except SyntaxError:
        return []
    old = {n.name: ast.dump(n) for n in before.body if isinstance(n, ast.ClassDef)}
    new = {n.name: ast.dump(n) for n in after.body if isinstance(n, ast.ClassDef)}
    return [name for name in old if name in new and new[name] != old[name]]


@contextmanager
def _threads_in_turn() -> Iterator[None]:
    """Python in a browser cannot start threads, and a lesson's own code may start some to prove its locks. There each
    thread runs to its end inside start(), one after another, so the lesson loads. A test that needs two callers to
    overlap must make them overlap itself, for example from inside a payment callback."""
    if sys.platform != "emscripten":
        yield
        return
    patches: list[tuple[type, str, Callable]] = [
        (threading.Thread, "start", lambda self: self.run()),
        (threading.Thread, "join", lambda self, timeout=None: None),
        (threading.Thread, "is_alive", lambda self: False),
        (threading.Event, "wait", lambda self, timeout=None: self.is_set()),
    ]
    saved = [(cls, name, getattr(cls, name)) for cls, name, _ in patches]
    for cls, name, fn in patches:
        setattr(cls, name, fn)
    try:
        yield
    finally:
        for cls, name, fn in saved:
            setattr(cls, name, fn)


def judge(prelude: list[str] | str, code: str, examples: str = "", tests: str = "", checks: list[str] | None = None,
          change_tests: str = "", base_code: str | None = None,
          on_test: Callable[[str, dict], object] | None = None) -> dict:
    """Runs everything and reports. ``tests`` and ``checks`` are skipped for a plain Run (pass ""/None)."""
    out = io.StringIO()
    result: dict = {"ok": False, "error": None, "tests": [], "findings": [], "stdout": ""}
    mod = types.ModuleType("exercise")
    sys.modules["exercise"] = mod  # dataclasses look their module up by name
    ns = mod.__dict__
    try:
        with redirect_stdout(out), _threads_in_turn():
            try:
                for chunk in [prelude] if isinstance(prelude, str) else prelude:
                    exec(compile(chunk, "<lesson>", "exec"), ns)  # noqa: S102 - the lesson's own code
            except Exception as exc:
                result["error"] = {"kind": "lesson", "message": f"The lesson's code failed to load: {_error_text(exc)}", "line": None}
                return result
            try:
                compiled = compile(code, CODE_FILE, "exec")
            except SyntaxError as exc:
                result["error"] = {"kind": "syntax", "message": f"SyntaxError: {exc.msg}", "line": exc.lineno}
                return result
            try:
                exec(compiled, ns)  # noqa: S102 - the learner's code, sandboxed by the caller
            except Exception as exc:
                result["error"] = {"kind": "runtime", "message": _error_text(exc), "line": _code_line(exc.__traceback__)}
                return result
            for source, filename, visible in ((examples, "<examples>", True), (tests, "<tests>", False),
                                              (change_tests, "<change tests>", False)):
                items, err = _run_group(ns, source, filename, visible, on_test)
                if err:
                    result["error"] = err
                    return result
                result["tests"].extend(items)
        tree = ast.parse(code)
        for line in checks or []:
            parsed = parse_check(line)
            if not parsed:
                continue
            name, args, blocking = parsed
            msg = _check(name, args, ns, tree)
            if msg:
                result["findings"].append({"check": name, "severity": "blocking" if blocking else "advice", "message": msg})
        if base_code is not None and change_tests.strip():
            edited = _edited_classes(base_code, code)
            if edited:
                names = ", ".join(edited)
                result["findings"].append({"check": "open-closed", "severity": "advice",
                                           "message": f"You edited {names} to meet the new rule. Open/Closed asks: "
                                                      "could the new rule live in a new class instead?"})
            else:
                result["findings"].append({"check": "open-closed", "severity": "praise",
                                           "message": "You met the new rule without editing your earlier classes."})
        result["ok"] = all(t["passed"] for t in result["tests"]) and not any(
            f["severity"] == "blocking" for f in result["findings"])
        return result
    finally:
        sys.modules.pop("exercise", None)
        text = out.getvalue()
        result["stdout"] = text if len(text) <= MAX_OUTPUT else text[:MAX_OUTPUT] + "\n... (output cut)"


def call(prelude: list[str], code: str, function: str, args: list | None = None) -> dict:
    """Loads the prelude and the learner's code, then returns what ``function(*args)`` returns.

    The Build modules use it to run a learner's class inside their failure rig. An argument written as
    "@Name" stands for the object of that name, such as the learner's own class.
    """
    out = io.StringIO()
    result: dict = {"ok": False, "error": None, "value": None, "stdout": ""}
    mod = types.ModuleType("exercise")
    sys.modules["exercise"] = mod
    ns = mod.__dict__
    try:
        with redirect_stdout(out):
            for chunk in prelude:
                exec(compile(chunk, "<lesson>", "exec"), ns)  # noqa: S102 - the module's own code
            try:
                exec(compile(code, CODE_FILE, "exec"), ns)  # noqa: S102 - the learner's code, sandboxed by the caller
                missing = [a[1:] for a in args or [] if isinstance(a, str) and a.startswith("@") and a[1:] not in ns]
                if missing:
                    result["error"] = {"kind": "runtime", "message": f"Your code has no {missing[0]}", "line": None}
                    return result
                given = [ns[a[1:]] if isinstance(a, str) and a.startswith("@") else a for a in args or []]
                result["value"] = ns[function](*given)
                result["ok"] = True
            except SyntaxError as exc:
                result["error"] = {"kind": "syntax", "message": f"SyntaxError: {exc.msg}", "line": exc.lineno}
            except Exception as exc:
                result["error"] = {"kind": "runtime", "message": _error_text(exc), "line": _code_line(exc.__traceback__)}
        return result
    finally:
        sys.modules.pop("exercise", None)
        result["stdout"] = out.getvalue()[:MAX_OUTPUT]
