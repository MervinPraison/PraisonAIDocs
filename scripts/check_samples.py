#!/usr/bin/env python3
"""Check the samples in the docs against the installed PraisonAI packages.

Nothing is executed: Python samples are parsed, CLI lines are walked through
the real command tree, gateway YAML goes through the real schema. Run with
``python -I`` and from any folder, so that the synced copies of the packages in
the root of the docs repository are not imported by mistake.

    python -I scripts/check_samples.py docs [--only features/foo.mdx ...] [--source ../PraisonAI]
                                            [--baseline scripts/samples_baseline.json [--update-baseline]]

A page that shows a wrong call on purpose has ``{/* check-samples: ignore */}`` on the line above the code block.
Not checked: tables and prose without a `praisonai ...` command, keys of dictionaries, JavaScript, Rust, and the
generated reference. A block that only shows a signature is a syntax error in Python: end it with ``: ...`` or label
it ``text``.

Exit code: 0 nothing (new) found, 1 problems found, 2 wrong arguments or a package is missing.
"""
import argparse
import ast
import collections
import contextlib
import importlib
import importlib.util
import inspect
import io
import json
import os
import re
import shlex
import sys
import textwrap
import types
import warnings

warnings.simplefilter("ignore")
os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"  # otherwise its import downloads a price list
PACKAGES = ("praisonaiagents", "praisonai", "praisonai_tools", "praisonai_code", "praisonai_bot")
FENCE = re.compile(r"^([ \t]*(?:[*+-][ \t]+)?)(`{3,}|~{3,})[ \t]*(\w+)?[^`\n]*\n(.*?)^[ \t]*\2[ \t]*$", re.M | re.S)
INLINE = re.compile(r"(?<!`)`(praisonai [a-z][^`\s:]*(?: [^`\n]*)?)`(?!`)")
ENV = re.compile(r"\bPRAISON[A-Z]*_[A-Z0-9_]*[A-Z0-9]\b")
# Variables that the page reads or fills in itself: getenv("X"), X = ..., auth_token: ${X}
OWN = re.compile(r"""(?:getenv\(|environ\.get\(|environ\[|process\.env\.)\s*["']?(PRAISON\w+)\b(?!["']\]\s*=[^=])"""
                 r"""|^[ \t]*(?:(PRAISON\w+) = |[a-z]\w*:[ \t]*["']?\$\{(PRAISON\w+))""", re.M)
IGNORE = "check-samples: ignore"
SHELL = {"bash", "sh", "shell", "console", "zsh", "powershell"}


@contextlib.contextmanager
def quiet():
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        yield


# ---------------------------------------------------------------- Python samples
_seen = {}


def has_optional(mod, name):
    """True for a name that is None now or that the module only sets when an optional package is installed."""
    if name in vars(mod):
        return True
    try:
        nodes = ast.parse(inspect.getsource(mod)).body
    except (OSError, TypeError):
        return False
    for node in nodes:
        if isinstance(node, (ast.If, ast.Try)):
            nodes.extend(ast.iter_child_nodes(node))
        elif name == getattr(node, "name", None) or name in [getattr(t, "id", None) for t in getattr(node, "targets", ())]:
            return True
    return False


def resolve(module, name):
    """(object, problem). An absent third-party package is not a problem of the docs."""
    key = (module, name)
    if key not in _seen:
        obj = problem = None
        try:
            with quiet():
                mod = importlib.import_module(module)
                obj = mod if name in (None, "*") else getattr(mod, name, None)
                if obj is None and not has_optional(mod, name):
                    try:
                        obj = importlib.import_module(f"{module}.{name}")
                    except ModuleNotFoundError as exc:
                        if (exc.name or "").split(".")[0] in PACKAGES:
                            problem = f"{module} has no {name}"
        except ModuleNotFoundError as exc:
            if (exc.name or "").split(".")[0] in PACKAGES:
                problem = f"no module {exc.name}"
        except (Exception, SystemExit):
            pass
        _seen[key] = (obj, problem)
    return _seen[key]


def has_attr(cls, name):
    if hasattr(cls, name) or hasattr(cls, "__getattr__"):
        return True
    for base in cls.__mro__[:-1]:
        if name in getattr(base, "__annotations__", {}):
            return True
        try:
            src = inspect.getsource(base)
        except (OSError, TypeError):
            return True
        if re.search(rf"self\.{name}\b\s*(:[^=\n]+)?=|['\"]{name}['\"]", src):
            return True
    return False


def check_call(func, call, label, bound=False):
    try:
        sig = inspect.signature(func)
    except (TypeError, ValueError):
        return
    names = sig.parameters
    given = {k.arg for k in call.keywords}
    if getattr(func, "model_config", {}).get("populate_by_name"):  # pydantic: the signature shows only the alias
        given = {getattr(func.model_fields.get(n), "alias", None) or n for n in given}
    var = [p.name for p in names.values() if p.kind == p.VAR_KEYWORD]
    # Agent(**legacy_kwargs) accepts the old names and raises TypeError for any other keyword.
    old = {*getattr(func, "_LEGACY_AGENT_PARAMS", ()), "thinking_budget"} if var == ["legacy_kwargs"] else set()
    if not var or old:
        for name in sorted(given - {None} - old):
            if name not in names or name in var:
                yield "keyword", f"{label}() has no argument {name}="
    if any(isinstance(a, ast.Starred) or (isinstance(a, ast.Constant) and a.value is ...) for a in call.args):
        return
    if any(kw.arg is None for kw in call.keywords):
        return
    try:
        sig.bind(*[None] * (len(call.args) + bound), **{n: None for n in given if n in names or var})
    except TypeError as exc:
        yield "arguments", f"{label}(): {exc}"


def parse(code):
    code = re.sub(r"^([ \t]*)[!%].*$", r"\1pass", code, flags=re.M)  # notebook lines such as "!pip install"
    if code.lstrip().startswith(">>> "):
        code = "\n".join(line[4:] if line.startswith((">>> ", "... ")) else "" for line in code.split("\n"))
    try:
        return ast.parse(code)
    except SyntaxError:
        # "..." for left out arguments, as in Agent(name="x", ...) or {"a": 1, ...}
        short = re.sub(r"(?<=[(,])(\s*)\.\.\.(?=\s*[,)}])", r"\1**_", code)
        if short == code:
            raise
        return ast.parse(short)


def check_python(code, names=None):
    """``names`` holds the names that earlier samples of the same page imported."""
    try:
        tree = parse(code)
    except SyntaxError as exc:
        # The baseline compares the text, so it may not hold a line number.
        yield exc.lineno or 1, "syntax", re.sub(r" on line \d+| \(detected at line \d+\)", "", exc.msg)
        return
    names = {} if names is None else names
    env, bound = dict(names), {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and not node.level and (node.module or "").split(".")[0] in PACKAGES:
            for alias in node.names:
                obj, problem = resolve(node.module, alias.name)
                if problem:
                    yield node.lineno, "import", problem
                elif obj is not None:
                    env[alias.asname or alias.name] = obj
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                env.pop(alias.asname or alias.name, None)
                if isinstance(node, ast.Import) and alias.name.split(".")[0] in PACKAGES and resolve(alias.name, None)[1]:
                    yield node.lineno, "import", resolve(alias.name, None)[1]
    # Names the sample binds itself; only a name bound once, to one class, is followed.
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            env.pop(node.name, None)
        value = node.value if isinstance(node, ast.Assign) else None
        cls = env.get(value.func.id) if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) else None
        targets = node.targets if isinstance(node, ast.Assign) else [getattr(node, "target", None) or getattr(node, "optional_vars", None)]
        for target in targets:
            for leaf in ast.walk(target) if isinstance(target, ast.AST) else ():
                if isinstance(leaf, ast.Name) and isinstance(leaf.ctx, ast.Store):
                    bound.setdefault(leaf.id, set()).add(cls if inspect.isclass(cls) and leaf is target else None)
        if isinstance(node, ast.arg):
            bound.setdefault(node.arg, set()).add(None)
    inst = {n: next(iter(c)) for n, c in bound.items() if len(c) == 1 and None not in c}
    for name in bound:
        env.pop(name, None)
    names.clear()
    names.update(env)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and callable(env.get(f.id)):
                for item in check_call(env[f.id], node, f.id):
                    yield (node.lineno, *item)
            elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in inst:
                method = inspect.getattr_static(inst[f.value.id], f.attr, None)
                if inspect.isfunction(method):
                    for item in check_call(method, node, f"{inst[f.value.id].__name__}.{f.attr}", bound=True):
                        yield (node.lineno, *item)
        if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load) and isinstance(node.value, ast.Name):
            cls = inst.get(node.value.id)
            if cls and not has_attr(cls, node.attr):
                yield node.lineno, "attribute", f"{cls.__name__} has no {node.attr}"


# ---------------------------------------------------------------- CLI lines
class Cli:
    def __init__(self):
        with quiet():
            import praisonai.cli.app as app
            from typer.main import get_command
            from praisonai.cli.legacy.dispatch._verbs import LEGACY_SPECIAL_COMMANDS
            app.register_commands()
        self.root = get_command(app.app)
        self.context = self.root.context_class  # typer may ship its own click
        self.verbs = set(LEGACY_SPECIAL_COMMANDS)
        self.run = self.options(self.sub(self.root, "run"))

    def sub(self, group, name):
        with quiet():
            return group.get_command(self.context(group, info_name="x"), name)

    @staticmethod
    def options(cmd):
        found = {"--help": None, "-h": None}
        for p in cmd.params:
            for opt in [*getattr(p, "opts", []), *getattr(p, "secondary_opts", [])]:
                if opt.startswith("-"):
                    found[opt] = p
        return found

    def check(self, words):
        if {"--version", "-V"} & set(words):
            return None  # prints the version, whatever else stands on the line
        cmd, path, i, unknown = self.root, "praisonai", 0, None
        while True:
            opts, group = self.options(cmd), hasattr(cmd, "get_command")
            args = [p for p in cmd.params if p.param_type_name == "argument"]
            got, nested, seen = 0, False, set()
            while i < len(words):
                word = words[i]
                if word == "--":
                    return None
                if word.startswith("-") and len(word) > 1 and not word[1].isdigit():
                    name = word.split("=")[0]
                    if name not in opts:
                        if cmd.context_settings.get("ignore_unknown_options"):
                            return None
                        if cmd is self.root:  # right before a prompt or a file, not alone or before a command
                            unknown, p = unknown or name, self.run.get(name)
                            i += 1 if "=" in word or p is None or p.is_flag or p.count else 2
                            continue
                        return f"`{path}` has no option {name}"
                    if group and got and not cmd.context_settings.get("allow_interspersed_args"):
                        return f"`{path}`: option {name} must stand before the prompt"
                    p = opts[name]
                    seen.add(p)
                    if i + 1 == len(words) and not ("=" in word or p is None or p.is_flag or p.count):
                        return f"`{path}` needs a value for {name}"
                    i += 1 if "=" in word or p is None or p.is_flag or p.count else 2
                    continue
                if group and word == "PLACEHOLDER" and not got:
                    return None
                child = self.sub(cmd, word) if group else None
                if unknown:
                    return child and f"`praisonai` has no option {unknown}"
                if child is not None:
                    cmd, path, i, nested = child, f"{path} {word}", i + 1, True
                    break
                if cmd is self.root:
                    if word in self.verbs or re.search(r"[\s<$@]|\.ya?ml$|^[A-Z\d]", word):
                        return None  # legacy verb, prompt or file
                    return f"`praisonai {word}` is no command: the word is sent to the model as a prompt"
                if group and got >= len(args):
                    return f"`{path}` has no command {words[i - 1] if word == 'PLACEHOLDER' else word}"
                if not group and got >= len(args) and all(a.nargs != -1 for a in args):
                    return None if cmd.allow_extra_args or cmd.context_settings.get("allow_extra_args") else f"`{path}`: unexpected argument {word}"
                got, i = got + 1, i + 1
            if not nested:
                if unknown:
                    return f"`praisonai` has no option {unknown}"
                need = [a.name for a in args if a.required][got:]
                need += [p.opts[0] for p in cmd.params if p.required and p not in args and p not in seen]
                return f"`{path}` needs {', '.join(need)}" if need and not {"--help", "-h"} & set(words) else None


def cli_lines(code):
    lines = code.split("\n")
    i = 0
    while i < len(lines):
        start, text = i, lines[i].strip()
        while text.endswith("\\") and i + 1 < len(lines):
            i += 1
            text = text[:-1] + " " + lines[i].strip()
        i += 1
        text = re.sub(r"^(?:[$>%]\s+)?(?:[A-Z_][A-Z0-9_]*=\S*\s+)*(?:(?:sudo|nohup|time|exec)\s+)?", "", text)
        lead = re.search(r"^[^#]*?(?:&&\s*|\|\s*|\$\(|\b(?:if|if !|python3? -m)\s+)(?=praisonai\s)", text)
        text = text[lead.end():] if lead else text
        if re.match(r"praisonai\s", text):
            while text.count('"') % 2 and i < len(lines):
                text += "\n" + lines[i]
                i += 1
            yield start + 1, text


def words_of(text):
    if re.match(r"praisonai\s+[\"']", text) or '"$@"' in text:
        return None  # a bare prompt, or a shell function
    text = re.sub(r"<[A-Za-z][\w .|-]*>", "PLACEHOLDER", text)
    for _ in range(2):  # the output of another command: $(date +%F), <(envsubst ...), nested once
        text = re.sub(r"[$<]\(\(?[^()]*\)\)?", "PLACEHOLDER", text)
    lexer = shlex.shlex(text, posix=True, punctuation_chars="|&;<>)")
    lexer.whitespace_split, lexer.commenters = True, "#"
    words = []
    for word in lexer:
        if re.fullmatch(r"[|&;<>)]+", word):
            break
        words.append(word)
    # A synopsis such as "praisonai run [OPTIONS]", "gateway {start,stop}" or "hooks add/remove" is checked up to there.
    for i, (before, word) in enumerate(zip(words, words[1:]), 1):
        if re.match(r"\[[A-Za-z-]|\{[\w-]+[,|}]|\u2026|\.\.\.", word) or (i < 4 and not before.startswith("-") and re.fullmatch(r"[a-z-]+(/[a-z-]+)+", word)):
            return words[1:i - before.startswith("-")] + ["--"]
    return words[1:]


# ---------------------------------------------------------------- gateway YAML, variables
def check_gateway_yaml(code, page=""):
    import yaml
    from praisonai_bot.bots._config_schema import GatewayConfigSchema
    from praisonaiagents.secrets import MISSING, SecretResolution, register_resolver
    # The schema would run the command, or read the file, that a sample names as the source of a secret.
    for source in ("exec", "file"):
        register_resolver(source, types.SimpleNamespace(resolve=lambda ref: SecretResolution(MISSING)))
    try:
        data = yaml.safe_load(code)
    except yaml.YAMLError as exc:
        if "\n---" not in code:
            mark = getattr(exc, "problem_mark", None)
            yield mark.line + 1 if mark else 1, "yaml", getattr(exc, "problem", None) or "not valid YAML"
        return
    if not isinstance(data, dict) or not ({"channels", "gateway"} & set(data) or "platform" in data and {"agent", "agents", "token"} & set(data)):
        return
    if {"jobs", "services", "roles", "steps", "apiVersion"} & set(data):
        return
    try:
        with quiet():
            GatewayConfigSchema(**data)
    except Exception as exc:
        for err in getattr(exc, "errors", list)():
            absent = re.search(r"No module named '(\w+)", err["msg"])
            if absent and absent[1] not in PACKAGES:
                continue  # the reader's own channel module
            own = re.search(r"\(platform '([^']+)'\)", err["msg"])
            if own and re.search(rf"register_platform\(\s*['\"]{re.escape(own[1])}['\"]", page):
                continue  # a channel that the page itself registers
            if isinstance(err.get("input"), str) and "${" in err["input"]:
                continue  # the gateway fills in the variable before it checks the value
            if err["type"] != "missing" and "No channels configured" not in err["msg"]:
                yield 1, "gateway-yaml", f"{'.'.join(map(str, err['loc']))}: {err['msg'][:120]}"


def known_env(source):
    """Variables the code reads: the packages, or a checkout that also holds the JS, Rust and app sources."""
    names = set()
    roots = [source] if source else [os.path.dirname(importlib.util.find_spec(p).origin) for p in PACKAGES]
    for root in roots:
        for folder, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in ("node_modules", "target", "dist", ".git")]
            for file in files:
                if file.endswith((".py", ".sh", ".yaml", ".yml", ".ts", ".tsx", ".mjs", ".rs", ".ps1")):
                    names.update(ENV.findall(open(os.path.join(folder, file), encoding="utf-8", errors="replace").read()))
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docs")
    ap.add_argument("--only", nargs="*", action="extend", help="pages to check, relative to the docs folder")
    ap.add_argument("--json", help="also write the problems to this file")
    ap.add_argument("--baseline", help="known problems; only problems that are not in it count")
    ap.add_argument("--update-baseline", action="store_true")
    ap.add_argument("--source", help="checkout of PraisonAI to look up environment variables in")
    opt = ap.parse_args()
    only = {os.path.normpath(p).replace(os.sep, "/") for p in opt.only or ()}
    for folder in filter(None, (opt.docs, opt.source)):
        if not os.path.isdir(folder):
            ap.error(f"no folder {folder}")
    if opt.update_baseline and not opt.baseline:
        ap.error("--update-baseline needs --baseline")
    for rel in only if not opt.update_baseline else ():  # a deleted page can still leave the baseline
        if not os.path.isfile(os.path.join(opt.docs, rel)):
            ap.error(f"no page {rel} in {opt.docs}")
    absent = [p for p in PACKAGES if not importlib.util.find_spec(p)]
    if absent:
        ap.error(f"not installed: {', '.join(absent)} (pip install praisonai praisonai-tools)")
    cli, env, found = Cli(), known_env(opt.source), []
    for folder, dirs, files in os.walk(opt.docs):
        dirs[:] = [d for d in dirs if d != "node_modules" and not (d == "reference" and folder.endswith("sdk"))]
        for file in sorted(files):
            path = os.path.join(folder, file)
            rel = os.path.relpath(path, opt.docs).replace(os.sep, "/")
            if not file.endswith((".mdx", ".md")) or (only and rel not in only):
                continue
            text = open(path, encoding="utf-8", errors="replace").read()

            def cli_problem(line, command, inline=False):
                try:
                    words = words_of(command)
                except ValueError:
                    return
                problem = words is not None and cli.check(words)
                # Prose may name a command without its arguments.
                if problem and not (inline and "` needs " in problem):
                    found.append((rel, line, "cli", problem))

            ignored, names, known = set(), {}, env.union(*OWN.findall(text))
            for m in FENCE.finditer(text):
                if IGNORE in text[:m.start()].rstrip().rpartition("\n")[2]:
                    ignored.update(range(text.count("\n", 0, m.start()) + 1, text.count("\n", 0, m.end()) + 2))
                    continue
                lang, code = (m[3] or "").lower(), textwrap.dedent(re.sub(rf"^[ \t]{{0,{len(m[1])}}}", "", m[4], flags=re.M))
                first = text.count("\n", 0, m.start(4)) + 1
                if m[2] == "```":
                    for n, line in enumerate(m[4].split("\n")):
                        if re.match(r"[ \t]*```\w", line):
                            found.append((rel, first + n, "fence", "a code block starts inside a code block: a ``` line is missing or too much"))
                if lang in SHELL:
                    for line, command in cli_lines(code):
                        cli_problem(first + line - 1, command)
                elif lang in ("python", "py", "yaml", "yml"):
                    for line, kind, problem in check_python(code, names) if lang[0] == "p" else check_gateway_yaml(code, text):
                        found.append((rel, first + line - 1, kind, problem))
            for number, line in enumerate(text.split("\n"), 1):
                if number in ignored:
                    continue
                for m in INLINE.finditer(line):
                    cli_problem(number, m[1], inline=True)
                for name in ENV.findall(line):
                    if name not in known and not re.search(r"\bthere (is|are) no\b", line, re.I):
                        found.append((rel, number, "env", f"{name} is not read by any package"))
    found = sorted(set(found))
    if opt.baseline:
        # Line numbers move with every edit, so a known problem is a count per page and text.
        pages = {}
        if os.path.exists(opt.baseline):
            with open(opt.baseline, encoding="utf-8") as fh:
                pages = json.load(fh)
        if opt.update_baseline:
            # With --only, the entries of the other pages stay as they are.
            pages = {rel: known for rel, known in pages.items() if only and rel not in only}
            for (rel, kind, problem), n in sorted(collections.Counter((f[0], f[2], f[3]) for f in found).items()):
                pages.setdefault(rel, {})[f"{kind}: {problem}"] = n
            with open(opt.baseline, "w", encoding="utf-8") as fh:
                json.dump(pages, fh, indent=1, sort_keys=True)
                fh.write("\n")
        new = []
        for item in found:
            page, text = pages.get(item[0], {}), f"{item[2]}: {item[3]}"
            if page.get(text, 0):
                page[text] -= 1
            else:
                new.append(item)
        found = new
        gone = sum(n for rel, page in pages.items() if not only or rel in only for n in page.values())
        if gone:
            print(f"{gone} known problems are gone: run again with --update-baseline")
    sys.stdout.reconfigure(errors="backslashreplace")  # a Windows console may lack the character
    for item in found:
        print("%s:%s: %s: %s" % item)
    if opt.json:
        with open(opt.json, "w", encoding="utf-8") as fh:
            json.dump(found, fh, indent=0)
    print(f"{len(found)} problems in {len({f[0] for f in found})} files")
    sys.stdout.flush()
    os._exit(1 if found else 0)


if __name__ == "__main__":
    main()
