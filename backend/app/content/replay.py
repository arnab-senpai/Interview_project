"""Records what a piece of Python does, one line or one call at a time, so a lesson can draw it.

Standard library only: the same file runs on the server (the lesson's own examples, recorded once at load)
and in the learner's browser inside Pyodide (their own code), on top of judge_harness.call.

    record_lines   every line that runs, with the function's variables after it ran
    record_calls   every method call between objects, with what each object holds
"""

import dis
import sys
from collections import deque

LEARNER = "<your code>"  # judge_harness.CODE_FILE
MAX_STEPS = 600
MAX_ITEMS = 40


class _TooLong(BaseException):
    """A BaseException, so that an `except Exception` in the learner's code can't swallow it."""


def _name(obj):
    """The class of an object, or what its property `shown` says."""
    return str(obj.shown) if isinstance(getattr(type(obj), "shown", None), property) else type(obj).__name__


def _plain(value, depth=0, name=_name):
    """A copy of a value that JSON can carry. `name` says how to write any other object."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return round(value, 3) if value == value and abs(value) != float("inf") else str(value)
    if depth < 3:
        if isinstance(value, dict):
            return {str(k): _plain(v, depth + 1, name) for k, v in list(value.items())[:MAX_ITEMS]}
        if isinstance(value, (set, frozenset)):
            return sorted((_plain(v, depth + 1, name) for v in value), key=str)[:MAX_ITEMS]
        if isinstance(value, (list, tuple, deque)):
            return [_plain(v, depth + 1, name) for v in list(value)[:MAX_ITEMS]]
    return name(value)


def _error(exc):
    return f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__


def _run(tracer, work):
    before = sys.gettrace()
    sys.settrace(tracer)
    try:
        return work(), None
    except _TooLong:
        return None, f"Stopped after {MAX_STEPS} steps. Look for a loop that never ends."
    except Exception as exc:
        return None, _error(exc)
    finally:
        sys.settrace(before)


class _Nodes:
    """The nodes of a linked list or a tree, as {value, links, visit}: what they hold, and where their arrows point.

    A node that nothing points to any more stays in the picture: losing one is a mistake worth seeing.
    """

    def __init__(self, spec):
        self.value, self.links, self.visit = spec["value"], spec["links"], spec.get("visit")
        self.trie = spec.get("shape") == "trie"  # its one link is a dict from a letter to the next node
        self.ids, self.known, self.gave, self.words = {}, [], {}, {}

    def has(self, obj):
        return all(hasattr(obj, x) for x in (self.value, *self.links)) and not isinstance(obj, type)

    def label(self, obj):
        if self.trie and id(obj) in self.words:
            return self.words[id(obj)] or "the root"
        return _plain(getattr(obj, self.value)) if self.has(obj) else type(obj).__name__

    def meet(self, obj):
        todo = [obj]
        while todo:
            node = todo.pop()
            if node is None or id(node) in self.ids or not self.has(node) or len(self.known) >= MAX_ITEMS:
                continue
            self.ids[id(node)] = len(self.known)
            self.known.append(node)  # kept, so that its id is not used again
            if self.trie:
                word = self.words.setdefault(id(node), "")
                kids = self.kids(node)
                self.words.update({id(kid): word + letter for letter, kid in kids.items()})
                todo += reversed(kids.values())
            else:
                todo += [getattr(node, x) for x in reversed(self.links)]

    def kids(self, node):
        found = getattr(node, self.links[0])
        return {str(k): v for k, v in found.items() if self.has(v)} if isinstance(found, dict) else {}

    def row(self, node):
        """What a node holds, then the numbers of the nodes behind its links. In a trie, its letters come first."""
        if self.trie:
            return [self.words[id(node)], bool(getattr(node, self.value)), *(self.ids.get(id(k)) for k in self.kids(node).values())]
        return [_plain(getattr(node, self.value)), *(self.ids.get(id(getattr(node, x))) for x in self.links)]

    def drawing(self, frame):
        """Every node with its links, which variable points where, and which calls are open."""
        for v in frame.f_locals.values():
            self.meet(v)
        for node in list(self.known):
            for other in self.kids(node).items() if self.trie else ((None, getattr(node, x)) for x in self.links):
                letter, kid = other
                if self.trie and id(kid) not in self.ids:
                    self.words[id(kid)] = self.words[id(node)] + letter
                self.meet(kid)
        calls, up = [], frame
        while self.visit and up is not None and up.f_code.co_filename == LEARNER:
            at = self.ids.get(id(up.f_locals.get(self.visit)))
            if at is not None:
                calls.insert(0, at)
            up = up.f_back
        return {
            "nodes": [self.row(n) for n in self.known],
            "at": {k: self.ids[id(v)] for k, v in frame.f_locals.items() if id(v) in self.ids},
            "calls": calls,
            "gave": dict(self.gave),
        }


def record_lines(call, rule=None, nodes=None, scope=None):
    """Runs one call, such as "longest([1, 2])". A rule {var, valid} finds the step where var changed while valid was false."""
    ns = globals() if scope is None else scope
    drawn = _Nodes(nodes) if nodes else None
    plain = (lambda v: _plain(v, 0, drawn.label)) if drawn else _plain
    waiting = {}  # frames whose line is still running because it called another function
    steps, open_step, last = [], {}, {}
    state = {"wrong": None}

    def begin(frame, line):
        if len(steps) >= MAX_STEPS:
            raise _TooLong
        step = {"line": line, "vars": {}, "changed": []}
        steps.append(step)
        open_step[id(frame)] = step

    def close(frame):
        """The line that ran last in this frame is over: note what the variables are now."""
        if id(frame) in waiting:
            begin(frame, waiting.pop(id(frame)))  # it called something, and only now it's done
        step = open_step.pop(id(frame), None)
        if step is None:
            return
        now = {k: plain(v) for k, v in frame.f_locals.items() if not callable(v)}
        was = last.get(id(frame), {})
        # A helper shows its caller's variables too, so the picture doesn't disappear while it runs.
        up = frame.f_back
        outer = last.get(id(up), {}) if up is not None and up.f_code is not frame.f_code else {}
        step["vars"] = {**outer, **now}
        step["changed"] = [k for k in now if k not in was or was[k] != now[k]]
        last[id(frame)] = {**outer, **now}
        if drawn:
            step.update(drawn.drawing(frame))
        if rule and state["wrong"] is None and rule["var"] in step["changed"] and rule["var"] in was:
            try:
                if not eval(rule["valid"], {}, dict(frame.f_locals)):  # noqa: S307 - the lesson's own rule
                    state["wrong"] = len(steps) - 1
            except Exception:
                pass  # the learner named things differently: no hint is better than a wrong one

    def tracer(frame, event, arg):
        if frame.f_code.co_filename != LEARNER or frame.f_code.co_name.startswith(("<", "__init__")):
            return None
        if event == "call":
            up = frame.f_back
            if up is not None and id(up) in open_step:
                line = open_step[id(up)]["line"]
                close(up)  # the caller's picture as it is before the call
                waiting[id(up)] = line
        elif event == "line":
            close(frame)
            begin(frame, frame.f_lineno)
        elif event == "return":
            close(frame)
            last.pop(id(frame), None)
            node = drawn.ids.get(id(frame.f_locals.get(drawn.visit))) if drawn and drawn.visit else None
            if node is not None and arg is not None:
                drawn.gave[node] = plain(arg)
                steps[-1]["gave"] = dict(drawn.gave)
        return tracer

    value, error = _run(tracer, lambda: eval(call, ns))  # noqa: S307 - the lesson's own call
    return {"steps": steps, "value": plain(value), "error": error, "wrong": state["wrong"]}


def record_calls(script, scope=None):
    """Runs a short script and records each method call and what comes back."""
    ns = dict(globals() if scope is None else scope)
    names, objects, events, stack = {}, [], [], []

    def show(value):
        if isinstance(value, (list, tuple)):
            return "[" + ", ".join(show(v) for v in value[:6]) + "]"
        if id(value) in names:
            return names[id(value)]
        plain = _plain(value)
        return repr(plain) if isinstance(plain, str) and isinstance(value, str) else str(plain)

    def meet(obj):
        if id(obj) not in names:
            kind = type(obj).__name__
            same = sum(type(o).__name__ == kind for o in objects)
            names[id(obj)] = kind if not same else f"{kind} {same + 1}"
            objects.append(obj)  # kept, so that its id is not used again
        return names[id(obj)]

    def fields():
        return {names[id(o)]: {k: show(v) for k, v in vars(o).items() if not callable(v) or id(v) in names}
                for o in objects if hasattr(o, "__dict__")}

    def note(kind, who, other, text, line):
        if len(events) >= MAX_STEPS:
            raise _TooLong
        events.append({"kind": kind, "from": who, "to": other, "text": text, "line": line, "objects": fields()})

    def tracer(frame, event, arg):
        code = frame.f_code
        if code.co_filename not in (LEARNER, "<lesson>") or code.co_name.startswith("<"):
            return None
        if "self" not in code.co_varnames[:1] or "self" not in frame.f_locals:
            return None
        line = frame.f_lineno if code.co_filename == LEARNER else None
        if event == "call":
            me, caller = meet(frame.f_locals["self"]), stack[-1] if stack else ""
            stack.append(me)
            if code.co_name == "__init__":
                return tracer
            given = [show(frame.f_locals[v]) for v in code.co_varnames[1:code.co_argcount]]
            note("call", caller, me, f"{code.co_name}({', '.join(given)})", line)
        elif event == "exception":
            frame.f_trace_lines = True
            broken[id(frame)] = type(arg[1] or arg[0]).__name__ if arg[1] is not None else arg[0].__name__
        elif event == "return":
            me = stack.pop()
            caller = stack[-1] if stack else ""
            raised = broken.pop(id(frame), None)
            if raised and dis.opname[code.co_code[frame.f_lasti]].startswith(("RETURN", "YIELD")):
                raised = None  # the exception was handled here; a bare raise has no event of its own
            if code.co_name == "__init__":
                return tracer
            if raised:
                note("raise", me, caller, raised, line)
            else:
                note("return", me, caller, "" if arg is None else show(arg), line)
        return tracer

    broken = {}
    _, error = _run(tracer, lambda: exec(script, ns))  # noqa: S102 - the lesson's own script
    return {"events": events, "error": error, "end": fields()}
