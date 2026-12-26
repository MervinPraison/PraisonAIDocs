#!/usr/bin/env python3
"""Tests for check_samples. They need praisonaiagents, praisonai and praisonai-tools installed."""

import json
import subprocess
import sys
from importlib import metadata
from pathlib import Path

import pytest

try:
    for package in ("praisonaiagents", "praisonai", "praisonai-tools"):
        metadata.version(package)
except metadata.PackageNotFoundError as exc:
    pytest.skip(f"{exc.name} is not installed", allow_module_level=True)

SCRIPT = Path(__file__).resolve().parent / "check_samples.py"


def check(folder, *options):
    done = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), str(folder), *options],
        capture_output=True, text=True, timeout=300, cwd=folder,
    )
    assert "Traceback" not in done.stderr, done.stderr
    return done.returncode, done.stdout


def page(folder, name, lang, code, before=""):
    (folder / name).parent.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(f"---\ntitle: x\n---\n\n{before}\n```{lang}\n{code}\n```\n", encoding="utf-8")


GOOD = {
    "import.mdx": ("python", "from praisonaiagents import Agent\nagent = Agent(name='a', instructions='b')\nagent.start('hi')"),
    "notebook.mdx": ("python", "!pip install praisonaiagents\nfrom praisonaiagents import Agent"),
    "signature.mdx": ("python", "def run(task: str) -> str: ..."),
    "old-names.mdx": ("python", "from praisonaiagents import Agent\nAgent(name='a', retrieval_config={}, thinking_budget=9)"),
    "alias.mdx": ("python", "from praisonaiagents.ui.a2a.types import Artifact\nArtifact(artifact_id='a', parts=[])"),
    "optional.mdx": ("python", "from praisonai.api.agent_invoke import router"),
    "none-now.mdx": ("python", "from praisonaiagents.background.runner import _bg_loop"),
    "shell-session.mdx": ("python", ">>> from praisonaiagents import Agent\n>>> Agent(name='a').name\n'a'"),
    "left-out.mdx": ("python", "from praisonaiagents import Agent\nAgent(name='a', ...)\nx = {'a': 1, ...}"),
    "other.mdx": ("python", "from somewhere import thing\nthing(1, two=3)"),
    "cli.mdx": ("bash", 'praisonai run --model gpt-6-luna "Explain tides"\npraisonai --version\npraisonai run "a" | grep --no-such b\npraisonai run [OPTIONS] --what'),
    "rebound.mdx": ("python", "from praisonaiagents import Agent\na = Agent(name='a')\nprint(a.name)\na = open('x')\na.read()"),
    "instance.mdx": ("python", "from praisonaiagents import Agent\na = Agent(name='a')\nprint(a.name)"),
    "own-name.mdx": ("python", "from praisonaiagents import tool\ndef use(tool):\n    tool(1, 2, 3)"),
    "prose.mdx": ("text", "x\n```\n`praisonai session show` reads `PRAISONAI_HOME`.\n```text"),
    "sdk/reference/generated.mdx": ("python", "from praisonaiagents import DoesNotExist"),
    "excerpt.mdx": ("yaml", "gateway:\n  port: 8765"),
    "compose.mdx": ("yaml", "services:\n  a: 1\nchannels: 3"),
    "after.mdx": ("bash", 'praisonai run "Explain tides" --session q3\npraisonai run "hi" --session b-$(git branch --show-current)'),
    "variable.mdx": ("yaml", "gateway:\n  durable_runs: ${DURABLE}"),
    "own-variable.mdx": ("python", "import os\nkey = os.getenv('PRAISONAI_MY_OWN_KEY')"),
    "deploy.mdx": ("yaml", "name: x\nplatform: docker\nport: 8080"),
    "gateway.mdx": ("yaml", "agents:\n  a:\n    instructions: hi\nchannels:\n  telegram:\n    token: x"),
    "own-channel.mdx": ("yaml", "channels:\n  chat:\n    adapter: 'my_company.adapters:Bot'"),
}

BAD = {
    "import.mdx": ("python", "from praisonaiagents import DoesNotExist", "import: praisonaiagents has no DoesNotExist"),
    "module.mdx": ("python", "import praisonaiagents.nowhere", "import: no module praisonaiagents.nowhere"),
    "keyword.mdx": ("python", "from praisonaiagents import Agent\nAgent(nme='a')", "keyword: Agent() has no argument nme="),
    "arguments.mdx": ("python", "from praisonaiagents import tool\ntool(1, 2, 3)", "arguments: tool(): too many"),
    "method.mdx": ("python", "from praisonaiagents import Agent\na = Agent(name='a')\na.fly()", "attribute: Agent has no fly"),
    "call.mdx": ("python", "from praisonaiagents import Agent\na = Agent(name='a')\na.chat()", "arguments: Agent.chat(): missing"),
    "syntax.mdx": ("python", "def run(task) -> str", "syntax: "),
    "option.mdx": ("bash", 'praisonai run --no-such-option "hi"', "cli: `praisonai run` has no option --no-such-option"),
    "continued.mdx": ("bash", 'praisonai run \\\n  --no-such-option "hi"', "has no option --no-such-option"),
    "two-lines.mdx": ("bash", 'praisonai run "first\nsecond" --no-such-option', "has no option --no-such-option"),
    "needs.mdx": ("bash", "praisonai session show", "cli: `praisonai session show` needs session_id"),
    "extra.mdx": ("bash", "praisonai session list extra", "unexpected argument extra"),
    "group.mdx": ("bash", "praisonai session nonsense", "cli: `praisonai session` has no command nonsense"),
    "alone.mdx": ("bash", "praisonai --no-such-flag", "cli: `praisonai` has no option --no-such-flag"),
    "value.mdx": ("bash", "praisonai chat --model", "cli: `praisonai chat` needs a value for --model"),
    "pipe.mdx": ("bash", "cat a.log | praisonai run --nope x", "cli: `praisonai run` has no option --nope"),
    "synopsis.mdx": ("bash", "praisonai recipe nothing [OPTIONS]", "cli: `praisonai recipe` has no command nothing"),
    "command.mdx": ("bash", "praisonai nonsense --foo", "cli: `praisonai nonsense` is no command"),
    "gateway.mdx": ("yaml", "gateway:\n  prot: 8765\nchannels:\n  telegram:\n    token: x", "gateway-yaml: "),
    "yaml.mdx": ("yaml", "channels:\n  telegram: [", "yaml: "),
    "prose.mdx": ("text", "x\n```\nRun `praisonai nonsense` now.\n```text", "cli: `praisonai nonsense` is no command"),
    "variable.mdx": ("bash", "export PRAISONAI_NO_SUCH_VARIABLE=1", "env: PRAISONAI_NO_SUCH_VARIABLE is not read"),
}


def test_right_samples_pass(tmp_path):
    for name, (lang, code) in GOOD.items():
        page(tmp_path, name, lang, code)
    assert check(tmp_path) == (0, "0 problems in 0 files\n")


def test_each_kind_of_wrong_sample_is_found(tmp_path):
    for name, (lang, code, _) in BAD.items():
        page(tmp_path, name, lang, code)
    # A variable that only the checkout given with --source reads is no problem.
    (tmp_path / "code.py").write_text("PRAISONAI_ONLY_IN_SOURCE")
    page(tmp_path, "source.mdx", "text", "PRAISONAI_ONLY_IN_SOURCE")
    status, out = check(tmp_path, "--source", str(tmp_path), "--json", str(tmp_path / "out.json"))
    assert status == 1 and len(json.loads((tmp_path / "out.json").read_text())) == len(BAD)
    lines = out.splitlines()
    for name, (_, _, problem) in BAD.items():
        assert any(line.startswith(f"{name}:") and problem in line for line in lines), (name, out)
    assert lines[-1] == f"{len(BAD)} problems in {len(BAD)} files"


def test_a_sample_uses_the_imports_of_earlier_samples(tmp_path):
    first = "from praisonaiagents import Agent\n```\n\n```python\n"
    page(tmp_path, "a.mdx", "python", first + "Agent(nme='a')")
    assert "a.mdx:11: keyword: Agent() has no argument nme=" in check(tmp_path)[1]
    page(tmp_path, "a.mdx", "python", first + "from other import Agent\nAgent(nme='a')")
    assert check(tmp_path)[0] == 0


def test_text_at_the_margin_of_an_indented_block(tmp_path):
    (tmp_path / "a.mdx").write_text('  ```python\n  x = """\ntext\n"""\n  ```\n', encoding="utf-8")
    assert check(tmp_path)[0] == 0


def test_missing_end_of_a_block(tmp_path):
    (tmp_path / "a.mdx").write_text("```python\nx = 1\n\n```python\ny = 1\n```\n", encoding="utf-8")
    assert "a.mdx:4: fence: " in check(tmp_path)[1]


def test_marked_block_is_skipped(tmp_path):
    code = "praisonai nonsense  # PRAISONAI_NO_SUCH_VARIABLE"
    page(tmp_path, "a.mdx", "bash", code, before="{/* check-samples: ignore */}")
    assert check(tmp_path)[0] == 0


def test_command_of_a_secret_is_not_run(tmp_path):
    ran = tmp_path / "ran"
    command = json.dumps(f'"{Path(sys.executable).as_posix()}" -c "open(\'{ran.as_posix()}\', \'w\')"')
    page(tmp_path, "a.mdx", "yaml", f"channels:\n  telegram:\n    token: {{source: exec, id: {command}}}")
    assert check(tmp_path)[0] == 0
    assert not ran.exists()


@pytest.mark.parametrize("options", [("--only", "nowhere.mdx"), ("--source", "nowhere"), ("--update-baseline",)])
def test_wrong_arguments_are_refused(tmp_path, options):
    assert check(tmp_path, *options) == (2, "")


def test_only_can_be_given_several_times(tmp_path):
    for name in ("a.mdx", "b.mdx", "c.mdx"):
        page(tmp_path, name, "python", "from praisonaiagents import DoesNotExist")
    assert "2 problems in 2 files" in check(tmp_path, "--only", "a.mdx", "--only", "b.mdx")[1]


def test_baseline_lets_known_problems_pass_and_new_ones_fail(tmp_path):
    docs, baseline = tmp_path / "docs", tmp_path / "baseline.json"
    docs.mkdir()
    code = "from praisonaiagents import DoesNotExist"
    page(docs, "a.mdx", "python", code)
    page(docs, "b.mdx", "python", code)
    broken = "def run():\nx = 1"  # Python names a line in the text of this problem
    page(docs, "c.mdx", "python", broken)
    options = ("--baseline", str(baseline))
    assert check(docs, *options)[0] == 1  # no baseline yet
    assert check(docs, *options, "--update-baseline")[0] == 0
    # The line may move; the same mistake a second time is new.
    page(docs, "a.mdx", "python", "\n\n" + code)
    page(docs, "c.mdx", "python", "\n\n" + broken)
    assert check(docs, *options)[0] == 0
    page(docs, "a.mdx", "python", code + "\n" + code)
    status, out = check(docs, *options)
    assert status == 1 and "1 problems in 1 files" in out
    # A corrected page is reported, and --only updates that page alone.
    page(docs, "a.mdx", "python", "from praisonaiagents import Agent")
    status, out = check(docs, *options)
    assert status == 0 and "1 known problems are gone" in out
    assert check(docs, *options, "--update-baseline", "--only", "a.mdx")[0] == 0
    assert set(json.loads(baseline.read_text())) == {"b.mdx", "c.mdx"}
