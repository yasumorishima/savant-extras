"""Turn a finished CI run on master into a GitHub issue, and close it again.

Called by .github/workflows/report.yml after "Tests", "Live Savant" or
"Publish to PyPI" finishes on master (push, weekly schedule or release; pull
requests are left to the PR page). One open issue per workflow:

- failed, no open issue  -> open "[auto] <workflow> failed on master"
- failed, issue open     -> comment on it (no pile of duplicates)
- passed, issue open     -> comment and close it
- passed, no issue       -> nothing

Standard library only, REST only. ``DRY_RUN=1`` reads for real and prints the
writes instead of sending them.
"""

import json
import os
import sys
import urllib.request

API = "https://api.github.com"

# What a failure of each workflow most likely means, for whoever reads the issue.
MEANING = {
    "Live Savant": (
        "Baseball Savant may have changed a parameter, a column or an address. "
        "Released versions may now return wrong or empty data, so this comes first."
    ),
    "Tests": (
        "The unit tests failed on master. On the weekly run with nothing merged, "
        "a new release of a dependency (pandas, requests, pytest) or of Python "
        "is the usual cause; after a merge, the merge itself."
    ),
    "Publish to PyPI": (
        "The new version may not be on PyPI, or its tag / GitHub release may be "
        "missing. Check https://pypi.org/project/savant-extras/ before re-running."
    ),
}


def issue_title(workflow):
    return f"[auto] {workflow} failed on master"


def api(method, path, data=None):
    req = urllib.request.Request(
        API + path,
        method=method,
        data=None if data is None else json.dumps(data).encode(),
        headers={
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read()
    return json.loads(body) if body else None


def find_open_issue(get, repo, title):
    page = 1
    while True:
        issues = get(f"/repos/{repo}/issues?state=open&per_page=100&page={page}")
        for it in issues:
            if "pull_request" not in it and it["title"] == title:
                return it["number"]
        if len(issues) < 100:
            return None
        page += 1


def failed_jobs(get, repo, run_id):
    jobs = get(f"/repos/{repo}/actions/runs/{run_id}/jobs?per_page=100")["jobs"]
    lines = []
    for job in jobs:
        if job.get("conclusion") not in ("failure", "timed_out", "cancelled"):
            continue
        steps = [s["name"] for s in job.get("steps") or [] if s.get("conclusion") == "failure"]
        line = f"- `{job['name']}`"
        if steps:
            line += " — step: " + ", ".join(f"`{s}`" for s in steps)
        lines.append(line)
    return lines


def plan(get, env):
    """Return the writes to make, as (method, path, data) tuples."""
    repo, workflow = env["REPO"], env["WORKFLOW"]
    run_id, conclusion = env["RUN_ID"], env["CONCLUSION"]
    run_url = f"https://github.com/{repo}/actions/runs/{run_id}"
    where = f"`{env['EVENT']}` run, commit {env['SHA'][:7]}"
    title = issue_title(workflow)
    num = find_open_issue(get, repo, title)

    if conclusion == "success":
        if num is None:
            return []
        return [
            ("POST", f"/repos/{repo}/issues/{num}/comments",
             {"body": f"Passed again ({where}): {run_url}\nClosing automatically."}),
            ("PATCH", f"/repos/{repo}/issues/{num}",
             {"state": "closed", "state_reason": "completed"}),
        ]

    jobs = failed_jobs(get, repo, run_id) or ["- (no failed job listed; open the run)"]
    detail = f"**{conclusion}** ({where}): {run_url}\n\n" + "\n".join(jobs)
    if num is not None:
        return [("POST", f"/repos/{repo}/issues/{num}/comments",
                 {"body": "Failed again — " + detail})]
    body = (
        f"The `{workflow}` workflow on `master` ended with {detail}\n\n"
        f"{MEANING.get(workflow, '')}\n\n"
        f"This issue was opened automatically by `.github/workflows/report.yml`. "
        f"Later failures comment here; it closes itself when `{workflow}` next passes on master."
    )
    return [("POST", f"/repos/{repo}/issues", {"title": title, "body": body})]


def main():
    env = {k: os.environ[k] for k in ("REPO", "WORKFLOW", "RUN_ID", "CONCLUSION", "EVENT", "SHA")}
    writes = plan(lambda path: api("GET", path), env)
    for method, path, data in writes:
        if os.environ.get("DRY_RUN"):
            print("DRY RUN:", method, path, json.dumps(data, ensure_ascii=False, indent=1))
        else:
            api(method, path, data)
            print(method, path, "done")
    if not writes:
        print("nothing to do")


if __name__ == "__main__":
    sys.exit(main())
