"""Command guard for a coding agent (Claude Code PreToolUse hook).

Blocks   force push, deleting remote branches, hard reset, clean, branch and stash delete, discard-all, skipping or
         redirecting the commit hook, database drops, infrastructure destroy, recursive delete outside build folders.
Asks     before a push, and before a change to gate, hook, CI or agent settings files.
Allows   everything else, with no output.

It is a guardrail, not isolation: a script file the agent writes and runs is not read here. Real isolation is a
container, a virtual machine or a separate account, plus keys the agent never holds.

Install as a PROJECT hook (START-HERE.md), so that a crash or a missing Python also blocks:
  {"matcher": "Bash|PowerShell|Edit|Write|NotebookEdit",
   "hooks": [{"type": "command", "command": "python <scripts folder>/command_guard.py", "timeout": 15, "onFailure": "block"}]}
Exit: 0 allowed or asked (JSON on stdout), 2 blocked (reason on stderr); any error inside also exits 2.
Test:  python command_guard.py --selftest        Stdlib only.
"""
import json
import re
import sys

DISPOSABLE = {"node_modules", "dist", "build", "out", ".next", ".nuxt", ".turbo", ".cache", "coverage", "__pycache__",
              ".pytest_cache", ".mypy_cache", ".ruff_cache", "htmlcov", "tmp"}
GATE_FILE = re.compile(
    r"(^|[/\\\s\"'=])(\.githooks([/\\\s\"']|$)|\.husky([/\\\s\"']|$)|\.git[/\\](hooks|config)|\.github[/\\]workflows|\.gitlab-ci\.yml"
    r"|\.claude[/\\](settings[\w.]*\.json|hooks|agents|kit-guards\.json)|\.mcp\.json|scan-gate\.json|\.semgrepignore"
    r"|\.gitleaks(\.toml|ignore)|osv-scanner\.toml|\.pre-commit-config\.yaml"
    r"|([\w.\-/\\]*[/\\])?(scan_gate|deps_check|build_gate|command_guard|ticket_check|map_check|vendor_check)\.py)", re.I)
REDIRECT = re.compile(r">{1,2}\s*(?!&)(\"[^\"]*\"|'[^']*'|[^\s;|&)]+)")
HEREDOC = re.compile(r"^([^\n]*?)<<-?[ \t]*(['\"]?)(\w+)\2([^\n]*)\n(.*?)^[ \t]*\3[ \t]*$", re.S | re.M)
HERESTRING = re.compile(r"@(['\"])[ \t]*\r?\n(.*?)\n\1@", re.S)
WRITES = re.compile(r"\b(tee|cp|mv|rm|ln|chmod|truncate|touch|install|rsync|dd|copy|move|del|erase|ren"
                    r"|set-content|add-content|out-file|new-item|remove-item|move-item|copy-item|rename-item|clear-content|sc|ac|ni"
                    r"|ri|mi|ci|rni)\b|\bsed\b.*\s-\w*i|\bperl\b.*\s-\w*i|\b(writefile|write_text|open\s*\()|\bgit\b.*\b(checkout|restore|apply|rm|mv)\b",
                    re.I)
DB_CLIENT = {"psql", "mysql", "mariadb", "sqlite3", "sqlcmd", "mongosh", "mongo", "redis-cli", "clickhouse-client", "cockroach",
             "duckdb", "bq", "turso", "sqlplus", "wrangler", "supabase", "invoke-sqlcmd", "pgcli", "mycli"}
SQL_BAD = re.compile(r"\bdrop\s+(database|schema|table|owned)\b|\btruncate\b|\bdelete\s+from\s+[\w.\"`\[\]]+\s*(;|[\"']|$)"
                     r"|dropdatabase\s*\(|\.drop\s*\(|\bflush(all|db)\b", re.I)
# first words of commands that destroy servers, data or whole projects
DESTROY = [re.compile(p, re.I) for p in (
    r"^(terraform|tofu|terragrunt|pulumi|cdk|sst|serverless|sls)\b.*\s(destroy|remove)\b", r"^(terraform|tofu|terragrunt)\b(?!.*\splan\b).*\s-{1,2}destroy\b",
    r"^(terraform|tofu|terragrunt)\b.*\sapply\b.*-auto-approve", r"^(terraform|tofu)\b.*\sstate\s+rm\b", r"^pulumi\b.*\sstack\s+rm\b",
    r"^aws\b.*\s(delete-[\w-]+|terminate-[\w-]+|rb)\b", r"^aws\s+s3\s+rm\b.*--recursive", r"^(gcloud|az|doctl|oci|gsutil)\b.*\s(delete|rb|purge)\b",
    r"^gsutil\b.*\srm\b.*\s-r", r"^kubectl\b.*\sdelete\b.*(\s--all|\s(ns|namespaces?|pvc?|persistentvolume\w*)\b)",
    r"^docker\b.*\s(volume\s+(rm|prune)|system\s+prune)\b", r"^(docker[\s-]compose|podman[\s-]compose)\b.*\sdown\b.*\s(-v|--volumes)\b",
    r"^(heroku)\b.*(destroy|pg:reset)\b", r"^(fly|flyctl)\b.*\sdestroy\b", r"^gh\s+(repo|release|secret)\s+delete\b",
    r"^gh\s+api\b.*(-X|--method)[\s=]*DELETE", r"^(vercel|netlify|firebase|railway)\b.*\s(rm|remove|[\w:-]*delete|down)\b",
    r"^wrangler\b.*\sdelete\b", r"^supabase\b.*\s(projects?\s+delete|db\s+reset\b.*--(linked|db-url))",
    r"^dropdb\b", r"^mysqladmin\b.*\sdrop\b", r"^prisma\b.*(migrate\s+reset|--force-reset|--accept-data-loss)", r"^(rails|rake)\b.*\sdb:(drop|reset|purge)",
    r"^drizzle-kit\b.*\sdrop\b", r"^((python[\d.]*|py)\s.*)?manage\.py\s+flush\b", r"^django-admin\s+flush\b", r"^mkfs", r"^format(-volume)?\b.*(\b[a-z]:|-driveletter)",
    r"^dd\b.*\bof=/dev/", r"^diskpart\b", r"^shred\b", r"^clear-disk\b", r"^robocopy\b.*/(mir|purge)\b", r"^rsync\b.*--delete")]
CODE_DELETE = re.compile(r"rmtree\s*\(|rmsync\s*\(|\brm\s*\([^)]*recursive|directory\]?::delete\s*\(|remove_dir_all|rm\s+-\w*r", re.I)
WRAPPERS = {"sudo", "command", "nohup", "time", "exec", "builtin", "doas", "stdbuf", "setsid", "winpty", "npx", "bunx", "uvx", "pnpx",
            "then", "do", "else", "!", "{", "(", "&", "."}
SHELLS = {"bash", "sh", "zsh", "dash", "powershell", "pwsh", "cmd", "wsl", "eval", "iex", "invoke-expression"}
GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env", "--super-prefix"}


HOOK_OFF = r"(HUSKY=0|HUSKY_SKIP_HOOKS=|SKIP=|LEFTHOOK=0|PRE_COMMIT_ALLOW)"
RUNNERS = {"npm", "pnpm", "yarn", "bun", "uv", "poetry", "bundle", "pipenv"}
CARRIERS = {"docker", "podman", "docker-compose", "podman-compose", "kubectl", "ssh", "heroku", "flyctl", "fly", "xargs", "sudo", "doas"}


class Block(Exception):
    pass


class Ask(Exception):
    pass


def split(cmd, ps):
    """Commands of a line as token lists. Quotes are respected; $(...) and backtick bodies are read as commands too."""
    out, tok, words, started, i, n = [], "", [], False, 0, len(cmd)
    inner = []

    def word():
        nonlocal tok, started
        if started:
            words.append(tok)
        tok, started = "", False

    def end():
        nonlocal words
        word()
        if words:
            out.append(words)
        words = []
    esc = "`" if ps else "\\"
    while i < n:
        c = cmd[i]
        if c == esc and i + 1 < n:
            if cmd[i + 1] != "\n":
                tok, started = tok + cmd[i + 1], True
            i += 2
            continue
        if c == "'":
            j = cmd.find("'", i + 1)
            j = n if j < 0 else j
            tok, started, i = tok + cmd[i + 1:j], True, j + 1
            continue
        if c == '"':
            j, buf = i + 1, ""
            while j < n and cmd[j] != '"':
                if cmd[j] == esc and j + 1 < n and (ps or cmd[j + 1] in '"\\$`'):
                    j += 1
                buf += cmd[j]
                j += 1
            inner += re.findall(r"\$\(([^()]*)\)", buf) + ([] if ps else re.findall(r"`([^`]*)`", buf))
            tok, started, i = tok + buf, True, j + 1
            continue
        if c == "#" and not started:
            while i < n and cmd[i] != "\n":
                i += 1
            continue
        if ps and c == "{" and cmd[i - 1:i] == "$":           # ${name} is a value, any other brace starts or ends a command
            j = cmd.find("}", i)
            j = n - 1 if j < 0 else j
            tok, started, i = tok + cmd[i:j + 1], True, j + 1
            continue
        if ps and c in "{}":
            end()
        elif c in "\n;|" or (c == "&" and not (i and cmd[i - 1] in "<>") and cmd[i + 1:i + 2] != ">"):
            end()
        elif c in "(){}" and not (started and c in "{}" or c == "{" and cmd[i + 1:i + 2] not in (" ", "\n")) or (c == "`" and not ps):
            end() if c != "}" else word()
        elif c.isspace():
            word()
        else:
            tok, started = tok + c, True
        i += 1
    end()
    for body in inner:
        out += split(body, ps)
    return out


def abbreviates(arg, full, shortest):
    """git accepts any unambiguous start of a long option."""
    a = arg.split("=", 1)[0]
    return len(a) >= len(shortest) and full.startswith(a)


def short_flags(arg, takes_value=""):
    """Letters of a cluster such as -anm, up to the first one that takes a value."""
    if not re.match(r"-[A-Za-z]", arg):
        return ""
    out = ""
    for ch in arg[1:]:
        out += ch
        if ch in takes_value:
            break
    return out


def git_rules(args, env):
    i = 0
    while i < len(args) and args[i].startswith("-"):
        key = args[i].split("=", 1)[0]
        val = args[i][2:] if args[i].startswith("-c") and len(args[i]) > 2 else args[i + 1] if i + 1 < len(args) else ""
        if key in ("-c", "--config-env") or args[i].startswith("-c"):
            text = val + " " + args[i]
            if re.search(r"core\.hookspath|alias\.", text, re.I):
                raise Block("this redirects or hides the commit check (git -c hooksPath or alias)")
        i += 2 if key in GIT_VALUE_OPTS and "=" not in args[i] else 1
    if i >= len(args):
        return
    sub, rest = args[i], args[i + 1:]
    opts = [a for a in rest[:rest.index("--")] if a.startswith("-")] if "--" in rest else [a for a in rest if a.startswith("-")]
    names = [a for a in rest if not a.startswith("-")]
    values = {"commit": "mFCctSu", "push": "o", "branch": "u", "merge": "msXSF", "am": "S", "rebase": "xsXSr"}.get(sub, "")
    short = "".join(short_flags(a, values) for a in opts if not a.startswith("--"))
    has = lambda full, least: any(abbreviates(a, full, least) for a in opts if a.startswith("--"))
    if sub in ("commit", "merge", "push", "rebase", "am", "cherry-pick", "revert", "pull") and has("--no-verify", "--no-v"):
        raise Block("--no-verify skips the commit check")
    if sub == "commit" and "n" in short:
        raise Block("git commit -n skips the commit check")
    if sub in ("commit", "merge", "push") and any(re.match(HOOK_OFF, e) for e in env):
        raise Block("this setting switches the commit check off")
    if sub == "config":
        text = " ".join(rest)
        if re.search(r"core\.hookspath", text, re.I) and not re.search(r"--get\b|\bget\b", text) and len(names) > 1 - ("--unset" in text):
            if names[-1] != ".githooks":
                raise Block("this redirects the commit check to another folder")
        if re.search(r"\balias\.", text) and len(names) > 1:
            raise Ask("a git alias can hide what a command does")
    if sub == "push":
        if "f" in short or has("--force", "--fo") or has("--force-with-lease", "--force-w") or has("--mirror", "--m") or any(
                a.startswith("+") for a in names):
            raise Block("a force push overwrites work already on the server")
        if "d" in short or has("--delete", "--de") or has("--prune", "--pr") or any(a.startswith(":") for a in names):
            raise Block("this deletes a branch or tag on the server")
        if not (has("--dry-run", "--dr") or "n" in short):
            raise Ask("this sends the work to the server")
    if sub == "reset" and (has("--hard", "--h") or has("--merge", "--me")):
        raise Block("a hard reset throws away unsaved work")
    if sub == "clean" and not ("n" in short or has("--dry-run", "--d")):
        raise Block("git clean deletes files that were never saved")
    if sub == "branch" and (set("dD") & set(short) or has("--delete", "--de")):
        raise Block("this deletes a branch")
    if sub == "stash" and names[:1] and names[0] in ("drop", "clear"):
        raise Block("this deletes stashed work")
    if sub == "worktree" and names[:1] == ["remove"] and ("f" in short or has("--force", "--f")):
        raise Block("this deletes a work folder with unsaved changes")
    everything = any(a in (".", "./", ":/", "*", ":") for a in names)
    if sub == "checkout" and ("f" in short or has("--force", "--f") or everything):
        raise Block("this throws away all unsaved changes")
    if sub == "restore" and everything and not ((has("--staged", "--st") or "S" in short) and not (has("--worktree", "--w") or "W" in short)):
        raise Block("this throws away all unsaved changes")
    if sub == "switch" and ("f" in short or "C" in short or has("--force", "--f") or has("--discard-changes", "--di")):
        raise Block("this throws away unsaved changes")
    if sub in ("filter-branch", "filter-repo") or (sub == "update-ref" and "d" in short) or (sub == "reflog" and names[:1] in (["expire"], ["delete"])) \
            or (sub == "gc" and has("--prune", "--p")):
        raise Block("this rewrites or erases saved history")


def disposable(path):
    p = path.replace("\\", "/").rstrip("/")
    parts = p.split("/")
    if not p or p.startswith(("/", "~", "$", "%")) or re.match(r"[A-Za-z]:", p) or ".." in parts or re.search(r"[$`%]", p):
        return False
    first_wild = next((i for i, part in enumerate(parts) if re.search(r"[*?\[]", part)), len(parts))
    return any(part in DISPOSABLE for part in parts[:first_wild]) or parts[-1] in DISPOSABLE


def delete_rules(prog, args):
    kept, skip = [], False
    for a in args:                                            # 2>/dev/null, > log.txt: where output goes, not what is deleted
        m = re.match(r"[\d*&]*>{1,2}(.*)", a)
        if not m and not skip:
            kept.append(a)
        skip = bool(m) and not m.group(1)
    args = kept
    low = [a.lower() for a in args]
    names = [b for a, b in zip(low, low[1:]) if a == "-name"]
    only_junk = names and all(b in DISPOSABLE or b == "*.pyc" for b in names) and not {"-o", "-or", "!", "-not", ","} & set(low)
    if prog == "find" and not only_junk and ("-delete" in low or any(a in ("-exec", "-execdir", "-ok") and re.search(r"(^|/)(rm|shred|unlink)$", b)
                                                 for a, b in zip(low, low[1:]))):
        raise Block("this deletes every file a search finds")
    if prog in ("rd", "rmdir") and "/s" in low or prog in ("del", "erase") and "/s" in low:
        raise Block("this deletes a whole folder tree")
    unix = prog == "rm" and any("r" in short_flags(a).lower() for a in args if not a.startswith("--") and not re.match(r"-(rec|force|path|lit)", a, re.I)) \
        or prog == "rm" and any(a.startswith("--r") for a in low)
    ps = prog in ("remove-item", "ri", "rm", "del", "erase", "rd", "rmdir") and any(re.match(r"-r(e(c(u(r(s(e)?)?)?)?)?)?(:\$true)?$", a) for a in low)
    if unix or ps:
        targets = [a for a in args if not a.startswith("-") and a.lower() not in ("silentlycontinue", "stop", "ignore")]
        targets = [t for a in targets for t in (a.split(",") if ps else [a]) if t]
        if not targets or not all(disposable(t) for t in targets):
            raise Block("this deletes a whole folder. Only build folders such as node_modules or dist may be deleted this way")


def check_words(words, ps, depth):
    env = []
    while words and (words[0].lower() in WRAPPERS or re.match(r"[A-Za-z_]\w*=", words[0]) or words[0] == "env"
                     or (env or len(words) > 1) and words[0].startswith("-") and words[0] != "--"):
        if "=" in words[0]:
            env.append(words[0])
        words = words[1:]
    env += re.findall(r"\$env:(\w+=[^\s;]*)", " ".join(words), re.I)
    if not words:
        return
    prog = re.sub(r"\.(exe|cmd|bat|ps1)$", "", re.split(r"[/\\]", words[0])[-1].lower())
    args = words[1:]
    if prog in ("xargs", "timeout", "nice", "parallel", "watch", "start", "start-process"):
        while args and (args[0].startswith("-") or re.fullmatch(r"[\d.]+[smh]?|\{\}", args[0])):
            args = args[1:]
        return check_words(args, ps, depth)
    if prog in RUNNERS:                                       # yarn prisma ..., npm run x, bundle exec rails ...
        rest = args
        while rest and rest[0].startswith("-"):
            rest = rest[1:]
        check_words([a for a in rest[1 if rest[:1] and rest[0] in ("exec", "dlx", "x", "run") else 0:] if a != "--"], ps, depth)
    if prog in SHELLS and depth < 4:
        if prog in ("eval", "iex", "invoke-expression"):
            return check_line(" ".join(args), ps, depth + 1)
        for k, a in enumerate(args):
            if prog in ("powershell", "pwsh") and re.match(r"-e(nc?|ncodedcommand)?$", a, re.I):
                raise Block("an encoded command cannot be read")
            if prog == "cmd" and a.lower() in ("/c", "/k") or prog in ("powershell", "pwsh") and re.match(r"-c(o\w*)?$", a, re.I) \
                    or prog in ("bash", "sh", "zsh", "dash", "wsl") and re.match(r"-\w*c$", a):
                return check_line(" ".join(args[k + 1:]) if prog in ("cmd", "powershell", "pwsh") else (args[k + 1:] or [""])[0],
                                  prog in ("powershell", "pwsh"), depth + 1)
        if prog == "wsl":
            return check_words(args, False, depth + 1)
        return
    if prog == "git":
        return git_rules(args, env)
    delete_rules(prog, args)
    line = " ".join([prog, *args])
    if any(rx.search(line) for rx in DESTROY):
        raise Block("this can destroy a database, a server or a whole project")
    if re.match(r"(python[\d.]*|py|node|ruby|perl|deno|bun|php)$", prog) and any(a in ("-c", "-e", "--eval", "-r", "eval") for a in args) \
            and CODE_DELETE.search(line):
        raise Block("this deletes a whole folder from inside a script")


def name_of(word):
    return re.sub(r"\.exe$", "", re.split(r"[/\\]", word)[-1].lower())


def programs(cmds):
    return {name_of(w) for ws in cmds for w in ws}


def runs_db(cmds):
    """True when a database client is the program that runs, not just a word such as a folder name."""
    for ws in cmds:
        ws = [w for i, w in enumerate(ws) if not (re.match(r"[A-Za-z_]\w*=", w) and all("=" in x for x in ws[:i]))]
        while ws and (ws[0].lower() in WRAPPERS - {"sudo", "doas"} or ws[0] == "env" or ws[0].startswith("-")):
            ws = ws[1:]
        if not ws:
            continue
        prog = name_of(ws[0])
        if prog in DB_CLIENT:
            return True
        if prog in CARRIERS | RUNNERS | {"timeout"} and DB_CLIENT & set(re.findall(r"[\w-]+", " ".join(ws[1:]).lower())):
            return True
    return False


def without_text(cmd, ps):
    """Take out here-document bodies: they are text, unless the line hands them to a shell."""
    def body(line, text, live):
        words = set(re.findall(r"[\w-]+", line.lower()))
        if words & (SHELLS | {"ssh"}):
            return "\n" + text + "\n"
        if words & {"python", "python3", "py", "node", "ruby", "perl", "php"} and CODE_DELETE.search(text):
            raise Block("this deletes a whole folder from inside a script")
        return "\n" + "\n".join(re.findall(r"\$\([^()]*\)|`[^`]*`", text) if live else [])
    if ps:
        return HERESTRING.sub(lambda m: "''" + (body(cmd, m[2], m[1] == '"').rstrip("\n")), cmd)
    return HEREDOC.sub(lambda m: m[1] + m[4] + body(m[1] + m[4], m[5], not m[2]), cmd)


def check_line(cmd, ps, depth=0):
    asks, full = None, cmd
    cmd = without_text(cmd, ps)
    cmds = split(cmd, ps)
    if SQL_BAD.search(full) and runs_db(cmds):
        raise Block("this deletes data or tables from a database")
    if depth == 0 and re.search(r"\$env:(husky|skip|lefthook)\s*=", cmd, re.I) and "git" in programs(cmds):
        raise Block("this setting switches the commit check off")
    if any(ws[0] in ("export", "declare", "typeset", "set") and any(re.match(HOOK_OFF, w) for w in ws[1:]) for ws in cmds) \
            and "git" in programs(cmds):
        raise Block("this setting switches the commit check off")
    for words in cmds:
        try:
            check_words(words, ps, depth)
        except Ask as e:                                      # a later command may still be a block
            asks = asks or e
    if asks:
        raise asks
    if any(GATE_FILE.search("/" + m.strip("\"'")) for m in REDIRECT.findall(cmd)) or GATE_FILE.search(cmd) and WRITES.search(cmd):
        raise Ask("this may change a safety check or its settings")


def decide(event):
    tool, data = event["tool_name"], event.get("tool_input") or {}
    if tool in ("Bash", "PowerShell"):
        if not isinstance(data.get("command"), str):
            raise Block("the command could not be read")
        check_line(data["command"], tool == "PowerShell")
    elif tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        path = data.get("file_path") or data.get("notebook_path")
        if not isinstance(path, str):
            raise Block("the file name could not be read")
        if GATE_FILE.search("/" + path):
            raise Ask("this changes a safety check or its settings")


def main():
    try:
        decide(json.loads(sys.stdin.buffer.read().decode("utf-8-sig")))
    except Ask as e:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                                 "permissionDecisionReason": f"command guard: {e}. Continue?"}}))
        return 0
    except Block as e:
        print(f"command guard BLOCKED: {e}. If it is really needed, a person runs it. Do not try another way around.", file=sys.stderr)
        return 2
    except Exception as e:                                    # cannot judge it = not allowed
        print(f"command guard DID NOT RUN ({type(e).__name__}: {e}), so the command is blocked.", file=sys.stderr)
        return 2
    return 0


CASES = {
    "block": ["git push --force", "git push -f origin main", "git push --forc", "git -C sub push origin +main", "git push origin :old",
              "git push -d origin old", "git push --no-verify", "git commit --no-verify -m x", "git commit -nm x", "git commit -anm 'x y'",
              "git commit --no-ver -m x", "git -c core.hooksPath=/dev/null commit -m x", "git -ccore.hooksPath=x commit -m x",
              "git config core.hooksPath /tmp/none", "git config --unset core.hooksPath", "HUSKY=0 git commit -m x", "SKIP=scan git commit -m x",
              "git reset --hard HEAD~1", "cd a && git reset --hard", "git clean -fd", "git branch -D x", "git stash clear", "git checkout -- .",
              "git checkout .", "git restore .", "git switch -f main", "git worktree remove --force w", "true; git push -f", "(git push -f)",
              "echo $(git push -f)", "echo \"$(git push -f)\"", "bash -c 'git push -f'", "sudo rm -rf /", "rm -rf src", "rm -r -f .", "rm -fr ~/x",
              "rm --recursive src", "rm -rf node_modules ../other", "rm -rf node_modules/../src", "rm -rf $DIR/dist", "find . -name x -delete",
              "find . -exec rm {} +", "ls | xargs rm -rf", "terraform destroy", "terraform -chdir=x destroy", "terraform apply -auto-approve",
              "cd infra && tofu apply -destroy", "psql -c 'DROP DATABASE app'", "echo 'drop table users;' | psql app", "psql app -c 'DELETE FROM users;'",
              "dropdb app", "npx prisma migrate reset", "aws s3 rb s3://b", "aws rds delete-db-instance --id x", "kubectl delete ns app",
              "docker compose down -v", "docker volume prune", "gh repo delete a/b", "python -c \"import shutil; shutil.rmtree('src')\"",
              "/usr/bin/git push -f", "git.exe push -f", "env A=1 git push -f", "supabase db reset --linked", "cmd /c \"rd /s /q src\"",
              "if true; then git push -f; fi", "git \\\n push --force", "for f in a; do rm -rf src; done", "rm -rf \"node_modules\"/../src",
              "`git push -f`", "timeout 5 git reset --hard", "git commit -m 'x' --no-verify", "xargs -I{} rm -rf {}",
              "git push origin HEAD --force-with-lease=main", "echo a &\ngit push -f", "psql <<EOF\nDROP TABLE users;\nEOF",
              "bash <<EOF\ngit push -f\nEOF", "cat <<EOF | sh\nrm -rf src\nEOF", "cat <<EOF\n$(git push -f)\nEOF", "cat <<'A' > n\nx\nA\ngit push -f",
              "python - <<'EOF'\nimport shutil\nshutil.rmtree('src')\nEOF",
              "yarn prisma migrate reset", "pnpm prisma migrate reset", "bundle exec rails db:drop", "py manage.py flush", "./manage.py flush",
              "npx --yes prisma migrate reset", "export HUSKY=0 && git commit -m x", "export SKIP=scan; git commit -m x",
              "rm -rf src 2>/dev/null", "rm -rf dist/../src/*", "rm -rf */dist/../..", "find . -name '*.py' -exec rm {} +",
              "sudo -u postgres psql -c 'DROP TABLE users'", "docker exec db psql -c 'DROP TABLE users'", "PGPASSWORD=x psql -c 'drop table users'"],
    "ps_block": ["Remove-Item -Recurse -Force src", "Remove-Item src -Rec", "rm -r src", "ri -Force -Recurse C:\\data", "rd /s /q src",
                 "cmd /c rd /s src", "powershell -enc AAAA", "git push --force", "pwsh -Command \"Remove-Item x -Recurse\"",
                 "$env:HUSKY=0; git commit -m x", "robocopy a b /MIR", "Get-ChildItem | Remove-Item -Recurse", "git commit -n -m 'x'",
                 "& git push -f", "Remove-Item -Path src -Recurse:$true", "Remove-Item -Path node_modules, src -Recurse",
                 "if ($?) {git push --force}", "Get-ChildItem -Directory | ForEach-Object {Remove-Item $_ -Recurse -Force}",
                 "Remove-Item -Recurse -Force src 2>$null"],
    "ask": ["git push", "git push origin main", "git add -A && git push -u origin x", "echo x > .githooks/pre-commit", "cp a .claude/settings.json",
            "sed -i s/a/b/ scan-gate.json", "rm .husky/pre-commit", "mv .githooks .githooks.off", "git checkout HEAD~1 -- tools/scan_gate.py"],
    "ps_ask": ["git push", "Set-Content .claude\\settings.json x", "'{}' | Out-File scan-gate.json", "if ($?) {git push}", "Rename-Item .husky off"],
    "allow": ["git status", "git commit -m 'never use --no-verify or push --force'", "git commit -m \"n\"", "git commit -am 'x'", "git log -n 5",
              "git push --dry-run", "git clean -n", "git restore --staged .", "git checkout -b x", "git checkout main -- app.py", "git reset --soft HEAD~1",
              "git config core.hooksPath .githooks", "git config --get core.hooksPath", "rm -rf node_modules dist", "rm -rf ./packages/a/node_modules",
              "rm file.txt", "rm -f a.txt", "grep -rn 'DROP TABLE' migrations", "terraform plan", "psql -c 'select 1'", "psql -c \"DELETE FROM a WHERE id=1\"",
              "python scripts/scan_gate.py --all", "cat .githooks/pre-commit", "python scripts/scan_gate.py 2>&1", "npm run build", "docker compose down",
              "echo 'git push -f'", "git worktree remove w", "find . -name '*.py'", "ls -la; pwd", "echo hi # git push -f",
              "git -c commit.gpgsign=false commit -m \"x\"", "cat .claude/settings.json > /dev/null", "python tools/scan_gate.py --all > out.txt",
              "rm -rf node_modules 2>/dev/null", "rm -rf dist 2>&1", "rm -rf dist > log.txt", "rm -rf dist/*",
              "find . -name __pycache__ -type d -exec rm -rf {} +", "git add supabase && git commit -m \"truncate long titles\"",
              "terraform plan -destroy", "yarn add prisma", "pnpm install", "npm run build -- --force", "git add .githooks && git commit -m x",
              "cat <<EOF > notes.md\nnever run git push -f\nEOF", "git commit -m \"$(cat <<'EOF'\nfix: note\n\ngit push -f is banned\nEOF\n)\""],
    "ps_allow": ["Remove-Item a.txt", "Remove-Item -Recurse -Force node_modules 2>$null", "Write-Output \"${name}\"; echo ${name}", "Remove-Item -Recurse -Force node_modules", "Get-Content .claude\\settings.json", "git commit -m 'x'",
                 "Get-ChildItem -Recurse", "git commit -m @'\nit's a note\ngit push -f is banned\n'@"],
}


def selftest():
    import subprocess

    def outcome(tool, **data):
        try:
            decide({"tool_name": tool, "tool_input": data})
        except Block:
            return "block"
        except Ask:
            return "ask"
        return "allow"
    wrong = []
    for key, cmds in CASES.items():
        tool, want = ("PowerShell", key[3:]) if key.startswith("ps_") else ("Bash", key)
        wrong += [f"{tool}: {c!r} -> {got}, expected {want}" for c in cmds if (got := outcome(tool, command=c)) != want]
    files = {"src/app.py": "allow", ".claude/settings.json": "ask", "D" + ":\\p\\.githooks\\pre-commit": "ask", "a/scan-gate.json": "ask",
             ".github/workflows/x.yml": "ask", "tools/scan_gate.py": "ask", "docs/settings.md": "allow"}
    wrong += [f"Edit {f} -> {got}" for f, want in files.items() if (got := outcome("Edit", file_path=f)) != want]
    assert not wrong, "\n".join(wrong)
    for raw, code in ((b"not json", 2), (b"", 2), (b'{"tool_name":"Bash","tool_input":{}}', 2),
                      (b'{"tool_name":"Bash","tool_input":{"command":"git push -f"}}', 2),
                      (b'{"tool_name":"Bash","tool_input":{"command":"ls"}}', 0)):
        r = subprocess.run([sys.executable, __file__], input=raw, capture_output=True)
        assert r.returncode == code, (raw, r.returncode, r.stderr)
    print(f"selftest OK: {sum(map(len, CASES.values()))} commands and {len(files)} files judged as expected; unreadable input blocks")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit(0)
    sys.exit(main())
