import json
import os
import shlex
import sys

PROTECTED = ("CONTRACT.md", "contract.lock", "allow")
NAMES = ("CONTRACT.md", "contract.lock", ".goal/allow")
SEPARATORS = {"&&", "||", ";", "|", "|&", "&", "(", ")", "\n"}
WRAPPERS = {"sudo", "env", "command", "builtin", "time", "nice", "nohup", "stdbuf", "timeout", "xargs", "exec", "noglob"}
RUNNERS = {"npx", "bunx", "pnpx"}
DEPLOY = {
    ("vercel",): "vercel",
    ("netlify", "deploy"): "netlify deploy",
    ("fly", "deploy"): "fly deploy",
    ("flyctl", "deploy"): "fly deploy",
    ("firebase", "deploy"): "firebase deploy",
    ("npm", "publish"): "npm publish",
    ("pnpm", "publish"): "pnpm publish",
    ("yarn", "publish"): "yarn publish",
    ("yarn", "npm", "publish"): "yarn npm publish",
    ("bun", "publish"): "bun publish",
    ("cargo", "publish"): "cargo publish",
    ("twine", "upload"): "twine upload",
    ("gh", "pr", "merge"): "gh pr merge",
    ("gh", "release", "create"): "gh release create",
    ("heroku",): "heroku",
    ("railway", "up"): "railway up",
    ("wrangler", "deploy"): "wrangler deploy",
    ("wrangler", "publish"): "wrangler publish",
    ("gcloud", "app", "deploy"): "gcloud app deploy",
    ("serverless", "deploy"): "serverless deploy",
    ("sls", "deploy"): "serverless deploy",
}
GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
READ_ONLY = {"cat", "head", "tail", "less", "more", "sha256sum", "shasum", "tr", "grep", "diff", "wc", "test", "[", "ls", "stat", "file", "jq", "md5sum", "cmp", "get-content", "get-filehash", "get-childitem", "test-path", "select-string"}
GIT_READ = {"show", "diff", "log", "status", "add", "commit", "hash-object", "ls-files", "blame", "cat-file", "grep"}


def find_goal_dir(start):
    d = os.path.abspath(start or ".")
    while True:
        if os.path.isfile(os.path.join(d, ".goal", "contract.lock")):
            return os.path.join(d, ".goal")
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def block(msg):
    sys.stderr.write("goal-to-done guard: " + msg + " Log it under 'Waiting for human' in .goal/progress.md and continue.\n")
    sys.exit(2)


def tokens(cmd):
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        lex.commenters = ""
        return list(lex)
    except ValueError:
        return cmd.replace(";", " ; ").replace("&&", " && ").replace("|", " | ").split()


def segments(cmd):
    seg = []
    for t in tokens(cmd.replace("\n", " ; ")):
        if t in SEPARATORS:
            if seg:
                yield seg
            seg = []
        else:
            seg.append(t)
    if seg:
        yield seg


def strip(seg):
    seg = list(seg)
    while seg:
        head = os.path.basename(seg[0])
        if "=" in seg[0] and not seg[0].startswith("=") and seg[0].split("=")[0].replace("_", "").isalnum():
            seg.pop(0)
        elif head in WRAPPERS or head in RUNNERS:
            seg.pop(0)
            while seg and seg[0].startswith("-"):
                seg.pop(0)
            if head == "timeout" and seg and seg[0][:1].isdigit():
                seg.pop(0)
        elif head in ("pnpm", "bun", "yarn") and len(seg) > 1 and seg[1] in ("dlx", "x", "exec"):
            seg = seg[2:]
        else:
            break
    return seg


def git_sub(args):
    i = 0
    while i < len(args):
        a = args[i]
        if a in GIT_VALUE_OPTS:
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        return a, args[i + 1:]
    return None, []


def is_protected(path, goal_dir):
    if not goal_dir or not path:
        return False
    p = path.strip("'\"")
    norm = os.path.normpath(p)
    base = os.path.basename(norm)
    parent = os.path.basename(os.path.dirname(norm))
    if norm in (".goal",) or norm.endswith(os.sep + ".goal") or os.path.abspath(norm) == goal_dir:
        return True
    return parent == ".goal" and base in PROTECTED


def check_bash(cmd, goal_dir, depth=0):
    for seg in segments(cmd):
        seg = strip(seg)
        if not seg:
            continue
        prog = os.path.basename(seg[0])
        args = seg[1:]
        if prog in ("bash", "sh", "zsh", "dash") and "-c" in args and depth < 3:
            i = args.index("-c")
            if i + 1 < len(args):
                check_bash(args[i + 1], goal_dir, depth + 1)
            continue
        if prog == "eval" and depth < 3:
            check_bash(" ".join(args), goal_dir, depth + 1)
            continue
        if prog == "git":
            sub, rest = git_sub(args)
            if sub == "push":
                block("blocked `git push`. Pushing is a human step.")
        words = [prog] + [a for a in args if not a.startswith("-")]
        for key, name in DEPLOY.items():
            if tuple(words[:len(key)]) == key:
                if key == ("vercel",) and len(words) > 1 and words[1] in ("whoami", "ls", "list", "env", "dev", "help", "inspect", "logs"):
                    continue
                if key == ("heroku",) and not (len(words) > 1 and words[1] in ("deploy", "releases:rollback", "apps:create", "git:remote")):
                    continue
                block("blocked `" + name + "`. Deploying and publishing are human steps.")
        for i, t in enumerate(seg):
            if t in (">", ">>", ">|", "&>", "&>>") and i + 1 < len(seg) and is_protected(seg[i + 1], goal_dir):
                block("blocked a write to the locked contract files in .goal/.")
        touched = [a for a in args if is_protected(a, goal_dir) or any(n in a for n in NAMES)]
        if not touched:
            continue
        if prog.lower() in READ_ONLY:
            continue
        if prog == "git":
            sub, _ = git_sub(args)
            if sub in GIT_READ:
                continue
        block("blocked `" + prog + "` on the locked contract files in .goal/. The contract cannot change after approval.")


def main():
    if os.environ.get("GTD_GUARD", "").lower() == "off":
        return
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    tool = data.get("tool_name", "")
    tin = data.get("tool_input") or {}
    cwd = data.get("cwd") or os.getcwd()
    goal_dir = find_goal_dir(cwd) or find_goal_dir(os.environ.get("CLAUDE_PROJECT_DIR", ""))
    if not goal_dir:
        return
    if tool == "Bash":
        check_bash(tin.get("command", ""), goal_dir)
    elif tool == "PowerShell":
        # PowerShell paths use backslashes, which the POSIX tokenizer would swallow.
        check_bash(tin.get("command", "").replace("\\", "/"), goal_dir)
    elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = tin.get("file_path") or tin.get("notebook_path") or ""
        if path and not os.path.isabs(path):
            path = os.path.join(cwd, path)
        if is_protected(path, goal_dir):
            target = os.path.join(os.path.dirname(os.path.abspath(path)), "contract.lock")
            if os.path.isfile(target):
                block("blocked an edit to " + os.path.basename(path) + ". The contract is locked after approval.")


if __name__ == "__main__":
    main()
