"""Tests for .github/scripts/report_run.py and the report.yml trigger list."""

import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"

_spec = importlib.util.spec_from_file_location(
    "report_run", ROOT / ".github" / "scripts" / "report_run.py"
)
report_run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(report_run)

REPO = "owner/repo"


def _env(workflow="Live Savant", conclusion="failure"):
    return {
        "REPO": REPO,
        "WORKFLOW": workflow,
        "RUN_ID": "123",
        "CONCLUSION": conclusion,
        "EVENT": "schedule",
        "SHA": "abcdef1234567890",
    }


def _fake_get(open_issues, jobs=None):
    calls = []

    def get(path):
        calls.append(path)
        if path.startswith(f"/repos/{REPO}/issues?"):
            page = int(path.rsplit("page=", 1)[1])
            return open_issues[(page - 1) * 100 : page * 100]
        if path.startswith(f"/repos/{REPO}/actions/runs/123/jobs"):
            return {"jobs": jobs or []}
        raise AssertionError(f"unexpected GET {path}")

    get.calls = calls
    return get


FAILED_JOBS = [
    {"name": "live", "conclusion": "failure",
     "steps": [{"name": "Install dependencies", "conclusion": "success"},
               {"name": "Run live tests", "conclusion": "failure"}]},
    {"name": "other", "conclusion": "success", "steps": []},
]


def test_failure_without_issue_opens_one():
    writes = report_run.plan(_fake_get([], FAILED_JOBS), _env())
    assert len(writes) == 1
    method, path, data = writes[0]
    assert (method, path) == ("POST", f"/repos/{REPO}/issues")
    assert data["title"] == "[auto] Live Savant failed on master"
    assert "https://github.com/owner/repo/actions/runs/123" in data["body"]
    assert "`live` — step: `Run live tests`" in data["body"]
    assert "`other`" not in data["body"]
    assert "Baseball Savant may have changed" in data["body"]
    assert "abcdef1" in data["body"]


def test_failure_with_open_issue_comments_instead_of_duplicating():
    issues = [{"number": 7, "title": "[auto] Live Savant failed on master"}]
    writes = report_run.plan(_fake_get(issues, FAILED_JOBS), _env())
    assert [(m, p) for m, p, _ in writes] == [("POST", f"/repos/{REPO}/issues/7/comments")]
    assert writes[0][2]["body"].startswith("Failed again")


def test_success_closes_open_issue():
    issues = [{"number": 7, "title": "[auto] Tests failed on master"}]
    writes = report_run.plan(_fake_get(issues), _env("Tests", "success"))
    assert [(m, p) for m, p, _ in writes] == [
        ("POST", f"/repos/{REPO}/issues/7/comments"),
        ("PATCH", f"/repos/{REPO}/issues/7"),
    ]
    assert writes[1][2]["state"] == "closed"


def test_success_without_issue_does_nothing_and_skips_jobs_lookup():
    get = _fake_get([])
    assert report_run.plan(get, _env("Tests", "success")) == []
    assert not any("/jobs" in c for c in get.calls)


def test_other_workflows_issue_and_pull_requests_are_not_matched():
    issues = [
        {"number": 1, "title": "[auto] Tests failed on master"},
        {"number": 2, "title": "[auto] Live Savant failed on master", "pull_request": {}},
    ]
    writes = report_run.plan(_fake_get(issues, FAILED_JOBS), _env())
    assert writes[0][1] == f"/repos/{REPO}/issues"


def test_issue_on_second_page_is_found():
    issues = [{"number": n, "title": f"other {n}"} for n in range(100)]
    issues.append({"number": 500, "title": "[auto] Live Savant failed on master"})
    writes = report_run.plan(_fake_get(issues, FAILED_JOBS), _env())
    assert writes[0][1] == f"/repos/{REPO}/issues/500/comments"


def test_timed_out_is_reported_like_a_failure():
    jobs = [{"name": "live", "conclusion": "timed_out", "steps": []}]
    writes = report_run.plan(_fake_get([], jobs), _env(conclusion="timed_out"))
    assert writes[0][2]["body"].count("`live`") == 1
    assert "timed_out" in writes[0][2]["body"]


def _workflow_name(path):
    m = re.search(r"^name:\s*(.+?)\s*$", path.read_text(encoding="utf-8"), re.M)
    return m.group(1).strip("\"'")


def test_report_yml_watches_every_other_workflow_by_its_exact_name():
    text = (WORKFLOWS / "report.yml").read_text(encoding="utf-8")
    listed = re.search(r"^\s*workflows:\s*\[(.*)\]\s*$", text, re.M).group(1)
    watched = {w.strip().strip("\"'") for w in listed.split(",")}
    others = {
        _workflow_name(p) for p in WORKFLOWS.glob("*.yml") if p.name != "report.yml"
    }
    assert watched == others


@pytest.mark.parametrize("workflow", ["Tests", "Live Savant", "Publish to PyPI"])
def test_every_watched_workflow_has_an_explanation(workflow):
    assert report_run.MEANING[workflow]
