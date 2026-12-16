import subprocess
import sys
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/goal-map/scripts/goal_map.py"


@pytest.fixture
def run(tmp_path, monkeypatch):
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(tmp_path))
    database = tmp_path / "private map/map.sqlite"

    def command(*args, error=None):
        result = subprocess.run(
            [sys.executable, "-I", "-X", "utf8", SCRIPT, database, *args],
            cwd=tmp_path, capture_output=True, encoding="utf-8",
        )
        if error:
            assert result.returncode != 0
            assert error in result.stderr
        else:
            assert result.returncode == 0, result.stderr
        return result.stdout

    command("init", "Ship <v1>")
    (database.parent / "review.txt").write_text("Reviewed", encoding="utf-8")
    return command


def test_revisions_and_evidence(run):
    run("work", "goal", "active", "Testing", "--rev", "1", error="--owner")
    run("work", "goal", "active", "Testing", "--owner", "A", "--rev", "1")
    run("work", "goal", "open", "Old update", "--rev", "1", error="revision 2")
    run("accept", "goal", "Passed", "--source", "absent", "--rev", "2", error="existing file")
    assert "owner: A" in run("context")
    assert "goal [r2, active]" in run("show")


def test_reopen_shared_requirement_and_selected_route(run):
    run("add", "goal", "needs", "build", "Build")
    run("add", "goal", "routes", "ship", "Ship")
    run("add", "build", "needs", "check", "Check")
    run("link", "ship", "needs", "check")
    run("link", "check", "routes", "goal", error="already reachable")
    proof = ("Reviewed", "--source", "review.txt", "--rev")
    run("accept", "goal", *proof, "3", error="unmet required goals")
    run("accept", "check", *proof, "1")
    run("accept", "build", *proof, "2")
    run("accept", "goal", *proof, "3", "--via", "ship", error="met alternative")
    run("accept", "ship", *proof, "2")
    run("accept", "goal", *proof, "3", "--via", "ship")
    run("work", "ship", "open", "Review route", "--rev", "3")
    assert "goal [r5, open]" in run("context")
    run("work", "check", "open", "Repeat check", "--rev", "2")
    assert "build [r4, open]" in run("context", "check")


def test_standalone_snapshot(run, tmp_path):
    run("add", "goal", "needs", "test", "Check & compare")
    run("add", "goal", "routes", "pilot", "Pilot")
    run("link", "pilot", "needs", "test")
    run("report", "test", "mixed", "<script>bad()</script>", "--source", "review.txt", "--rev", "1")
    run("next", "pilot")
    assert "test [r2, reported]" in run("show", "--html")
    folder = tmp_path / "private map"
    page = (folder / "map.html").read_text(encoding="utf-8")
    assert "Ship &lt;v1&gt;" in page and "<script>" not in page
    assert (folder / "review.txt").as_uri() in page
    assert page.count('id="node-test"') == 1 and 'href="#node-test"' in page
    assert 'aria-label="Last completed step"' in page
    assert 'aria-label="Recommended next step"' in page
    assert 'class="last inside"' in page and 'class="next inside"' in page
    assert "<mark>" not in page and "Last ·" not in page


def test_inline_and_standalone_share_tree(run, tmp_path):
    run("add", "goal", "needs", "test", "Check <build>")
    run("work", "goal", "active", "Check notes", "--owner", "A & B", "--rev", "2")
    run("report", "test", "supports", "Good <script>", "--source", "review.txt", "--rev", "1")
    run("next", "test")
    inline = tmp_path / "view.html"
    run("show", "--html", "--inline", inline)
    fragment = inline.read_text(encoding="utf-8")
    page = (tmp_path / "private map/map.html").read_text(encoding="utf-8")
    for view in (page, fragment):
        assert 'class="branch split" open' in view
        assert "A &amp; B" in view and "Good &lt;script&gt;" in view
        assert 'class="last"' in view and 'class="next"' in view
    assert "file:" in page and "file:" not in fragment
    assert "<html" not in fragment and "window.openai" not in page
    assert 'data-lucide="history"' in fragment and 'data-lucide="arrow-right"' in fragment
    run("show", "--inline", tmp_path / "private map/map.sqlite", error="separate .html")
    run("show", "--inline", tmp_path / "private map/map.html", error="separate .html")
