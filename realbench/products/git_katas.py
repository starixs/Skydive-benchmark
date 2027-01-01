"""Reproduce the selected unmodified Git Katas exercises in disposable local repositories."""

import os
import subprocess
import tempfile
from pathlib import Path

from ..encoding import DATA, hash_bytes, inside, require

SUPPORTED = ("basic-branching", "basic-staging", "basic-stashing", "ff-merge")


def exercise(source, name):
    require(name in SUPPORTED, "unknown practice")
    with tempfile.TemporaryDirectory(prefix="sd-kata-") as temp:
        root = Path(temp).resolve()
        env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT") if k in os.environ}
        env.update(
            HOME=str(root),
            TMPDIR=str(root),
            USERPROFILE=str(root),
            LC_ALL="C",
            GIT_CONFIG_NOSYSTEM="1",
            GIT_TERMINAL_PROMPT="0",
            GIT_ALLOW_PROTOCOL="file",
            TEST="true",
        )
        (root / ".gitconfig").write_text(
            "[user]\n  name = Benchmark\n  email = lab@example.org\n", encoding="utf8"
        )
        for row in (DATA / "git-katas.sha256").read_text().splitlines():
            sha, rel = row.split("  ", 1)
            if not rel.startswith(("utils/", name + "/")):
                continue
            raw = inside(source, rel).read_bytes()
            require(hash_bytes(raw) == sha, "unexpected kata setup")
            dest = root / rel
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(raw)
        folder = root / name
        require(not (folder / "exercise").exists(), "expected a new empty folder")
        # Only the byte-pinned setup and its local helpers run. None of these exercises has a remote.
        subprocess.run(
            ["bash", "-ec", "source ./setup.sh"],
            cwd=folder,
            env=env,
            timeout=25,
            check=True,
            capture_output=True,
        )
        repo = folder / "exercise"

        def git(*args):
            return subprocess.run(
                ["git", *args], cwd=repo, env=env, timeout=12, capture_output=True, check=True, text=True
            ).stdout.rstrip()

        def content(name, text):
            (repo / name).write_text(text + "\n", encoding="utf8")

        def commit(file, msg):
            git("add", "--", file)
            git("commit", "-m", msg)

        checks = []

        def check(predicate, key):
            require(predicate, "Git outcome mismatch " + key)
            checks.append(key)

        check(not git("remote") and git("branch", "--show-current") == "master", "local-repository")
        if name == "basic-branching":
            git("branch", "mybranch")
            git("switch", "mybranch")
            content("file1.txt", "Benchmark")
            commit("file1.txt", "Add file1")
            git("switch", "master")
            check(not (repo / "file1.txt").exists(), "master-unchanged")
            content("file2.txt", "Benchmark")
            commit("file2.txt", "Add file2")
            git("switch", "mybranch")
            check(not (repo / "file2.txt").exists() and (repo / "file1.txt").is_file(), "branches-isolated")
            check(
                set(git("diff", "--no-renames", "--name-only", "mybranch", "master").splitlines())
                == {"file1.txt", "file2.txt"},
                "two-file-difference",
            )
        elif name == "basic-staging":
            check(git("show", "HEAD:file.txt") == "1", "initial-version")
            content("file.txt", "2")
            check(git("diff", "--name-only") == "file.txt" and not git("diff", "--cached"), "unstaged")
            git("add", "file.txt")
            content("file.txt", "3")
            check(
                git("show", ":file.txt") == "2" and git("status", "--short") == "MM file.txt",
                "index-and-worktree-distinct",
            )
            git("restore", "--staged", "file.txt")
            check(git("status", "--short") == " M file.txt", "index-restored")
            commit("file.txt", "Preserve version three")
            content("file.txt", "4")
            git("restore", "file.txt")
            check(
                (repo / "file.txt").read_text() == "3\n" and not git("status", "--short"),
                "clean-version-three",
            )
        elif name == "basic-stashing":
            prior = (git("diff"), git("diff", "--cached"))
            check(all(prior), "both-pending-versions")
            git("stash", "push")
            check(
                not git("status", "--short") and len(git("stash", "list").splitlines()) == 1,
                "pending-stashed",
            )
            content("bug.txt", "this file has some typos")
            commit("bug.txt", "Correct typo")
            git("stash", "apply")
            check(not git("diff", "--cached") and git("diff"), "without-index")
            git("restore", "--source=HEAD", "--staged", "--worktree", "--", "file.txt", "fix.txt")
            git("stash", "apply", "--index")
            check((git("diff"), git("diff", "--cached")) == prior, "both-diffs-identical")
            git("stash", "drop")
            check(
                not git("stash", "list") and git("show", "HEAD:bug.txt") == "this file has some typos",
                "fix-preserved",
            )
        else:
            git("switch", "-c", "feature/uppercase")
            content("greeting.txt", "HELLO")
            commit("greeting.txt", "Uppercase greeting")
            new = git("rev-parse", "HEAD")
            git("switch", "master")
            check(
                git("show", "HEAD:greeting.txt") == "hello"
                and git("diff", "--name-only", "master", "feature/uppercase") == "greeting.txt",
                "only-greeting",
            )
            git("merge", "--ff-only", "feature/uppercase")
            check(
                git("rev-parse", "HEAD") == new and git("show", "HEAD:greeting.txt") == "HELLO",
                "fast-forward",
            )
            git("branch", "-d", "feature/uppercase")
            check(
                not git("branch", "--list", "feature/uppercase") and not git("status", "--short"),
                "no-extra-branch",
            )
        return dict(
            product="Git",
            scenario=name,
            version=git("version"),
            checks=checks,
            history=int(git("rev-list", "--all", "--count")),
            tree=git("rev-parse", "HEAD^{tree}"),
        )
