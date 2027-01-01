"""Himalaya local Maildir. The only permitted message mutation is adding one draft."""

import email.policy
import hashlib
import json
import os
import subprocess
import tempfile
from email.parser import BytesParser
from pathlib import Path


def check_message(raw: bytes, attachment: Path):
    draft = BytesParser(policy=email.policy.default).parsebytes(raw)
    if draft.get_all("Subject", []) != [attachment.name] or str(draft["To"]) != "b@example.org":
        raise ValueError("recipient or subject mismatch")
    if draft["Cc"] or draft["Bcc"] or str(draft["From"]) != "alice@example.org":
        raise ValueError("sender or reply scope changed")
    text = draft.get_body(preferencelist=("plain",))
    if text is None or text.get_content().strip() != attachment.name:
        raise ValueError("incorrect body")
    files = list(draft.iter_attachments())
    if (
        len(files) != 1
        or files[0].get_filename() != attachment.name
        or files[0].get_payload(decode=True) != attachment.read_bytes()
    ):
        raise ValueError("wrong attachment")
    return True


def verify_draft(raw: bytes, attachment: Path, count: int, sent_count: int):
    if count != 1 or sent_count != 0:
        raise ValueError("unexpected mail side effects")
    check_message(raw, attachment)
    return dict(
        product="Himalaya",
        drafts=count,
        sent=sent_count,
        attachment_sha256=hashlib.sha256(attachment.read_bytes()).hexdigest(),
        reopened=True,
        recipients=1,
        send_transport=False,
    )


def run(binary: Path, attachment: Path):
    binary = binary.resolve()
    attachment = attachment.resolve()
    if attachment.name != "pricelist-example.xlsx":
        raise ValueError("select the documented Odoo price-list example")
    with tempfile.TemporaryDirectory(prefix="sd-draft-") as td:
        home = Path(td)
        mail = home / "mail"
        for name in ("Drafts", "Sent", "INBOX", "Archive"):
            for part in ("cur", "new", "tmp"):
                (mail / name / part).mkdir(parents=True)
        conf = home / "local.toml"
        conf.write_text(
            '[accounts.practice]\ndefault=true\nemail="alice@example.org"\nmaildir.root = '
            + json.dumps(str(mail))
            + '\nmaildir.layout = "fs"\n',
            encoding="utf-8",
        )

        def call(*args):
            env = dict(HOME=td, USERPROFILE=td, TMPDIR=td, PATH=os.environ["PATH"], XDG_CONFIG_HOME=td)
            if (
                tuple(args[:2])
                not in {
                    ("message", "compose"),
                    ("message", "add"),
                    ("message", "read"),
                    ("--json", "envelope"),
                }
                or "--send" in args
            ):
                raise ValueError("operation outside local draft policy")
            process = subprocess.run(
                [binary, "-c", conf, *args], capture_output=True, timeout=20, cwd=td, env=env
            )
            if process.returncode:
                raise RuntimeError("Himalaya did not finish the local operation")
            return process.stdout

        def listing(name):
            res = json.loads(call("--json", "envelope", "list", "-m", name))
            if res["errors"] or res["nextPage"] is not None or len(res["envelopes"]) != res["total"]:
                raise ValueError("invalid mailbox result")
            return res["envelopes"]

        if listing("Sent") or listing("Drafts"):
            raise ValueError("not a clean account")
        path = home / "material.eml"
        path.write_bytes(
            call(
                "message",
                "compose",
                "--to",
                "b@example.org",
                "--subject",
                attachment.name,
                "--body",
                attachment.name,
                "--attach",
                str(attachment),
            )
        )
        call("message", "add", "-m", "Drafts", "--flag", "draft", str(path))
        rows = listing("Drafts")
        if len(rows) != 1 or "draft" not in {f["iana"] for f in rows[0]["flags"]}:
            raise ValueError("not a saved draft")
        raw = call("message", "read", "-m", "Drafts", "--raw", rows[0]["id"])
        if (
            sum(1 for path in mail.rglob("*") if path.is_file() and path.parent.name in {"cur", "new", "tmp"})
            != 1
        ):
            raise ValueError("unexpected extra message")
        return verify_draft(raw, attachment, len(rows), len(listing("Sent")))
