"""A new PostgreSQL cluster per local run. There is deliberately no remote connection option."""

from __future__ import annotations

import contextlib
import importlib.util
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from ..encoding import require


def binaries():
    if os.environ.get("BENCH_PGBIN"):
        return Path(os.environ["BENCH_PGBIN"]).resolve()
    package = importlib.util.find_spec("pgserver")
    if package and package.origin:
        return Path(package.origin).parent / "pginstall/bin"
    if shutil.which("initdb"):
        return Path(shutil.which("initdb")).resolve().parent
    if shutil.which("pg_config"):
        return Path(subprocess.check_output(["pg_config", "--bindir"], text=True).strip())
    raise FileNotFoundError("PostgreSQL server tools absent. Set BENCH_PGBIN.")


class Cluster:
    def __init__(self, base):
        self.home = base
        self.bin = binaries()
        self.data = base / "data"
        self.sock = base / "socket"
        self.sock.mkdir(mode=0o700)
        self.env = {"PATH": os.environ.get("PATH", ""), "HOME": str(base), "TMPDIR": str(base), "LC_ALL": "C"}
        self.databases = set()

    def cmd(self, tool, *args):
        return subprocess.run(
            [self.bin / tool, *args], cwd=self.home, capture_output=True, timeout=90, env=self.env, check=True
        )

    def create(self, name):
        require(
            re.fullmatch("sd_(?:examples|club)(?:_[a-z0-9_]+)?", name) and name not in self.databases,
            "not a fresh lab database",
        )
        self.cmd("createdb", "-h", self.sock, "-U", "sdbench", "-O", "sdop", name)
        self.databases.add(name)
        return name

    def connect(self, name):
        import psycopg2

        require(name in self.databases, "use this run's local database")
        return psycopg2.connect(dbname=name, host=str(self.sock), user="sdop", port=5432, connect_timeout=10)


@contextlib.contextmanager
def postgres():
    if os.name != "posix" or os.geteuid() == 0:
        raise RuntimeError("use an unprivileged Unix account for the isolated database")
    with tempfile.TemporaryDirectory(prefix="sdpg-", dir="/tmp") as tmp:
        lab = Cluster(Path(tmp))
        lab.cmd(
            "initdb",
            "-D",
            lab.data,
            "-U",
            "sdbench",
            "--auth-local=trust",
            "--auth-host=reject",
            "--no-sync",
            "--no-locale",
            "-E",
            "UTF8",
        )
        # No TCP socket, no shared service and no access to an existing PGDATA.
        log = (lab.home / "engine.log").open("wb")
        try:
            proc = subprocess.Popen(
                [
                    lab.bin / "postgres",
                    "-D",
                    lab.data,
                    "-c",
                    "listen_addresses=",
                    "-c",
                    "unix_socket_directories=" + str(lab.sock),
                    "-c",
                    "unix_socket_permissions=0700",
                    "-c",
                    "timezone=UTC",
                ],
                env=lab.env,
                stdout=log,
                stderr=subprocess.STDOUT,
                cwd=tmp,
            )
            try:
                deadline = time.monotonic() + 35
                while proc.poll() is None and time.monotonic() < deadline:
                    try:
                        lab.cmd("pg_isready", "-h", lab.sock, "-U", "sdbench", "-d", "postgres")
                        break
                    except subprocess.CalledProcessError:
                        time.sleep(0.12)
                else:
                    raise RuntimeError("the private PostgreSQL cluster did not start")
                lab.cmd(
                    "createuser",
                    "-h",
                    lab.sock,
                    "-U",
                    "sdbench",
                    "--no-superuser",
                    "--no-createdb",
                    "--no-createrole",
                    "sdop",
                )
                yield lab
            finally:
                if proc.poll() is None:
                    try:
                        lab.cmd("pg_ctl", "-D", lab.data, "-m", "fast", "-w", "stop")
                    finally:
                        if proc.poll() is None:
                            proc.terminate()
                        try:
                            proc.wait(timeout=12)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                            proc.wait()
        finally:
            log.close()
