"""Install reader-first guidance and Skills with reviewable plans and snapshots."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import uuid


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("maintainable-project-handoff", "lesson-design", "reader-first-rewrite", "install-readability")
START = b"<!-- codex-readability:begin -->"
END = b"<!-- codex-readability:end -->"
FORMAT = 1


class Conflict(Exception):
    """An installation needs a fresh plan or a reviewed conflict resolution."""


def absolute(path):
    return Path(os.path.abspath(Path(path).expanduser()))


def linked(path):
    if not os.path.lexists(path):
        return False
    info = path.lstat()
    return path.is_symlink() or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def check_path(path):
    for item in (path, *path.parents):
        if linked(item):
            raise Conflict(f"Linked path needs manual integration: {item}")


def fingerprint(path):
    check_path(path)
    if not path.exists():
        return None
    digest = hashlib.sha256()
    if path.is_file():
        digest.update(path.read_bytes())
        return "file:" + digest.hexdigest()
    if not path.is_dir():
        raise Conflict(f"Expected a file or directory: {path}")
    for item in sorted(path.rglob("*")):
        if linked(item):
            raise Conflict(f"Linked content needs manual integration: {item}")
        relative = item.relative_to(path).as_posix()
        if item.is_dir():
            digest.update(b"dir\0" + relative.encode("utf-8") + b"\0")
        elif item.is_file():
            digest.update(b"file\0" + relative.encode("utf-8") + b"\0")
            digest.update(hashlib.sha256(item.read_bytes()).digest())
        else:
            raise Conflict(f"Unsupported file type: {item}")
    return "tree:" + digest.hexdigest()


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            if os.name != "nt":
                os.chmod(temporary, 0o600)
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def state_path(home):
    return home / "readability-plugin" / "state.json"


def read_state(home):
    path = state_path(home)
    check_path(path)
    if not path.exists():
        return None
    value = load_json(path)
    if value.get("format") != FORMAT or value.get("package") != "codex-readability":
        raise Conflict(f"Unrecognized install state: {path}")
    return value


def profile(codex_home=None, skills_dir=None):
    home = absolute(codex_home or os.environ.get("CODEX_HOME", "~/.codex"))
    previous = read_state(home)
    skills = absolute(skills_dir or (previous or {}).get("skills_dir", "~/.agents/skills"))
    check_path(home)
    check_path(skills)
    if previous and previous["skills_dir"] != str(skills):
        raise Conflict("Use the existing skills_dir; roll back before moving an installation.")
    return home, skills, previous


def guidance_bytes(target, source):
    original = target.read_bytes() if target.exists() else b""
    try:
        original.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise Conflict(f"Convert AGENTS.md to UTF-8 before integration: {target}") from error
    newline = b"\r\n" if b"\r\n" in original else b"\n"
    body = (source / "guidance" / "reader-first.md").read_text(encoding="utf-8").strip()
    block = START + newline + body.replace("\n", newline.decode()).encode("utf-8")
    block += newline + END + newline
    if START in original or END in original:
        if original.count(START) != 1 or original.count(END) != 1:
            raise Conflict(f"Duplicate or incomplete managed markers: {target}")
        begin = original.index(START)
        finish = original.index(END) + len(END)
        if begin > finish or (begin and original[begin - 1:begin] != b"\n"):
            raise Conflict(f"Malformed managed block: {target}")
        if original[finish:finish + 2] == b"\r\n":
            finish += 2
        elif original[finish:finish + 1] == b"\n":
            finish += 1
        elif finish != len(original):
            raise Conflict(f"Managed end marker must occupy a line: {target}")
        return original[:begin] + block + original[finish:]
    separator = b"" if not original or original.endswith(newline * 2) else newline
    if original and not original.endswith(b"\n"):
        separator += newline
    return original + separator + block


def file_digest(content):
    return "file:" + hashlib.sha256(content).hexdigest()


def make_plan(source=ROOT, codex_home=None, skills_dir=None, components="all", replace=()):
    source = absolute(source)
    home, skills, previous = profile(codex_home, skills_dir)
    metadata = home / "readability-plugin"
    for name in SKILLS:
        target = skills / name
        if target == source or target in source.parents or source in target.parents:
            raise Conflict("The source checkout and installed Skills must have separate paths.")
        if metadata == target or metadata in target.parents or target in metadata.parents:
            raise Conflict("The Skill location overlaps installer state.")
    if set(replace) - set(SKILLS):
        raise Conflict("Unknown --replace-skill name.")
    manifest = load_json(source / "plugin.json")
    owned = (previous or {}).get("owned", {})
    operations = []
    sources = {"plugin.json": fingerprint(source / "plugin.json")}
    if components in ("all", "guidance"):
        path = home / "AGENTS.md"
        before = fingerprint(path)
        if before and not before.startswith("file:"):
            raise Conflict(f"AGENTS.md must be a file: {path}")
        if "guidance" in owned and before != owned["guidance"]:
            raise Conflict(f"AGENTS.md changed since installation; merge it before updating: {path}")
        if "guidance" not in owned and path.exists() and START in path.read_bytes():
            raise Conflict(f"Managed block has no installation receipt: {path}")
        sources["guidance/reader-first.md"] = fingerprint(source / "guidance" / "reader-first.md")
        after = file_digest(guidance_bytes(path, source))
        operations.append(dict(key="guidance", before=before, after=after,
                               action="keep" if before == after else "write"))
    if components in ("all", "skills"):
        for name in SKILLS:
            # Codex installations may still use the older user Skill location.
            for alternate in {home / "skills", absolute("~/.codex/skills"), absolute("~/.agents/skills")}:
                if alternate != skills and os.path.lexists(alternate / name):
                    raise Conflict(f"Same-name Skill at {alternate / name}; choose or reconcile that location.")
            before = fingerprint(skills / name)
            after = fingerprint(source / "skills" / name)
            if not after or not after.startswith("tree:"):
                raise Conflict(f"Missing packaged Skill: {name}")
            sources["skills/" + name] = after
            key = "skill:" + name
            if key in owned and before != owned[key] and name not in replace:
                raise Conflict(f"Installed Skill edited: {name}; merge or review --replace-skill {name}.")
            if before and before != after and key not in owned and name not in replace:
                raise Conflict(f"Same-name Skill differs: {name}; review it before --replace-skill {name}.")
            if before and not before.startswith("tree:"):
                raise Conflict(f"Skill target must be a directory: {skills / name}")
            operations.append(dict(key=key, before=before, after=after,
                                   action="keep" if before == after else "write"))
    return dict(format=FORMAT, package="codex-readability", version=manifest["version"],
                source=str(source), codex_home=str(home), skills_dir=str(skills),
                components=components, replace=sorted(set(replace)),
                state_before=fingerprint(state_path(home)), sources=sources, operations=operations)


def target_for(key, home, skills):
    if key == "guidance":
        return home / "AGENTS.md"
    if key.startswith("skill:") and key[6:] in SKILLS:
        return skills / key[6:]
    raise Conflict(f"Unrecognized installation target: {key}")


def remove_target(path):
    # Every caller obtains exact targets through target_for or a private snapshot path.
    check_path(path)
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def copy_snapshot(source, destination):
    check_path(source)
    check_path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, destination)
    else:
        shutil.copy2(source, destination)


def restore_target(target, backup, before):
    if before and before.startswith("file:") and target.is_file():
        # Preserve the target's ACL on existing Windows files.
        target.write_bytes(backup.read_bytes())
        shutil.copystat(backup, target)
    else:
        remove_target(target)
        if before:
            copy_snapshot(backup, target)


@contextmanager
def install_lock(home):
    directory = home / "readability-plugin"
    check_path(directory)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock = directory / "install.lock"
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise Conflict(f"Installer lock exists: {lock}. Check for an active or interrupted installation.") from error
    try:
        os.write(descriptor, str(os.getpid()).encode())
        os.close(descriptor)
        yield directory
    finally:
        lock.unlink(missing_ok=True)


def install_operation(operation, source, home, skills):
    target = target_for(operation["key"], home, skills)
    check_path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if operation["key"] == "guidance":
        target.write_bytes(guidance_bytes(target, source))
    else:
        remove_target(target)
        shutil.copytree(source / "skills" / operation["key"][6:], target)


def apply_plan(plan):
    home = absolute(plan["codex_home"])
    skills = absolute(plan["skills_dir"])
    with install_lock(home) as directory:
        fresh = make_plan(plan["source"], home, skills, plan["components"], plan["replace"])
        if fresh != plan:
            raise Conflict("Plan is stale: source, targets, or receipt changed. Generate a new plan.")
        changes = [operation for operation in plan["operations"] if operation["action"] == "write"]
        if not changes:
            return {"result": "already-current", "changed": []}
        previous = read_state(home)
        transaction = uuid.uuid4().hex
        folder = directory / "backups" / transaction
        folder.mkdir(parents=True, mode=0o700)
        journal = dict(format=FORMAT, codex_home=str(home), skills_dir=str(skills),
                       source=plan["source"], version=plan["version"],
                       previous=previous, changes=changes, status="prepared")
        for index, operation in enumerate(changes):
            if operation["before"]:
                copy_snapshot(target_for(operation["key"], home, skills), folder / str(index))
        write_json(folder / "transaction.json", journal)
        attempted = []
        try:
            owned = dict((previous or {}).get("owned", {}))
            for index, operation in enumerate(changes):
                attempted.append((index, operation))
                install_operation(operation, Path(plan["source"]), home, skills)
                if fingerprint(target_for(operation["key"], home, skills)) != operation["after"]:
                    raise Conflict(f"Installed content failed verification: {operation['key']}")
                copy_snapshot(target_for(operation["key"], home, skills), folder / "installed" / str(index))
                owned[operation["key"]] = operation["after"]
            state = dict(format=FORMAT, package="codex-readability", version=plan["version"],
                         source=plan["source"], skills_dir=str(skills), owned=owned, latest=transaction)
            write_json(state_path(home), state)
            journal["status"] = "completed"
            write_json(folder / "transaction.json", journal)
        except Exception:
            try:
                for index, operation in reversed(attempted):
                    restore_target(target_for(operation["key"], home, skills), folder / str(index),
                                   operation["before"])
                if previous:
                    write_json(state_path(home), previous)
                else:
                    state_path(home).unlink(missing_ok=True)
                journal["status"] = "recovered-after-error"
                write_json(folder / "transaction.json", journal)
            except Exception as recovery_error:
                raise Conflict(f"Automatic recovery needs manual completion; snapshots: {folder}") from recovery_error
            raise
        return {"result": "installed", "changed": [item["key"] for item in changes],
                "receipt": str(state_path(home)), "backup": str(folder)}


def rollback(codex_home=None):
    home, skills, state = profile(codex_home)
    if not state:
        raise Conflict("No installation receipt found for this Codex home.")
    with install_lock(home) as directory:
        if state != read_state(home):
            raise Conflict("Installation state changed; retry rollback.")
        transaction = state["latest"]
        if len(transaction) != 32 or any(char not in "0123456789abcdef" for char in transaction):
            raise Conflict("Invalid transaction identifier in receipt.")
        folder = directory / "backups" / transaction
        check_path(folder / "transaction.json")
        journal = load_json(folder / "transaction.json")
        if journal["codex_home"] != str(home) or journal["skills_dir"] != str(skills):
            raise Conflict("Backup belongs to another profile.")
        for index, operation in enumerate(journal["changes"]):
            target = target_for(operation["key"], home, skills)
            if fingerprint(target) != operation["after"]:
                raise Conflict(f"Edited after installation; merge before rollback: {target}. Backup: {folder}")
            if fingerprint(folder / str(index)) != operation["before"]:
                raise Conflict(f"Backup content changed: {folder / str(index)}")
        # Retain current content too, so an I/O failure during rollback is recoverable.
        recovery = folder / ("rollback-" + uuid.uuid4().hex)
        recovery.mkdir(mode=0o700)
        for index, operation in enumerate(journal["changes"]):
            copy_snapshot(target_for(operation["key"], home, skills), recovery / str(index))
        attempted = []
        try:
            for index, operation in enumerate(journal["changes"]):
                attempted.append((index, operation))
                restore_target(target_for(operation["key"], home, skills), folder / str(index),
                               operation["before"])
            if journal["previous"]:
                write_json(state_path(home), journal["previous"])
            else:
                state_path(home).unlink()
        except Exception:
            try:
                for index, operation in reversed(attempted):
                    restore_target(target_for(operation["key"], home, skills), recovery / str(index),
                                   operation["after"])
                write_json(state_path(home), state)
            except Exception as recovery_error:
                raise Conflict(f"Rollback recovery needs manual completion; snapshots: {recovery}") from recovery_error
            raise
        return {"result": "rolled-back", "backup": str(folder)}


def status(codex_home=None):
    home, skills, state = profile(codex_home)
    targets = []
    for key, installed in (state or {}).get("owned", {}).items():
        path = target_for(key, home, skills)
        current = fingerprint(path)
        targets.append(dict(path=str(path), state="current" if current == installed else "edited-or-missing"))
    return dict(codex_home=str(home), skills_dir=str(skills), receipt=state, targets=targets)


def check_plan_output(path, plan):
    check_path(path)
    home, skills = Path(plan["codex_home"]), Path(plan["skills_dir"])
    protected = [home / "AGENTS.md", home / "readability-plugin"]
    protected.extend(skills / name for name in SKILLS)
    source = Path(plan["source"])
    protected.extend(source / part for part in ("skills", "guidance", "plugin.json", "scripts"))
    if any(path == item or item in path.parents or path in item.parents for item in protected):
        raise Conflict("Choose a plan file outside configuration targets and package payloads.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan_parser = commands.add_parser("plan", help="Inspect targets and write a reviewable JSON plan")
    plan_parser.add_argument("--codex-home")
    plan_parser.add_argument("--skills-dir")
    plan_parser.add_argument("--components", choices=("all", "skills", "guidance"), default="all")
    plan_parser.add_argument("--replace-skill", action="append", default=[], choices=SKILLS)
    plan_parser.add_argument("--output", required=True)
    apply_parser = commands.add_parser("apply", help="Apply an unchanged reviewed plan")
    apply_parser.add_argument("--plan", required=True)
    for command in ("status", "rollback"):
        commands.add_parser(command).add_argument("--codex-home")
    args = parser.parse_args()
    try:
        if args.command == "plan":
            value = make_plan(codex_home=args.codex_home, skills_dir=args.skills_dir,
                              components=args.components, replace=args.replace_skill)
            output = absolute(args.output)
            check_plan_output(output, value)
            write_json(output, value)
        elif args.command == "apply":
            value = apply_plan(load_json(absolute(args.plan)))
        elif args.command == "rollback":
            value = rollback(args.codex_home)
        else:
            value = status(args.codex_home)
        print(json.dumps(value, ensure_ascii=False, indent=2))
        return 0
    except (Conflict, OSError, ValueError, KeyError) as error:
        print(f"Installation stopped: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
