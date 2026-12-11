"""Validate a member's work, push the assigned branch, and open its pull request."""

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "GH_HOST": "github.com", "GIT_TERMINAL_PROMPT": "0",
       "PYTHONIOENCODING": "utf-8"}
GIT_REMOTE = ["git", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential"]


def run(*args, cwd=ROOT, env=ENV, body=None):
    result = subprocess.run(args, cwd=cwd, env=env, input=body, stdout=subprocess.PIPE,
                            encoding="utf-8", check=True)
    return result.stdout.rstrip("\n")


def before_deadline(deadline):
    if datetime.now(timezone.utc) >= deadline:
        raise ValueError("제출 마감이 지나 게시를 중단합니다.")


def scoped(names, allowed):
    for name in filter(None, names.split("\0")):
        if not any(name == folder or name.startswith(folder + "/") for folder in allowed):
            raise ValueError(f"담당 범위 밖의 파일이 포함되어 있습니다: {name}")


def current_pr(repo, branch, base):
    result = run("gh", "pr", "list", "--repo", repo, "--head", branch, "--base", base,
                 "--state", "all", "--json", "number,url,state,isCrossRepository")
    prs = [pr for pr in json.loads(result) if not pr["isCrossRepository"]]
    for pr in prs:
        if pr["state"] == "OPEN":
            return pr["url"]
    if prs:
        raise ValueError(f"이미 종료된 PR입니다: {prs[0]['url']}")
    return None


def publish(name):
    config = json.loads(run("git", "show", "HEAD:team.json"))
    base = config["default_branch"]
    active_branch = run("git", "branch", "--show-current")
    if not active_branch or active_branch == base:
        raise ValueError("담당 작업 브랜치에서 실행하세요.")
    url = config["repository"].removesuffix(".git").rstrip("/")
    repo = url.removeprefix("https://github.com/")
    origin = run("git", "config", "--get", "remote.origin.url").rstrip("/").removesuffix(".git")
    if not url.startswith("https://github.com/") or origin not in (
        url, f"git@github.com:{repo}", f"ssh://git@github.com/{repo}"
    ):
        raise ValueError("origin이 팀 저장소와 일치해야 합니다.")
    remote = url + ".git"
    user = json.loads(run("gh", "api", "user", "--hostname", "github.com"))
    login = user["login"]
    run(*GIT_REMOTE, "fetch", "--no-tags", remote, f"refs/heads/{base}")
    upstream = run("git", "rev-parse", "FETCH_HEAD")
    team = json.loads(run("git", "show", f"{upstream}:team.json"))
    deadline = datetime.fromisoformat(team["submission_deadline"])
    before_deadline(deadline)
    member = next((item for item in team["members"] if item["name"] == name.strip()), None)
    if not member:
        raise ValueError("team.json에 등록된 팀원 이름을 입력하세요.")
    task = member["task"]
    branch = task["branch"]
    if active_branch != branch or branch == base:
        raise ValueError(f"담당 브랜치에서 실행하세요: {branch}")
    if member["github_login"] and member["github_login"].casefold() != login.casefold():
        raise ValueError(f"{member['name']}의 GitHub 계정으로 로그인하세요. 현재 계정: {login}")
    permission = json.loads(run("gh", "repo", "view", repo, "--json", "viewerPermission"))
    if permission["viewerPermission"] not in ("ADMIN", "MAINTAIN", "WRITE"):
        raise ValueError(f"{login} 계정의 저장소 쓰기 권한이 필요합니다. 협업 초대 수락 상태를 확인하세요.")

    current_pr(repo, branch, base)
    issue = str(task["issue"])
    if json.loads(run("gh", "issue", "view", issue, "--repo", repo, "--json", "state"))["state"] != "OPEN":
        raise ValueError(f"이슈 #{issue}가 이미 종료되었습니다.")
    ancestor = run("git", "merge-base", upstream, "HEAD")
    allowed = [p.rstrip("/") for p in task["publish_paths"]]
    scoped(run("git", "diff", "--cached", "--no-renames", "--name-only", "-z"), allowed)
    for commit in run("git", "rev-list", "--no-merges", f"{upstream}..HEAD").splitlines():
        scoped(run("git", "diff-tree", "--no-commit-id", "-r", "--no-renames",
                   "--name-only", "-z", commit), allowed)

    # Optional paths (for example a tests directory) may not exist for this task.
    paths = run("git", "--literal-pathspecs", "ls-files", "-z", "--cached", "--others",
                "--exclude-standard", "--", *allowed).split("\0")
    files = list(dict.fromkeys(path for path in paths if path))
    if files:
        run("git", "--literal-pathspecs", "add", "-A", "--", *files)
    run("git", "diff", "--cached", "--check")
    tree = run("git", "write-tree")
    delta = run("git", "diff", "--no-renames", "--name-only", "-z", ancestor, tree)
    scoped(delta, allowed)
    if not delta:
        raise ValueError("main에 반영할 담당 변경이 없습니다.")

    # Run checks on exactly the indexed tree, including locally committed work on retries.
    run_root = ROOT / "runs"
    run_root.mkdir(exist_ok=True)
    check = shlex.split(task["check"])
    output_index = check.index("--out") + 1
    check[output_index] = "runs/publish-check"
    with tempfile.TemporaryDirectory(dir=run_root, prefix="publish-") as work:
        run("git", "checkout-index", "--all", f"--prefix={Path(work).as_posix()}/")
        result = run(sys.executable, *check[1:], cwd=work)
        print(result, flush=True)
        if "docs/demo-preview.png" in allowed:
            snapshot = Path(work)
            preview = snapshot / "docs/demo-preview.png"
            generated = snapshot / check[output_index] / "preview.png"
            if not preview.is_file() or preview.read_bytes() != generated.read_bytes():
                raise ValueError("개인 합성 검증의 preview.png를 docs/demo-preview.png에 복사하세요.")
            readme = (snapshot / "README.md").read_text(encoding="utf-8")
            if not re.search(r"!\[[^\]]*\]\(<?(?:\./)?docs/demo-preview\.png>?\)", readme):
                raise ValueError("README에 docs/demo-preview.png를 가리키는 이미지를 추가하세요.")

    if run("git", "write-tree") != tree or run("git", "branch", "--show-current") != branch:
        raise ValueError("검증 중 스테이징 내용 또는 브랜치가 변경되었습니다. 다시 실행하세요.")
    before_deadline(deadline)
    title = f"{member['name']} · {member['role']} (#{issue})"
    if run("git", "rev-parse", "HEAD^{tree}") != tree:
        email = f"{user['id']}+{login}@users.noreply.github.com"
        author = {**ENV, "GIT_AUTHOR_NAME": login, "GIT_AUTHOR_EMAIL": email,
                  "GIT_COMMITTER_NAME": login, "GIT_COMMITTER_EMAIL": email}
        run("git", "commit", "-m", title, env=author)
    sha = run("git", "rev-parse", "HEAD")
    if run("git", "rev-parse", f"{sha}^{{tree}}") != tree:
        raise ValueError("검증한 파일과 커밋이 다릅니다. 다시 실행하세요.")
    ref = f"refs/heads/{branch}"
    remote_head = run(*GIT_REMOTE, "ls-remote", remote, ref).split()
    pr = current_pr(repo, branch, base)
    if not remote_head or remote_head[0] != sha:
        before_deadline(deadline)
        run(*GIT_REMOTE, "push", remote, f"{sha}:{ref}")

    if not pr:
        before_deadline(deadline)
        body = (f"담당자 **{member['name']}** (@{login})\n\n"
                f"검증 통과: `{' '.join(check)}`\n\nCloses #{issue}\n")
        try:
            pr = run("gh", "pr", "create", "--repo", repo, "--head", branch, "--base", base,
                     "--title", title, "--body-file", "-", body=body)
        except subprocess.CalledProcessError:
            pr = current_pr(repo, branch, base)
            if not pr:
                raise
    print(f"{login}  {sha}\n{pr}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="team.json에 등록된 이름")
    try:
        publish(parser.parse_args().name)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
