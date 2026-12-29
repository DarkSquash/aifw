"""Read shell command text for the Claude Code hook: words, segments and the action each one takes.

The text is tokenized like a shell would (quotes, separators, redirections) instead of searched
for patterns, so `git -C . push` is a push and `grep "git push" notes.txt` is a read. Code a
command runs indirectly (a script file, a local module, a package.json script) is read
too. Code that the hook cannot read (eval, encoded commands, text piped into a shell, a
binary or a language it does not read) is reported as opaque.
"""

import ast
from pathlib import Path
import re
import shlex
import warnings

from . import indirect
from .common import find_root, gitbash_path

SEPARATORS = {"&&", "||", ";", "|", "&", "|&", ";;"}
HARMLESS_REDIRECT = re.compile(r"\d?>&\d|(&>>?|\d?>>?)\s*(/dev/null|\$null|NUL)\b", re.IGNORECASE)
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
URL = re.compile(r"https?://([^/\s'\"]+)")
# Test runners by program name; the first argument that makes the call a test run, if one is needed.
TEST_RUNNERS = {
    "pytest": None, "npm": "test", "pnpm": "test", "yarn": "test", "flutter": "test", "dart": "test",
    "go": "test", "cargo": "test", "dotnet": "test", "mvn": "test", "gradle": "test", "gradlew": "test",
}  # fmt: skip
KEY_FILES = (  # what the secret-scan gate refuses in a repository
    r"\.env(?!\.(example|sample|template|dist)$)(\.[\w.-]+)?|id_(rsa|dsa|ecdsa|ed25519)"
    r"|[^\\/]+\.(pem|key|p12|pfx|keystore|jks)|(gh|github cli|(?-i:CLI))[\\/]+hosts\.ya?ml"
)
KEY_FILE = re.compile(rf"(^|[\\/:])({KEY_FILES})$", re.I)
# The hook also keeps the agent out of the credentials of other tools.
SECRET_FILE = re.compile(
    rf"(^|[\\/:])({KEY_FILES}"
    r"|[._]netrc|\.pypirc|\.git-credentials|\.aws[\\/]+credentials|\.claude[\\/]+\.credentials\.json"
    r"|\.docker[\\/]+config\.json"
    # a project's .npmrc is usually committed without a secret; the person's own holds the token
    r"|(~|\$\{?HOME\}?|%USERPROFILE%|\$\{?(env:)?USERPROFILE\}?)[\\/]+\.npmrc)$",
    re.I,
)
# Variables that by their name hold a secret; `${X:+...}` and `${#X}` do not show the value.
SECRET_NAME = r"\w*(?:API_KEY|ACCESS_KEY|SECRET_KEY|PRIVATE_KEY|TOKEN|SECRET|PASSWORD|PASSWD)"
SHOWN_VARIABLE = re.compile(rf"\$\{{?(?:(?i:env:{SECRET_NAME})|{SECRET_NAME})(?!\w)(?!:?\+)\}}?")
PRINTERS = {"echo", "printf", "write-output", "write-host"}

SHELLS = {"bash", "sh", "zsh", "dash", "pwsh", "powershell", "cmd"}
# cmd /c and powershell -Command run the rest of the line; sh -c runs only the next argument.
INLINE = {"-c", "-command", "/c", "/k"}
REST_OF_LINE = {"cmd", "pwsh", "powershell"}
ENCODED = {"-encodedcommand", "-enc", "-ec", "-e"}
# Programs that run code or other programs the hook cannot see.
OPAQUE = {
    "eval",
    "iex",
    "invoke-expression",
    "start-process",
    "saps",
    "start",
    "xargs",
    # Pseudo-terminal drivers can type into prompts meant for a person.
    "expect",
    "unbuffer",
    "socat",
    "winpty",
    "faketty",
}
REMOTE_SESSION = {"-computername", "-cn", "-session", "-hostname", "-vmname", "-containerid"}
# Inline Python/JavaScript is read for what it can do; Perl and Ruby stay opaque.
READABLE_INLINE = {"python", "python3", "py", "node", "deno", "bun"}
INLINE_CODE_FLAGS = {"-c", "-e", "--eval", "-p", "--print"}
RUNS_PROGRAMS = re.compile(
    r"subprocess|os\.(system|popen|exec|spawn)|\bpty\b|child_process|exec(Sync|File)?\s*\(|spawn(Sync)?\s*\("
    r"|\beval\s*\(|\bexec\s*\(|__import__|importlib|ctypes|\bFunction\s*\("
)
NETWORK = re.compile(
    r"\b(socket|urllib|http\.client|requests|httpx|aiohttp|smtplib|ftplib|axios|websocket)\b"
    r"|\bfetch\s*\(|https?\.request|\bnet\.connect"
)
WRITES = re.compile(
    r"write_text|write_bytes|open\s*\([^)]*['\"][wax]|shutil|os\.(remove|unlink|rename|replace|mkdir|makedirs)"
    r"|\.unlink\(|rmtree|mkdir\(|fs\.(write|append|rm|unlink|rename|mkdir)|writeFile|appendFile"
)
DELETES = re.compile(r"rmtree|os\.(remove|unlink)|\.unlink\(|fs\.(rm|unlink)")
INTERPRETERS = {"python", "python3", "py", "node", "perl", "ruby", "deno", "bun"}
PUBLISH = {
    "npm": "publish", "pnpm": "publish", "yarn": "publish", "twine": "upload", "docker": "push",
    "podman": "push", "cargo": "publish", "gem": "push", "dart": "publish", "flutter": "publish", "bun": "publish",
    "uv": "publish", "poetry": "publish", "hatch": "publish", "flit": "publish", "pdm": "publish",
    "deno": "publish", "jsr": "publish", "vsce": "publish", "ovsx": "publish", "dotnet": "push", "nuget": "push",}  # fmt: skip
REMOTE_SHELL = {"ssh", "scp", "sftp", "rsync"}
# Installs of packages, programs or new projects, which `installs: ask` confirms (ADR-0090);
# `uv sync` only restores what uv.lock already pins.
INSTALL = {
    "npm": {"install", "i", "ci", "add", "create", "exec", "x"}, "pnpm": {"install", "i", "add", "create", "dlx"},
    "yarn": {"install", "add", "create", "dlx"}, "bun": {"install", "i", "add", "create", "x"},
    "pip": {"install"}, "pip3": {"install"}, "uv": {"add", "pip", "tool"}, "pipx": {"install", "run"},
    "poetry": {"add", "install"}, "conda": {"install", "create"}, "cargo": {"add", "install"},
    "go": {"get", "install"}, "gem": {"install"}, "composer": {"require", "install", "create-project"},
    "flutter": {"pub"}, "dart": {"pub"}, "winget": {"install", "upgrade"}, "choco": {"install", "upgrade"},
    "scoop": {"install", "update"}, "apt": {"install"}, "apt-get": {"install"}, "brew": {"install", "upgrade"},
    "snap": {"install"}, "dnf": {"install"}, "yum": {"install"}, "pacman": {"-s", "-sy", "-syu"},
}  # fmt: skip
QUERIES = {"list", "show", "dir", "freeze", "tree"}  # `uv tool list`, `uv pip show`: nothing installed
FETCH_AND_RUN = {"npx", "pnpx", "bunx", "uvx"}  # download a package and run it
APPROVALS = {
    "intake approve",
    "adopt approve",
    "spec approve",  # from a terminal; in Claude Code the prompt hook records the reply (ADR-0037)
    "impasse decide",
    "claude disable",  # commands of the person, not approvals, held to the same terminal check
    "impasse close",
}
# The functions that record a person's decision; only a call counts, never a mention (ADR-0096).
APPROVES = re.compile(r"approve_\w+|record_chat_approval|apply_human_decision")
# Commands that create or rewrite commits; the person reviews every commit (ADR-0025).
COMMITS = {"commit", "merge", "rebase", "cherry-pick", "revert", "am"}
GIT_LOCAL = {
    "add", "commit", "merge", "rebase", "tag", "stash", "checkout", "switch", "cherry-pick", "revert", "am",
    "fetch", "pull", "clone", "init", "mv", "rm", "restore", "reset", "clean", "branch", "remote", "config",
    "worktree", "submodule", "apply", "notes", "bisect", "gc", "maintenance", "sparse-checkout", "lfs",
    "reflog",  # only `expire` and `delete` get here; plain `git reflog` reads
}  # fmt: skip
WRAPPERS = {"sudo", "env", "time", "nohup", "command", "exec", "nice", "timeout"}
# Wrapper options that take a value, and positional arguments a wrapper reads before the program.
WRAPPER_VALUES = {
    "sudo": {"-u", "-g", "-h", "-p", "-r", "-t", "-U", "-C", "-D"},
    "env": {"-u", "--unset", "-C", "--chdir"},
    "nice": {"-n", "--adjustment"},
    "time": {"-f", "-o", "--format", "--output"},
    "timeout": {"-s", "--signal", "-k", "--kill-after"},
    "uv": {
        "--with", "--with-requirements", "--with-editable", "--python", "-p", "--project", "--directory",
        "--env-file", "--extra", "--group", "--only-group", "--no-group", "--index", "--default-index",
        "--package", "--from",
    },
}  # fmt: skip
WRAPPER_POSITIONALS = {"timeout": 1}
PYTHONS = {"python", "python3", "py"}
READ_ONLY = {
    "cd", "set-location", "pushd", "popd", "ls", "dir", "cat", "type", "head", "tail", "grep", "rg",
    "find", "pwd", "echo", "printf", "wc", "which", "where", "command", "get-childitem", "get-content",
    "select-string", "get-command", "get-location", "less", "more", "stat", "file", "sort", "uniq",
    "diff", "tree", "test", "[", "[[", "true", "false", "du", "df", "date", "whoami", "aifw", "write-output",
    "cut", "tr", "nl", "basename", "dirname", "realpath", "sed", "awk", "gawk",  # see edits_files
    "select-object", "select", "out-string", "measure-object", "sort-object", "where-object",
    "write-host", "convertto-json", "convertfrom-json",  # PowerShell cmdlets that only shape output
    "",  # only variable assignments (L=x); $(...) inside them is analyzed on its own
}  # fmt: skip
AWK_INPLACE = re.compile(r"(-i|--include)[ =]?inplace\b")
# An unparenthesized > or | after print/printf is a redirect or a pipe (NR>=310 is a comparison, not one);
# `|&` and system() run commands.
AWK_WRITES = re.compile(r"\bprintf?\b(?:\"[^\"]*\"|[^;}\"])*[>|]|\|&|\bsystem\s*\(")
# Programs that put a file's content in front of the agent: on a secret file they are denied (ADR-0037).
SHOWS_CONTENT = {
    "cat", "type", "get-content", "gc", "less", "more", "head", "tail", "grep", "egrep", "fgrep", "zgrep", "rg",
    "ag", "findstr", "select-string", "sls", "xxd", "od", "hexdump", "strings", "bat", "nl", "awk",
    "gawk", "sed", "cut", "sort", "uniq", "tac", "rev", "base64", "certutil", "diff", "cmp", "comm",
    "jq", "yq", "fold", "column", "iconv", "format-hex",
}  # fmt: skip
GIT_SHOWS = {"show", "diff", "log", "blame", "cat-file", "grep", "annotate"}
SEARCHES = {"grep", "egrep", "fgrep", "zgrep", "rg", "ag", "findstr", "select-string", "sls"}
PATTERN_OPTIONS = {"-e", "--regexp", "-f", "--file", "-pattern"}
REDIRECTS = {">", ">>", ">|", "&>", "&>>", "1>", "2>", "1>>", "2>>"}


SQL_CLIENTS = {
    "psql", "pgcli", "mysql", "mariadb", "sqlcmd", "cqlsh", "clickhouse-client", "sqlite3", "duckdb", "usql",
}  # fmt: skip
# Clients of a database that is never this machine's.
REMOTE_CLIENTS = {"bq", "snowsql", "mycli", "sqlplus", "cockroach-sql", "heroku-sql"}
SQL_CLIENTS |= REMOTE_CLIENTS | {"invoke-sqlcmd"}
LOCAL_CAPABLE = {"mycli", "sqlplus", "cockroach-sql"}  # local only when the line shows a local destination
# A program and the word that turns it into a client.
CLIENT_SUBCOMMANDS = {
    "clickhouse": ("client", "clickhouse-client"),
    "cockroach": ("sql", "cockroach-sql"),
    "heroku": ("pg:psql", "heroku-sql"),
}
MONGO_CLIENTS = {"mongosh", "mongo"}
HOSTED_TOOLS = {"neonctl", "neon", "turso", "pscale"}
# Clients judged by their own rules (remote deletion, TRUNCATE alone); DROP and TRUNCATE TABLE count anywhere.
DB_PROGRAMS = SQL_CLIENTS | MONGO_CLIENTS | HOSTED_TOOLS
DB_PROGRAMS |= {"wrangler", "supabase", "prisma", "redis-cli", "dropdb", "mysqladmin", "gcloud", "firebase"}
# They run one of the programs above when their text names it; ssh always runs it on another machine.
DB_WRAPPERS = {"ssh", "docker", "podman", "kubectl", "xargs"}
HTTP_PROGRAMS = {"curl", "wget", "invoke-webrequest", "invoke-restmethod", "iwr", "irm"}
# Denied in any database.
DROP_SQL = r"\bdrop\s+(table|database|schema)\b|\btruncate\s+table\b"
# A client also takes TRUNCATE alone, where a statement starts: a line, after `;` or an opening quote.
TRUNCATE_STATEMENT = (
    r"""(^(-[ceqQ]|--(command|execute|query)=)?|;|(-[\w-]+[ =]|\becho )\s*["'])[ \t]*truncate\s+[\w"`\[]"""
)
DROP_ANYWHERE = re.compile(
    DROP_SQL + r"|\.drop\s*\(|\bdropDatabase\s*\(|" + TRUNCATE_STATEMENT, re.IGNORECASE | re.MULTILINE
)
# Denied only in a remote database; `drop` needs an SQL object, so a text such as 'drop shipping' is none.
REMOTE_SQL = re.compile(
    r"\bdelete\s+from\b|\bdrop\s+(view|index|column|function|procedure|trigger|sequence|type|role|user"
    r"|materialized|constraint|extension|policy|collection|keyspace)\b",
    re.IGNORECASE,
)
REMOTE_MONGO = re.compile(r"\b(deleteOne|deleteMany|findOneAndDelete|remove)\s*\(")
REDIS_DELETIONS = {"del", "unlink", "hdel", "srem", "zrem", "getdel", "flushdb", "flushall"}
REDIS_VALUED = {"-h", "-p", "-a", "-u", "-n", "-i", "-r", "-d", "-D", "--user", "--pass"}
REDIS_VALUED |= {"--cacert", "--cacertdir", "--cert", "--key", "--sni", "--tls-ciphers", "--tls-ciphersuites"}
# After one of these a client's name is only its argument: `which dropdb`, `docker logs psql`.
NAMES_ONLY = SEARCHES | {"which", "logs", "cat", "tail", "head", "ls", "less", "man"}
# An HTTP value that is no destination: a header, a body or a user, alone or glued to its option.
CURL_NOWHERE = re.compile(r"-[a-zA-Z]*[Hdu]|--header|--data[\w-]*")  # curl and wget
CURL_NOWHERE_GLUED = re.compile(r"-[Hdu].|--header=|--data[\w-]*=")
CMDLET_NOWHERE = re.compile(r"-headers|-body", re.IGNORECASE)
CMDLET_NOWHERE_GLUED = re.compile(r"(-headers|-body):", re.IGNORECASE)
DROP_STATEMENT = re.compile(DROP_SQL, re.IGNORECASE)  # denied in any command that is no known citation
# Programs that only read, search or write what they are given: SQL in their words is cited.
CITERS = (READ_ONLY - {""}) | SEARCHES | {"git", "gh", "multica", "sed", "jq", "tee"}
CITERS |= {"out-file", "set-content", "add-content", "for", "foreach"}
# The same inside a wrapper's line, where a word such as `test` may name a container.
WRAPPED_CITERS = SEARCHES | {"cat", "head", "tail", "less", "logs", "echo", "printf", "sed", "jq", "awk"}
WRAPPED_CITERS |= {"git", "gh", "multica", "tee"}
DATABASE_URL = re.compile(
    r"(postgres(ql)?|mysql|mariadb|mongodb(\+srv)?|rediss?|clickhouse|libsql|https?)://"
)
# `mongosh host:27017/x`, without a scheme.
MONGO_ADDRESS = re.compile(r"[\w-]+(\.[\w-]+)*:\d+(/|$)|[\w-]+(\.[\w-]+)+/[\w-]+$")
# Hosted databases reached over HTTP, by domain or by the name of the variable that holds it.
DATABASE_DOMAINS = (
    "supabase.co", "supabase.com", "neon.tech", "firebaseio.com", "firestore.googleapis.com", "mongodb.net",
    "mongodb.com", "planetscale.com", "psdb.cloud", "turso.io", "upstash.io", "cockroachlabs.cloud",
)  # fmt: skip
DATABASE_NAMES = "SUPABASE|NEON|FIREBASE|MONGO|PLANETSCALE|TURSO|UPSTASH|DATABASE"
HOSTED_ADDRESS = re.compile(
    rf"(?<![\w-])({'|'.join(map(re.escape, DATABASE_DOMAINS))})(?![\w-])"
    rf"|\$\{{?(env:)?\w*({DATABASE_NAMES})|%\w*({DATABASE_NAMES})\w*%",
    re.IGNORECASE,
)
HTTP_DELETE = re.compile(
    r"""(?:^|\s)(?:-[a-zA-Z]*X\s*|(?i:--request|--method|-method)[=\s:])['"]?(?i:delete)\b"""
)
# Options whose next word is a destination, and those whose next word is something else.
DESTINATION_OPTIONS = {"-h", "--host", "-d", "--dbname", "--db-url", "--url"}
CLIENT_VALUED = {
    "-c", "-f", "-U", "-p", "-o", "-L", "-v", "-P", "-F", "-R", "-T", "-u", "-e", "--command", "--file",
    "--username", "--password", "--port", "--output", "--log-file", "--set", "--variable", "--eval",
}  # fmt: skip
VARIABLE = re.compile(r"^[\"']?(\$|%\w+%)|__aifw_embedded__")


def local_host(host):
    host = re.sub(r"^tcp:|[,\\].*$", "", host.strip("\"'").lower())  # sqlcmd `tcp:server\instance,1433`
    local = {"", "localhost", "127.0.0.1", "::1", "[::1]", ".", "(local)"}
    return host in local or host.startswith(("/", "(localdb)"))


def url_host(url):
    netloc = re.split(r"[/?#]", url.split("://", 1)[1], maxsplit=1)[0].rsplit("@", 1)[-1]
    return netloc[: netloc.find("]") + 1] if netloc.startswith("[") else netloc.split(":")[0]


def remote_database(name, args, contained=False):
    """The client connects elsewhere: a host option, a URL or host, or a variable where the destination
    goes; a variable anywhere else (a key, an output file, a text) says nothing. Inside a container
    (`contained`), a host without a dot is a compose service and a database name may be a variable."""
    host_option = "-S" if name == "sqlcmd" else "-h"
    hosts, previous = [], ""
    database = {"-d", "--dbname"}
    destination = DESTINATION_OPTIONS - (database if contained else set())
    named = ("--db-url=", "--url=") if contained else ("--dbname=", "--db-url=", "--url=")
    for word in args:
        glued = name == "redis-cli" and word.startswith("-u") and len(word) > 2  # `-u"$URL"`
        value = word[2:] if glued else re.sub(r"^--[\w-]+=", "", word)
        positional = not word.startswith("-") and previous not in CLIENT_VALUED | REDIRECTS | database
        if previous in {host_option, "--host"} or previous.lower() == "-serverinstance":
            hosts.append(word)
        elif word.startswith(host_option) and len(word) > 2:
            hosts.append(word[2:])
        elif word.startswith("--host="):
            hosts.append(value)
        elif DATABASE_URL.match(value):
            hosts.append(url_host(value))
        elif found := re.search(r"(?:^|\s)host(?:addr)?=([^\s'\"]+)", value):
            hosts.append(found[1])
        elif name in MONGO_CLIENTS and positional and MONGO_ADDRESS.match(value):
            hosts.append(re.split(r"[:/]", value)[0])
        elif VARIABLE.search(value) and (
            glued
            or ((previous in database or word.startswith("--dbname=")) and "URL" in value.upper())
            or previous in destination
            or word.startswith(named)
            or (name == "redis-cli" and previous == "-u")
            or (name in {"psql", "pgcli", "usql"} | MONGO_CLIENTS and positional)
        ):
            return True
        previous = word
    if contained:
        hosts = [h for h in hosts if "." in h or VARIABLE.search(h)]
    return not all(local_host(h) for h in hosts)


def redis_command(args):
    """The command of a redis-cli call: its first word that is no option nor the value of one."""
    valued = False
    for word in args:
        if valued:
            valued = False
        elif word.startswith("-"):
            valued = word in REDIS_VALUED
        else:
            return word.lower()
    return ""


def as_client(name, args):
    """`clickhouse client`, `cockroach sql` and `heroku pg:psql` are one client each."""
    word, client = CLIENT_SUBCOMMANDS.get(name, ("", ""))
    return (client, args[args.index(word) + 1 :]) if word in args else (name, args)


def client_deletes(name, args, text, stdin, ssh=False, contained=False):
    """One database program: a drop counts in any database, the other deletions only in a remote one."""
    name, args = as_client(name, args)
    remote = ssh or connects_elsewhere(name, args, contained)
    lowered = {a.lower() for a in args}
    if "--help" in lowered or (name in HOSTED_TOOLS | {"gcloud"} and "-h" in lowered):
        return False
    if name == "dropdb":
        return not {"-?", "--version", "-V"} & set(args)
    if name == "mysqladmin":
        return "drop" in lowered
    if name == "redis-cli":
        command = redis_command(args)  # none when the commands are fed to it
        return remote and bool(REDIS_DELETIONS & ({command} if command else set(stdin.lower().split())))
    if name == "gcloud":
        if "delete" in lowered and lowered & {"sql", "spanner", "firestore"}:
            return True
        fed = DROP_ANYWHERE.search(text) or REMOTE_SQL.search(text)
        return {"sql", "connect"} <= lowered and bool(fed)
    if name == "firebase":
        return bool(lowered & {"firestore:delete", "database:remove"})
    if name == "bq" and "rm" in lowered:
        return True
    if name in HOSTED_TOOLS and {"delete", "destroy"} & lowered:
        return True
    pattern = REMOTE_MONGO if name in MONGO_CLIENTS else REMOTE_SQL
    return bool(DROP_ANYWHERE.search(text) or (remote and pattern.search(text)))


def shown_hosts(args):
    """The destinations a line shows: a host option, a URL or `user@host`."""
    for previous, word in zip(["", *args], args):
        value = re.sub(r"^--[\w-]+=", "", word)
        if previous in {"-h", "--host"}:
            yield word
        elif word.startswith("--host=") or (word.startswith("-h") and len(word) > 2):
            yield value if word.startswith("--") else word[2:]
        elif DATABASE_URL.match(value):
            yield url_host(value)
        elif not re.search(r"\s", word) and (found := re.search(r"[^@]@([^/@]+)", word)):
            yield found[1]


def connects_elsewhere(name, args, contained=False):
    if name in LOCAL_CAPABLE:
        hosts = [re.sub(r":\d+$", "", host) for host in shown_hosts(args)]
        return not hosts or not all(local_host(host) for host in hosts)
    if name in HOSTED_TOOLS | REMOTE_CLIENTS:
        return True
    if name == "wrangler":
        return "--remote" in args
    return (name == "supabase" and "--linked" in args) or remote_database(name, args, contained)


def without_redirects(words):
    """(the words a program gets, the texts of its here-strings): a redirect or heredoc and its target are
    neither a command nor an argument."""
    kept, fed, rest = [], [], iter(words)
    for word in rest:
        if set(word) & set("<>") and not set(word) - set("<>&|"):
            target = next(rest, "")
            if word == "<<<":
                fed.append(target)
        else:
            kept.append(word)
    return kept, fed


def shell_words(line):
    try:
        return lex(line)
    except ValueError:  # a quote left open, as in a line of a longer heredoc
        return line.split()


# Their words are what they print; the words of a search or a log reader are not their output.
TEXT_PRINTERS = PRINTERS | {"sed", "awk", "gawk"}


def piped_text(words, fed):
    """What a command passes down a pipe: what fed it, plus its words when it prints them."""
    printed = program(words)[0] in TEXT_PRINTERS or (len(words) == 1 and " " in words[0])  # `"..." | psql`
    return "\n".join([fed, *words] if fed else words) if printed else fed


def feeds_client(words):
    """A database program receives the pipe, alone or inside a wrapper: any producer's words may run."""
    clients = DB_PROGRAMS | set(CLIENT_SUBCOMMANDS)
    return any(name_of(part.strip("\"'")) in clients for word in words for part in word.split())


def commands_in(words):
    """(words, what is piped into them) of each command, also those inside a word that holds a command line;
    a quoted word stays one word."""
    current, fed = [], ""
    for word in [*words, ";"]:
        if word and not set(word) - set("();&|"):
            yield current, fed
            fed = piped_text(current, fed) if word in {"|", "|&"} else ""
            current = []
        else:
            current.append(word)
            if re.search(r"\s", word):
                for line in word.splitlines():
                    words_of_line = shell_words(line)
                    if words_of_line != [word]:  # a no-break space splits nothing
                        yield from commands_in(words_of_line)


def wrapped_deletes(name, args, text, stdin):
    """A wrapper runs a database program named in one of the commands of its line or of its input."""
    contained = name in {"docker", "podman", "kubectl"} and "exec" in args
    for line in [args, *map(shell_words, stdin.splitlines())]:
        for command, fed in commands_in(line):
            words, _ = without_redirects(command)
            for i, word in enumerate(words):
                client = name_of(word)
                if client not in DB_PROGRAMS | set(CLIENT_SUBCOMMANDS) or NAMES_ONLY & {
                    name_of(w) for w in words[:i]
                }:
                    continue
                piped = f"{stdin}\n{fed}"
                if client_deletes(client, words[i + 1 :], text, piped, name == "ssh", contained):
                    return True
    return False


def without_messages(words):
    """The words without the values of `-m` and `--message`, which are never SQL."""
    return [
        word
        for previous, word in zip(["", *words], words)
        if not (re.fullmatch(r"-[A-Za-z]*m|--message", previous) or word.startswith("--message="))
    ]


def wrapped_drops(args, stdin):
    """DROP or TRUNCATE TABLE on a wrapper's line that no command in it merely cites."""
    if not DROP_STATEMENT.search("\n".join([*args, stdin])):
        return False
    cited = False
    for line in [args, *map(shell_words, stdin.splitlines())]:
        for command, fed in commands_in(line):
            tests = any(verifies(command[i:]) for i in range(len(command)))
            cites = bool(WRAPPED_CITERS & {name_of(word) for word in command}) or tests
            if DROP_STATEMENT.search(fed) and not cites:  # piped into something that may run it
                return True
            said = DROP_STATEMENT.search(" ".join(command))
            message = said and not DROP_STATEMENT.search(" ".join(without_messages(command)))
            cited = cited or bool(said and (cites or message))
    return not cited


def destinations(name, args):
    """The words of an HTTP call that can say where it goes."""
    curl = name in {"curl", "wget"}
    valued, joined = (CURL_NOWHERE, CURL_NOWHERE_GLUED) if curl else (CMDLET_NOWHERE, CMDLET_NOWHERE_GLUED)
    skipped = False
    for word in args:
        if skipped:
            skipped = False
        elif valued.fullmatch(word):
            skipped = True
        elif not joined.match(word):
            yield word


def destroys_data(name, args, stdin=""):
    """The command deletes data in a database; `stdin` is what a heredoc or a pipe feeds it."""
    args, here = without_redirects(args)
    stdin = "\n".join([stdin, *here])
    text = "\n".join([*args, stdin])
    if as_client(name, args)[0] in DB_PROGRAMS:
        spanner = name == "gcloud" and not {"--help", "-h"} & set(args) and DROP_STATEMENT.search(text)
        return client_deletes(name, args, text, stdin) or bool(spanner)
    if name in DB_WRAPPERS:
        return wrapped_deletes(name, args, text, stdin) or wrapped_drops(args, stdin)
    if name == "find" and {"-exec", "-execdir"} & set(args):
        return wrapped_drops(args, stdin)
    if name in CITERS | SHELLS | {BLOCK, EMBEDDED} or name.startswith("format-"):  # shells are read inside
        return False
    if verifies([name, *args]):  # `pytest -k "drop table"` picks tests
        return False
    args = without_messages(args)
    # code in a heredoc is how files get edited: an interpreter is judged by its words alone
    if DROP_STATEMENT.search(" ".join(args if name in INTERPRETERS else [*args, stdin])):
        return True
    if name in HTTP_PROGRAMS:
        deletes = HTTP_DELETE.search(text) or DROP_ANYWHERE.search(text) or REMOTE_SQL.search(text)
        return bool(deletes) and any(HOSTED_ADDRESS.search(a) for a in destinations(name, args))
    return False


def secret_file(word, cwd=None):
    """A file that usually holds secrets; an .npmrc given by an absolute path counts outside the project."""
    if SECRET_FILE.search(word):
        return True
    text = word.replace("\\", "/")
    if cwd is None or not text.lower().endswith("/.npmrc"):
        return False
    path = Path(gitbash_path(text))
    return path.is_absolute() and not path.resolve().is_relative_to(Path(find_root(cwd) or cwd).resolve())


# The raw text of a command, quotes and comments included, read by the rules of one shell.
def raw_tokens(quoted, escaped):
    return re.compile(
        rf"(?P<quoted>{quoted}|'[^']*')|(?P<comment>(?<![^\s;&|()<>])#[^\n]*)|(?P<escaped>{escaped})"
        r"|(?P<separator>&&|\|\||\|&|(?<![<>])&(?![>&])|(?<!>)\||[;\n])|(?P<open>[({])|(?P<close>[)}])"
        r"""|[^\\`"'#&|;\n(){}<>]+|[\s\S]"""
    )


# bash: `\` escapes and a backtick substitutes; PowerShell: a backtick escapes and `\` is a character.
BASH_TOKENS = raw_tokens(r'"(?:\\[\s\S]|[^"\\])*"', r"\\[\s\S]")
POWERSHELL_TOKENS = raw_tokens(r'"(?:`[\s\S]|""|[^"`])*"', r"`[\s\S]")
# `\$env:` after a space or a quote is bash escaping it, not a path; `[^\S\n]` keeps the search linear.
POWERSHELL = re.compile(
    r"(?<![\s\"']\\)\$\{?env:|(^|[;&|\n({=])[^\S\n]*(write|get|set|invoke|new|remove|select|where|foreach|out|test|join|resolve"
    r"|copy|move|start|stop|convertto|convertfrom|format|measure|sort|add|clear|split|import|export)-[a-z]+",
    re.IGNORECASE,
)
SUBSTITUTION = re.compile(r"\$\(((?:[^()]|\((?:[^()]|\([^()]*\))*\))*)\)")
# What only asks about a value shows nothing of it: `.Length`, a test, a comparison.
ENV = r"\$\{?env:\w+\}?"
MEMBER = r"\.(Length|StartsWith|EndsWith|Contains|Equals|IndexOf)\b(\([^()]*\))?"
COMPARE = r"""\s+-(eq|ne|like|notlike|match|notmatch)\s+(\$\w+|"[^"]*"|'[^']*'|\d+)"""
# Among the arguments of a command a test or comparison counts only inside `( )`: bare, they are words.
EMPTINESS_TEST = re.compile(
    rf"(?<=\()\s*(\[[\w.]+\]::)?IsNullOr\w+\s*\([^()]*\)|(\(\s*{ENV}\s*\)|{ENV}){MEMBER}|(?<=\()\s*{ENV}{COMPARE}",
    re.IGNORECASE,
)
# An expression alone on its line, which PowerShell evaluates rather than passes as words.
LONE_TEST = re.compile(rf"(\(\s*{ENV}\s*\)|{ENV})({MEMBER}|{COMPARE})", re.IGNORECASE)
# `$env:NAME`, also a part of it: `.Substring(0,8)`, `.Trim()`, `[0]`.
VALUE_OF = re.compile(
    rf"\$\{{?env:{SECRET_NAME}\}}?(?!\w)(\.(?!Length\b)\w+(\((?:[^()]|\([^()]*\))*\))?|\[[^\]]*\])*",
    re.IGNORECASE,
)
STDOUT_HIDDEN = re.compile(r"(?<![2-9>])(&>|1?>)(?!&\d)|\*>")
HOST_HIDDEN = re.compile(r"(\*|6)>")  # Write-Host does not go to stdout
ERROR_REDIRECT = re.compile(r"(?<!\s)(\s+[2-5]>(&1|\s*[\w$./\\:]+))+$")  # leaves the value on the screen


def raw_commands(text, tokens):
    """[(text of each command, the separator after it)], outside quotes, comments and brackets."""
    found, current, depth = [], "", 0
    for token in tokens.finditer(text):
        if token["comment"]:
            continue
        if token["open"]:
            depth += 1
        elif token["close"]:
            depth = max(depth - 1, 0)
        elif token["separator"] and not depth:
            found.append((current, token[0]))
            current = ""
            continue
        current += token[0]
    return [*found, (current, "")]


def unquoted(text, tokens):
    return "".join(t[0] for t in tokens.finditer(text) if not (t["quoted"] or t["escaped"] or t["comment"]))


def raw_groups(command, tokens):
    """[(content, what follows it)] of each `( )` that opens the command and each `{ }` that is a word."""
    found, depth, start = [], 0, None
    for token in tokens.finditer(command):
        at = token.start()
        if token["open"]:
            if token[0] == "(":
                opens = at == 0
            elif tokens is POWERSHELL_TOKENS:  # `try{` opens a block; `${` and `@{` do not
                opens = at == 0 or command[at - 1] not in "$@"
            else:
                opens = at == 0 or command[at - 1].isspace()
            if not depth and opens:
                start = at
            depth += 1
        elif token["close"] and depth:
            depth -= 1
            if not depth and start is not None:
                found.append((command[start + 1 : at], command[at + 1 :]))
                start = None
    return found


def prints_value(words, tokens):
    """The words a command prints hold a secret variable, or a substitution in them prints one."""
    live = ""
    for token in tokens.finditer(words):
        if token["escaped"] or token["comment"] or (token["quoted"] or "").startswith("'"):
            continue  # nothing expands there
        live += token[0]
    escape = r"\\." if tokens is BASH_TOKENS else r"`."
    live = re.sub(escape, "", live)
    # inside quotes a member or a test is text, so only the value expands there
    shown = re.sub(
        rf'("[^"]*")|{EMPTINESS_TEST.pattern}',
        lambda m: m[1] or "",
        SUBSTITUTION.sub("", live),
        flags=re.IGNORECASE,
    )
    if SHOWN_VARIABLE.search(shown):
        return True
    return any(shows_secret(body, tokens) for body in SUBSTITUTION.findall(live))


def shows_secret(text, tokens=None):
    """echo, printf, their PowerShell forms, or a value or string alone in PowerShell, putting a secret
    variable on the screen."""
    if tokens is None:
        text = text.replace("\r\n", "\n")
        tokens = POWERSHELL_TOKENS if POWERSHELL.search(text) else BASH_TOKENS
    for command, after in raw_commands(text, tokens):
        command = command.strip()
        condition = False
        while command and (first := command.split(maxsplit=1))[0] in LEADERS - {"(", "{"}:
            condition = first[0] in {"if", "elif", "while"}
            command = first[1].strip() if len(first) > 1 else ""
        command = re.sub(r"""^(\w+=("[^"]*"|'[^']*'|[^\s"'()]*)\s+)+""", "", command)
        if after in {"|", "|&"} or not command:
            continue  # another program reads the output
        if tokens is POWERSHELL_TOKENS:
            alone = ERROR_REDIRECT.sub("", command)
            if LONE_TEST.fullmatch(alone):
                continue
            if (
                alone.startswith('"')
                and tokens.match(alone)["quoted"] == alone
                and prints_value(alone, tokens)
            ):
                return True
            if VALUE_OF.fullmatch(alone) or (
                alone.startswith("$(") and SUBSTITUTION.fullmatch(alone) and prints_value(alone, tokens)
            ):
                return True
        name = program(command.split())[0]
        if name in SHELLS and not STDOUT_HIDDEN.search(unquoted(command, tokens)):
            try:  # `bash -c '...'` inside a block runs its own line
                run, args = program(lex(command))
            except ValueError:
                run, args = "", []
            code = inline_code(run, args, [a.lower() for a in args]) if run in SHELLS else None
            if code and shows_secret(code):
                return True
        if name in PRINTERS:
            hidden = HOST_HIDDEN if name == "write-host" else STDOUT_HIDDEN
            if not hidden.search(unquoted(command, tokens)) and prints_value(command, tokens):
                return True
            continue
        groups = raw_groups(command, tokens)
        if condition and tokens is POWERSHELL_TOKENS and command.startswith("("):
            groups = groups[1:]  # `if ($env:X) { }` tests the value and shows nothing
        for inner, rest in groups:
            # a PowerShell block redirects stdout but not what Write-Host inside it shows
            hidden = STDOUT_HIDDEN if tokens is BASH_TOKENS else HOST_HIDDEN
            if not hidden.search(unquoted(rest, tokens)) and shows_secret(inner, tokens):
                return True
    return False


def git_subcommand(args):
    """The git subcommand after the global options: `git --no-pager -C . diff` is a diff."""
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] in GIT_VALUE_OPTIONS else 1
    return (args[i].lower(), i) if i < len(args) else ("", i)


UPLOAD = re.compile(r"^(?:(?:-[A-Za-z]*[dFT]|--[\w-]+=)?[\w.\[\]-]*=?[@<]|-[A-Za-z]*[TF](?=[.~])|--[\w-]+=)")
# A key that only authenticates the connection is not sent: the option before it, or the word holding both.
IDENTITY_OPTIONS = {
    "ssh": {"-i"}, "scp": {"-i"}, "sftp": {"-i"}, "rsync": {"-e", "--rsh", "--exclude"}, "tar": {"--exclude"},
    "curl": {"--key", "--cert", "--cacert", "-E"},
    "kubectl": {"--kubeconfig"}, "helm": {"--kubeconfig"}, "aws": {"--ca-bundle"},
}  # fmt: skip
IDENTITY_LETTER = {"ssh": "i", "scp": "i", "sftp": "i", "rsync": "e", "curl": "E"}
SSH_IDENTITY = re.compile(r"-i.|(-o)?(?i:IdentityFile)[= ]")
IDENTITY_WORD = {
    "ssh": SSH_IDENTITY, "scp": SSH_IDENTITY, "sftp": SSH_IDENTITY,
    "rsync": re.compile(r"--rsh=|-[A-Za-z]*e."), "curl": re.compile(r"--(key|cert|cacert)=|-E."),
}  # fmt: skip


# Programs of a hosting service; a secret named to them is sent only by a command word that sends.
HOSTING_PROGRAMS = {"vercel", "netlify", "fly", "flyctl", "heroku", "railway", "wrangler", "supabase", "eas"}
HOSTING_PROGRAMS |= {"kubectl", "firebase", "aws", "gcloud", "az", "helm"}
SENDING = re.compile(
    r"(create|put|update|set|upload)(-.*)?|add|import|push|deploy|apply|replace|install|upgrade|bulk"
)
COPIES = {"cp", "mv", "sync", "rsync", "scp"}  # these send only a local source
REMOTE_PATH = re.compile(r"[^\\:=]{2,}:")  # `s3://bucket/x`, `pod:/x`; not a drive letter


def uploads_secret(name, args, cwd=None):
    """A hosting program sends a secret file; what it downloads or writes into one (`> .env`) is not sent."""
    if name not in HOSTING_PROGRAMS:
        return False
    if "exec" in args and "--" in args:  # what follows runs inside the container
        args = args[: args.index("--")]
    given = [a for previous, a in zip(["", *args], args) if previous not in REDIRECTS]
    # `--from-env-file=.env` and `env=.env` name the file too; a kubeconfig only authenticates
    given = [re.sub(r"^(--[\w-]+=)?([\w.-]+=)?", "", a) for a in given if not a.startswith("--kubeconfig=")]
    words = {a.lower().rsplit(":", 1)[-1] for a in args if not a.startswith("-")}  # `env:import` imports
    if words & COPIES:  # a local source goes before the remote destination
        return any(
            secret_file(word, cwd)
            and not REMOTE_PATH.match(word)
            and any(REMOTE_PATH.match(later) for later in given[i + 1 :])
            for i, word in enumerate(given)
        )
    sends = any(map(SENDING.fullmatch, words)) or (name == "railway" and "--set" in args)
    return sends and secret_use(name, given, cwd) is not None


SCREENS = {"-", "/dev/stdout", "/dev/stderr", "/dev/tty", "/dev/fd/1", "/dev/fd/2"}


# These print back what they read; `x509`, `req`, `verify` and `s_client` read public certificates.
OPENSSL_CONTENT = {"enc", "base64", "rsa", "ec", "pkey", "pkcs8", "pkcs12"}


def prints_content(args):
    """openssl shows what it read: nothing sends the output elsewhere or keeps it to the public key."""
    if "-pubin" in args or ("-text" not in args and {"-pubout", "-noout"} & set(args)):
        return False
    kept = {"-out", ">", ">>", ">|", "&>", "1>"}  # `2>` keeps only the errors
    return not any(
        option in kept and previous != "2" and target not in SCREENS
        for previous, option, target in zip(["", *args], args, args[1:])
    )


def on_screen(name, args, cwd=None):
    """A command that puts a secret file it names on the screen, as `cat` does."""
    if name in {"cp", "mv", "ln", "install"}:
        return bool(SCREENS & set(args))
    if name == "dd":  # without `of=` it writes to the screen
        out = next((a[3:] for a in args if a.startswith("of=")), "-")
        return out in SCREENS and any(secret_file(a[3:], cwd) for a in args if a.startswith("if="))
    if name == "tee":
        return any(previous == "<" and secret_file(a, cwd) for previous, a in zip(args, args[1:]))
    if name == "openssl" and args[:1] and args[0] in OPENSSL_CONTENT:
        return prints_content(args) and any(
            option in {"-in", "<"} and secret_file(file, cwd) for option, file in zip(args, args[1:])
        )
    return name == "curl" and any(a.lower().startswith("file:") and secret_file(a, cwd) for a in args)


def secret_use(name, args, cwd=None):
    """How the command uses a file that usually holds secrets: "read" when it shows the content,
    "mention" when it only names or writes it, None when it names none. A search pattern and a
    redirect target are not reads: `grep .env .gitignore`, `cat .env.example > .env`."""
    lowered = [a.lower() for a in args]
    sub, at = git_subcommand(args) if name == "git" else ("", -1)
    operands = list(range(at + 1, len(args))) if name == "git" else list(range(len(args)))
    if name in SEARCHES or sub == "grep":
        given = [i + 1 for i in operands if lowered[i] in PATTERN_OPTIONS]
        positional = [i for i in operands if not args[i].startswith("-") and args[i] not in REDIRECTS]
        operands = [i for i in operands if i not in (given or positional[:1])]  # the pattern is no file
    written = {i + 1 for i in operands if args[i] in REDIRECTS} | {
        i for i in operands if args[i].startswith(">") and args[i] not in REDIRECTS
    }
    words = list(args)
    if name in {"curl", "wget", "gh"}:  # `@file` and `field=@file` upload the file
        words = [UPLOAD.sub("", a).split(";")[0] if UPLOAD.match(a) else a for a in args]
    identity = {i + 1 for i in operands if args[i] in IDENTITY_OPTIONS.get(name, ())}
    if letter := IDENTITY_LETTER.get(name):  # grouped: `ssh -vi key`, `rsync -ave "ssh -i key"`
        identity |= {i + 1 for i in operands if re.fullmatch(rf"-[A-Za-z]*{letter}", args[i])}
    if name in IDENTITY_WORD:
        identity |= {i for i in operands if IDENTITY_WORD[name].match(args[i])}
    if sub in {"commit", "tag"}:  # the text of -m is no file; the one -F reads becomes the message
        identity |= {i + 1 for i in operands if re.fullmatch(r"-[A-Za-z]*m|--message", args[i])}
        identity |= {i for i in operands if re.match(r"-m.|--message=", args[i])}
        words = [re.sub(r"^(-[A-Za-z]*F|--file=)", "", a) for a in args]
    named = [i for i in operands if i not in identity and secret_file(words[i].lstrip(">&|"), cwd)]
    if not named:
        return "read" if name == "dd" and on_screen(name, args, cwd) else None
    if on_screen(name, args, cwd):
        return "read"
    shows = name in SHOWS_CONTENT or sub in GIT_SHOWS
    return "read" if shows and any(i not in written for i in named) else "mention"


GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
GIT_READ = {
    "status", "diff", "log", "show", "rev-parse", "ls-files", "ls-tree", "blame", "grep", "describe",
    "shortlog", "cat-file", "show-ref", "for-each-ref", "reflog", "help", "version", "check-ignore",
}  # fmt: skip
# The first argument that only lists, per subcommand: `git tag -a` and `git stash -a` create, not list.
GIT_LISTING = {
    "branch": {"-a", "-r", "-v", "-vv", "-l", "--list", "--show-current"},
    "tag": {"-l", "--list", "-n", "-v", "--verify"},
    "remote": {"-v", "show", "get-url"},
    "stash": {"list", "show"},
    "config": {"-l", "--list", "--get", "--get-all", "list", "get"},  # git 2.46+: git config list|get
    "worktree": {"list"},
    "submodule": {"status"},
}
# Options that change something wherever they appear: `git branch -r -d x` deletes, not lists.
GIT_CHANGES = {
    "branch": {
        "-d", "-D", "--delete", "-m", "-M", "--move", "-c", "-C", "--copy", "-u", "--set-upstream-to",
        "--unset-upstream", "--edit-description", "-f", "--force",
    },
    "tag": {"-a", "--annotate", "-s", "--sign", "-u", "--local-user", "-d", "--delete", "-f", "--force", "-m", "-F"},
}  # fmt: skip
# Programs whose job is writing files; any other unknown program is marked as such (ADR-0038).
FILE_WRITERS = {
    "cp", "mv", "touch", "mkdir", "tee", "ln", "install", "rsync", "truncate", "chmod", "chown", "patch",
    "tar", "unzip", "copy", "move", "ren", "rename", "mklink", "copy-item", "cpi", "move-item", "mi",
    "new-item", "ni", "set-content", "sc", "add-content", "ac", "out-file", "rename-item", "rni",
    "rm", "del", "erase", "rmdir", "rd", "unlink", "remove-item", "ri", "md", "xcopy", "robocopy",
    "find",  # only here with -exec or -delete
}  # fmt: skip
SEVERITY = [
    "opaque", "destructive", "deploy", "publish", "git-remote", "external-write", "install", "secret-read",
    "commit", "git-local", "filesystem-write", "external-read", "read-only",
]  # fmt: skip


def request(kind, **extra):
    return dict(kind=kind, mutation=kind not in {"read-only", "external-read", "secret-read"}, **extra)


MAVEN_PUBLISH = {"deploy", "deploy:deploy", "deploy:deploy-file", "release:prepare", "release:perform"}
# Options whose next word is a value, not a task or goal, per tool and case-sensitive: gradle -x
# publish skips publishing, while mvn -B and gradle -s are flags.
BUILD_VALUE_OPTIONS = {
    "gradle": {
        "-x", "--exclude-task", "-p", "--project-dir", "-b", "--build-file", "-c", "--settings-file",
        "--group", "--task", "-I", "--init-script", "-g", "--gradle-user-home", "-D", "-P",
    },
    "mvn": {
        "-pl", "--projects", "-f", "--file", "-s", "--settings", "-gs", "--global-settings", "-rf",
        "--resume-from", "-t", "--toolchains", "-P", "--activate-profiles", "-l", "--log-file", "-T",
        "--threads", "-D",
    },
}  # fmt: skip

MAKES = {"make", "gmake", "mingw32-make"}
# make options that take the next word as a value: the short one, alone or closing a group of flags
# that take none (-sC dir), and the long one, whole or abbreviated (--dir).
MAKE_SHORT_VALUE = re.compile(r"-[bBdehikLmnpqrRsStvw]*[CfIoWE]")
MAKE_LONG_VALUES = (
    "--directory", "--file", "--makefile", "--include-dir", "--old-file", "--assume-old", "--what-if",
    "--new-file", "--assume-new", "--eval",
)  # fmt: skip


def make_goal_kinds(args):
    """The kinds the goal names ask for, "deploy" and "publish"; the Makefile is not read (ADR-0094)."""
    goals, i = [], 0
    while i < len(args):
        a = args[i]
        i += 1
        if set(a) <= set("<>&|") and set(a) & set("<>"):
            i += 1  # a redirection and its target are no goal
        # shortcut: the word after `$(...)` counts as a goal, options too (over-flags); parse words if noisy.
        elif i > 1 and args[i - 2] == EMBEDDED and "=" not in a:
            goals.append(a.lower())
        elif MAKE_SHORT_VALUE.fullmatch(a) or (len(a) > 2 and any(o.startswith(a) for o in MAKE_LONG_VALUES)):
            i += 1
        elif not a.startswith("-") and "=" not in a:
            goals.append(a.lower())
    kinds = []
    if any("deploy" in g or re.search(r"(?<![a-z])destroy(?![a-z])", g) for g in goals):
        kinds.append("deploy")
    if any("publish" in g or re.search(r"(?<![a-z])(release|push|upload)(?![a-z])", g) for g in goals):
        kinds.append("publish")
    return kinds


def build_publishes(name, args):
    """Gradle tasks that publish (publish, :lib:publish, publishToMavenCentral) and Maven deploy goals.

    Publishing to the local repository (publishToMavenLocal) stays local; option values are not tasks.
    """
    tool = {"gradle": "gradle", "gradlew": "gradle", "mvn": "mvn", "mvnw": "mvn"}.get(name)
    if tool is None:
        return False
    tasks, i = [], 0
    while i < len(args):
        a = args[i]
        i += 2 if a in BUILD_VALUE_OPTIONS[tool] else 1
        if not a.startswith("-"):
            tasks.append(a.lower())
    if tool == "mvn":
        return bool(MAVEN_PUBLISH & set(tasks))
    names = [t.rsplit(":", 1)[-1] for t in tasks]
    return any("publish" in t and not t.endswith("tomavenlocal") for t in names)


def pub_publishes(lowered):
    """`publish` or `lish` as the subcommand of `pub`, behind its options: `pub add publish` is not."""
    if "pub" not in lowered:
        return False
    i = lowered.index("pub") + 1
    while i < len(lowered) and lowered[i].startswith("-"):
        i += 2 if lowered[i] in {"-c", "--directory"} else 1
    return lowered[i : i + 1] in (["publish"], ["lish"])


def prints_environment(words, name, args):
    """Commands that print environment variables, where tokens and passwords often live."""
    lowered = [a.lower() for a in args]
    return (
        name == "printenv"
        or (name in {"set", "export"} and lowered in ([], ["-p"]))
        or (not name and words and name_of(words[0]) == "env")
        or (
            name in {"get-childitem", "gci", "dir", "ls", "get-item", "gi"}
            and any(a.startswith("env:") for a in lowered)
        )
    )


# Domains each allowlisted service name stands for; a name with a dot is a domain itself.
SERVICE_DOMAINS = {
    "github": ["github.com", "githubusercontent.com", "githubassets.com"],
    "gitlab": ["gitlab.com"],
    "context7": ["context7.com"],
    "npm": ["npmjs.org", "npmjs.com"],
    "pypi": ["pypi.org", "pythonhosted.org"],
    "openrouter": ["openrouter.ai"],
}


def domains_for(allowlist):
    if isinstance(allowlist, dict):
        return allowlist
    return {name: SERVICE_DOMAINS.get(name, [name] if "." in name else []) for name in allowlist}


def service_of(text, allowlist):
    match = URL.search(text or "")
    host = match.group(1).lower().split(":")[0] if match else ""
    known = domains_for(allowlist)
    return next(
        (
            name
            for name, domains in known.items()
            if any(host == d or host.endswith("." + d) for d in domains)
        ),
        host or "unknown",
    )


class Lexer(shlex.shlex):
    """shlex takes # as a comment anywhere; bash only at the start of a word (state "a" is inside one).

    PowerShell also opens one after a closed string (`"ok"# note`), so `anywhere` gives the old reading.
    """

    anywhere = False
    commenters = property(
        lambda self: "#" if self.anywhere or self.state != "a" else "", lambda self, value: None
    )


def lex(line, anywhere=False):
    lexer = Lexer(line, posix=True, punctuation_chars=True)
    lexer.anywhere = anywhere
    lexer.whitespace_split = True
    lexer.escape = ""  # keep Windows paths such as C:\Users intact
    return list(lexer)


HEREDOC = re.compile(r"(?<!<)<<(-?)\s*(['\"]?)([A-Za-z_][\w-]*)\2")


def split_heredocs(command):
    """The command without heredoc bodies, and each body in order as (text, quoted).

    A body is input for its command, not shell code: `cat > notes.md <<'EOF'` writes text that
    may mention `git push` without pushing anything.
    """
    lines, kept, bodies, i = command.splitlines(), [], [], 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        i += 1
        for strip_tabs, quote, delimiter in HEREDOC.findall(line):
            body = []
            while i < len(lines) and (lines[i].lstrip("\t") if strip_tabs else lines[i]) != delimiter:
                body.append(lines[i])
                i += 1
            i += 1  # the delimiter line
            bodies.append(("\n".join(body), bool(quote)))
    return "\n".join(kept), bodies


def heredoc_requests(words, body, quoted, allowlist, depth, cwd):
    """A heredoc runs as code only when it feeds an interpreter or a shell; otherwise it is data."""
    name, _ = program([w for w in words if not w.startswith("<<")])
    if name in READABLE_INLINE:
        return inline_script(name, body)
    if name in SHELLS or name in INTERPRETERS:
        return analyze(body, allowlist, depth + 1, cwd)["requests"]
    if quoted:
        return []
    # Unquoted bodies still expand $(...) and backticks before the command reads them.
    _, embedded = split_embedded(body)
    return [r for code in embedded for r in analyze(code, allowlist, depth + 1, cwd)["requests"]]


# A continuation, a quoted string, a comment as bash reads it, an escape, or anything else.
JOIN_TOKENS = re.compile(
    r"""(?P<cut>[\\`]\r?\n)|(?P<quoted>"(?:\\[\s\S]|[^"\\])*"|'[^']*')|(?P<comment>(?<![^\s;&|()<>])#[^\n]*)"""
    r"""|\\.|[^\\`"'#]+|[\s\S]"""
)


def join_lines(text, continuation):
    """The text with continued lines joined; a `\\` that ends a comment continues nothing."""

    def join(match):
        if match["quoted"]:
            return continuation.sub(" ", match[0])
        return " " if match["cut"] and continuation.match(match.string, match.start()) else match[0]

    return JOIN_TOKENS.sub(join, text)


CONTINUATION = re.compile(r"(\\|`)\r?\n")
# Before the backticks are read, a backtick continues only after a space.
SPACED_CONTINUATION = re.compile(r"(?:\\|(?<=\s)`)\r?\n")


def logical_lines(command, anywhere=False):
    """Physical lines joined across continuations and open quotes."""
    command = join_lines(HARMLESS_REDIRECT.sub(" ", command), CONTINUATION)
    buffer, joined = "", 0
    for line in command.splitlines():
        buffer, joined = (f"{buffer}\n{line}", joined + 1) if buffer else (line, 0)
        try:
            lex(buffer, anywhere)
        except ValueError:
            if joined > 200:
                # Re-reading an ever longer open quote would outlast the hook timeout; treat it as unreadable.
                raise ValueError("quote left open for too long") from None
            continue
        yield buffer
        buffer = ""
    if buffer:
        raise ValueError("unterminated quote")


# `);` ends a command too, and the lexer glues the two: a space splits them, outside quotes and comments.
GLUED_SEPARATOR = re.compile(r"""("(?:\\[\s\S]|[^"\\])*"|'[^']*'|(?<!\S)#[^\n]*)|\)(?=[;&|])""")


def segments(command, anywhere=False):
    """[(words, operator after)] for each simple command; the last operator is "". None if unreadable."""
    out = []
    try:
        for line in logical_lines(command, anywhere):
            words = []
            for token in lex(GLUED_SEPARATOR.sub(lambda m: m[1] or ") ", line), anywhere):
                if token in SEPARATORS:
                    out.append((words, token))
                    words = []
                else:
                    words.append(token)
            out.append((words, ";"))
    except ValueError:
        return None
    out = [(w, op) for w, op in out if w]
    if out:
        out[-1] = (out[-1][0], "")
    return out


def glue_hash(text):
    """`_` before a # glued to `)` or to an escaped separator: it is inside a word, not a comment."""
    return re.sub(r"(?<=\))#|(?<=\\[ ;&|()<>])#", "_#", text)


def readings(command):
    """The bash reading of the command and, when `#` makes the old reading differ, that one too (None: unreadable)."""
    first = segments(command)
    if "#" not in command:
        return [first]
    second = segments(command, True)
    return [first] if second == first else [first, second]


EMBEDDED = "__aifw_embedded__"
BLOCK = "__aifw_block__"


def split_embedded(command):
    """Command text with embedded code replaced by a placeholder, plus each embedded body."""
    out, bodies, quote, i, glued = [], [], None, 0, False
    while i < len(command):
        c = command[i]
        after = glued  # the last thing written was a placeholder
        glued = False
        if quote == "'":
            quote = None if c == "'" else quote
            out.append(c)
            i += 1
            continue
        if c in "'\"" and quote in (None, c):
            quote = None if quote == c else c
            out.append(c)
            i += 1
            continue
        if c == "`":
            end = command.find("`", i + 1)
            if end < 0:
                raise ValueError("unterminated backtick")
            bodies.append(command[i + 1 : end])
            out.append(f" {EMBEDDED} ")
            glued = True
            i = end + 1
            continue
        process = command.startswith(("$(", "<(", ">("), i) and not command.startswith("$((", i)
        block = c == "{" and quote is None and (i == 0 or command[i - 1] not in "$@")
        if process or block:
            opener, close = ("(", ")") if process else ("{", "}")
            start = i + (2 if process else 1)
            depth, j = 1, start
            while j < len(command) and depth:
                depth += {opener: 1, close: -1}.get(command[j], 0)
                j += 1
            if depth:
                raise ValueError("unbalanced embedded code")
            body = command[start : j - 1]
            if process or any(ch.isspace() for ch in body.strip()) or ";" in body:
                bodies.append(body)  # brace expansion such as {a,b} is not code
                out.append(f" {EMBEDDED if process else BLOCK} ")
                glued = True
            else:
                out.append(command[i:j])
            i = j
            continue
        # A # glued to a substitution, `))` or an escaped separator is inside a word, not a comment.
        escaped = i > 1 and command[i - 1] in " ;&|()<>" and command[i - 2] == "\\"
        if c == "#" and quote is None and (after or command[i - 2 : i] == "))" or escaped):
            out.append("_")
        out.append(c)
        i += 1
    return "".join(out), bodies


def name_of(word):
    name = re.split(r"[\\/]", word)[-1].lower()
    name = re.sub(r"\.(exe|cmd|bat|ps1|com)$", "", name)
    return re.sub(r"^(python3?)\.\d+$", r"\1", name)  # python3.12 is python3


def module_flag(words, i):
    """Index of the `-m` of a Python call, behind flags that take no value; 0 when there is none."""
    j = i + 1
    while words[j : j + 1] and words[j] in {"-u", "-B", "-O", "-I", "-E"}:
        j += 1
    return j if words[j : j + 1] == ["-m"] else 0


def program_at(words):
    """Index of the word naming the program, after assignments and wrappers such as sudo, uv run and python -m."""
    i = 0
    while i < len(words):
        name = name_of(words[i])
        if ASSIGNMENT.match(words[i]):
            i += 1
        elif name == "command" and {"-v", "-V"} & set(words[i + 1 : i + 2]):
            return i  # `command -v X` only says where X is
        elif name in WRAPPERS or (name == "uv" and words[i + 1 : i + 2] == ["run"]):
            i += 2 if name == "uv" else 1
            values, positionals = WRAPPER_VALUES.get(name, set()), WRAPPER_POSITIONALS.get(name, 0)
            while i < len(words) and (words[i].startswith("-") or positionals):
                if not words[i].startswith("-"):
                    positionals -= 1
                i += 2 if words[i] in values else 1
        elif name in PYTHONS and (at := module_flag(words, i)) and at + 1 < len(words):
            return at + 1
        else:
            return i
    return i


def env_splits(words):
    """`env -S "cmd args"` splits one word into a command the reader sees as a single program name."""
    head = words[: program_at(words)]
    return any(name_of(w) == "env" for w in head) and any(
        w == "-S" or w.startswith("--split-string") for w in head
    )


def program(words):
    """(name, args) of the program the words run; python -m X runs X."""
    i = program_at(words)
    return (name_of(words[i]), words[i + 1 :]) if i < len(words) else ("", [])


# Words that open a command position without being the program: `if x; then gh ...`, `! gh ...`.
LEADERS = {"if", "then", "do", "else", "elif", "while", "until", "!", "{", "("}


def simple_commands(command):
    """[(name, args)] of every simple command, inside `$(...)`, backticks and `{ ...; }` too; heredoc
    bodies and quoted text are no commands. None when the text is unreadable."""
    # Continuations are joined before the backticks are read.
    joined = join_lines(split_heredocs(command)[0], SPACED_CONTINUATION)
    # An escaped backtick is a literal one, never the start of a substitution.
    joined = re.sub(r"\\([\s\S])", lambda m: "_" if m[1] == "`" else m[0], joined)
    try:
        text, bodies = split_embedded(joined)
    except ValueError:
        return None
    reads = readings(text)
    if None in reads:
        return None
    found = []
    for words, _ in (part for read in reads for part in read):
        while words and words[0] in LEADERS:
            words = words[1:]
        if words:
            found.append(program(words))
    for body in bodies:
        inner = simple_commands(body)
        if inner is None:
            return None
        found += inner
    return found


def git_requests(args):
    i, configured = 0, False
    while i < len(args) and args[i].startswith("-"):
        configured = configured or args[i] in {"-c", "--config-env"} or args[i].startswith("--config-env=")
        i += 2 if args[i] in GIT_VALUE_OPTIONS else 1
    sub, rest = (args[i], args[i + 1 :]) if i < len(args) else ("", [])
    destructive = (
        (sub == "reset" and "--hard" in rest)
        or (
            sub == "clean"
            and any(
                a == "--force" or (a.startswith("-") and not a.startswith("--") and "f" in a) for a in rest
            )
        )
        or (sub == "branch" and any(a in {"-D", "--force"} for a in rest))
        or (sub in {"checkout", "restore"} and ("--" in rest or sub == "restore") and "--staged" not in rest)
        or (sub == "stash" and rest[:1] in (["drop"], ["clear"]))
    )
    if sub == "push":
        lease = [a for a in rest if a.split("=", 1)[0] == "--force-with-lease"]
        force = any(
            a.startswith(("--force", "+", ":"))
            or a in {"--mirror", "--delete", "--prune"}
            or (a.startswith("-") and not a.startswith("--") and set(a[1:]) & {"f", "d"})  # -fu, -df
            for a in rest
            if a not in lease and a != "--force-if-includes"
        )
        targets, flags, j = [], [], 0
        while j < len(rest):
            if rest[j] in {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}:
                j += 2
                continue
            (flags if rest[j].startswith("-") else targets).append(rest[j])
            j += 1
        # The hook checks where it lands: a work branch runs on its own, the default branch is denied (ADR-0037).
        push = request("git-remote", push=dict(targets=targets, flags=flags, folder=git_folder(args[:i])))
        if configured:  # -c remote.origin.push=HEAD:main and friends redirect the push
            push["protected"] = True
        if force or lease:  # a lease alone is judged by where it lands, under `remoteMutation: branches`
            extra = request("filesystem-write", destructive=True, guarded=True, lease=not force)
            return [push, extra]
        return [push]
    if sub == "send-pack":  # a push by its plumbing name
        return [request("git-remote", protected=True)]
    if sub == "clone":
        return [request("install")]
    if sub in COMMITS:
        return [request("commit")]
    if destructive:
        return [request("filesystem-write", destructive=True)]
    if sub == "rm" and "--cached" not in rest:  # --cached only untracks, the file stays
        gone = [a for a in rest if not a.startswith("-")]
        return [request("filesystem-write", destructive=True, deletes=gone)]
    # A bare `git stash` saves and reverts the working tree; the other bare listings only list.
    changes = GIT_CHANGES.get(sub, set()) & {a.split("=", 1)[0] for a in rest}
    listing = sub in GIT_LISTING and not changes and (rest[0] in GIT_LISTING[sub] if rest else sub != "stash")
    # `git reflog expire` and `delete` drop history; plain `git reflog` reads it.
    reads = sub in GIT_READ and not (sub == "reflog" and rest[:1] in (["expire"], ["delete"]))
    if reads or listing:
        return [request("read-only")]
    # Unknown subcommands include aliases, which can expand to anything (git p -> git push).
    return [request("git-local" if sub in GIT_LOCAL else "opaque")]


# curl options that take a value (`curl --help all`); `-h` is left out, it only prints help.
CURL_VALUED = set("EKCbcdDFPHmoxUQreXYyzTuAwt")
GH_API_VALUED = set("fFHqtpXx")


def short_options(args, valued):
    """([(letter, value)], indices of the words used) of the short options, also grouped (`-sXPOST`).

    A letter that takes no value comes with "". Long options and plain words are skipped; the value
    of a long option such as `--header X` is read as a word, which is enough to find a method or a body.
    shortcut: curl's `--` and `-K file` stay unread, upgrade if a config file has to be followed.
    """
    found, used, i = [], set(), 0
    while i < len(args):
        word = args[i]
        i += 1
        if len(word) < 2 or word[0] != "-" or word[1] == "-":
            continue
        used.add(i - 1)
        for n, letter in enumerate(word[1:], 1):
            if letter not in valued:
                found.append((letter, ""))
                continue
            value = word[n + 1 :]
            if not value and i < len(args):
                value, i = args[i], i + 1
                used.add(i - 1)
            found.append((letter, value))
            break
    return found, used


VARIABLE_HOST = re.compile(
    r"(?:--url=|-uri:)?(?:https?://)?[^/\s]*(?:\$|%\w+%|__aifw_embedded__)[^/\s]*(/repos/[^/\s]+/[^/\s]+.*)",
    re.IGNORECASE,
)


def http_request(name, args, allowlist):
    lowered = [a.lower() for a in args]
    words = {"--request", "-method", "--method", "-X"} | ({"-x"} if name != "curl" else set())
    sends = any(a in {"-d", "-F", "-T"} for a in args)
    # Every method given counts: a GET in one form must not hide a POST in another.
    methods = {
        args[i + 1].upper() for i, a in enumerate(args[:-1]) if a in words or a.lower() in words - {"-X"}
    }
    methods |= {a[2:].upper() for a in args if a.startswith("-X") and len(a) > 2}
    glued = ("--request=", "--method=", "-method:")  # `--request=POST`, PowerShell `-Method:Post`
    methods |= {a.split("=", 1)[-1].split(":", 1)[-1].upper() for a in lowered if a.startswith(glued)}
    if name == "curl":  # grouped (-sXPOST) or stuck (-dx) short options; -x is a proxy there
        shorts, _ = short_options(args, CURL_VALUED)
        methods |= {v.upper() for letter, v in shorts if letter == "X"}
        sends = sends or any(letter in "dFT" for letter, _ in shorts)
    write = (
        sends
        or bool(methods & {"POST", "PUT", "PATCH", "DELETE"})
        or any(
            a.startswith(("--data", "--form", "--upload-file", "--json", "--post-", "--body-")) for a in args
        )
    )
    kind = "external-write" if write else "external-read"
    url = next(
        (
            a
            for a in args
            if re.match(r"https?://([^/@\s]+@)?(api|uploads)\.github\.com(:\d+)?/", a, re.IGNORECASE)
        ),
        None,
    )
    if write and url:
        return github_write(re.sub(r"^https?://[^/]+", "", url))
    held = next(filter(None, map(VARIABLE_HOST.match, destinations(name, args))), None)
    if write and held:  # `https://$H/repos/o/r`: the path says it is the GitHub API
        return github_write(held[1])
    local = write and local_only(name, args)
    return [request(kind, service=service_of(" ".join(args), allowlist), local=local)]


LOCAL_URL = re.compile(r"(https?://)?(localhost|127\.0\.0\.1)(:\d+)?([/?#]\S*)?", re.IGNORECASE)
# The only options a localhost request may carry; anything else (a proxy, --resolve, -L, -K) leaves this machine.
CURL_LOCAL_FLAGS = {
    "--silent",
    "--show-error",
    "--fail",
    "--fail-with-body",
    "--include",
    "--verbose",
    "--insecure",
}
CURL_LOCAL_VALUED = {
    "--request", "--header", "--data", "--data-raw", "--data-binary", "--data-urlencode", "--json", "--form",
    "--max-time", "--connect-timeout", "--write-out", "--user-agent", "--cookie", "--user", "--output",
}  # fmt: skip
CURL_SHORT_FLAGS, CURL_SHORT_VALUED = set("sSivkfg"), set("XHdFmwAbuo")
WEB_CMDLET_VALUED = {"-method", "-uri", "-body", "-contenttype", "-timeoutsec"}


def local_only(name, args):
    """True when every destination of a curl or PowerShell web request is this machine."""
    curl = name == "curl"
    if not curl and name not in {"invoke-webrequest", "invoke-restmethod", "iwr", "irm"}:
        return False
    urls, i, redirected = [], 0, False
    while i < len(args):
        word = args[i]
        i += 1
        if word and set(word) <= set("<>&|"):
            if "://" in "".join(args[i : i + 1]):
                return False  # a quoted ">" is a word, and what follows it a destination
            i, redirected = i + 1, True  # a redirect and its target have their own rule
            continue
        if word.isdigit() and args[i : i + 1] and args[i].startswith(">"):
            continue  # the 2 of `2> err.txt`
        if redirected:
            return False  # only redirects may follow a redirect
        if not word.startswith("-"):
            urls.append(word)
            continue
        option, value = word, None
        if not curl:  # `-Method:Post` and `-Uri:http://...` glue the value
            option, glued, rest = word.partition(":")
            option, value = option.lower(), rest if glued else None
        if curl and not word.startswith("--"):  # grouped (-sS) or stuck (-XPOST) short options
            rest = word[1:].lstrip("".join(CURL_SHORT_FLAGS))
            if not rest:
                continue
            if rest[0] not in CURL_SHORT_VALUED:
                return False
            option, value = "-" + rest[0], rest[1:] or None
        elif option in (CURL_LOCAL_FLAGS if curl else {"-usebasicparsing"}):
            continue
        elif option not in (CURL_LOCAL_VALUED if curl else WEB_CMDLET_VALUED):
            return False
        if value is None:
            value, i = (args[i] if i < len(args) else ""), i + 1
        if option == "-uri":
            urls.append(value)
        if option in {"-o", "--output"} and value.lower() not in {"/dev/null", "nul"}:
            return False
    return bool(urls) and all(LOCAL_URL.fullmatch(url) for url in urls)


# The GitHub API writes that stay discussion: pull requests, issues, reviews and comments.
GITHUB_DISCUSSION = re.compile(
    r"^/?repos/[^/]+/[^/]+/(pulls|issues)(/\d+(/(comments|reviews(/\d+/events)?|requested_reviewers|labels))?)?/?"
    r"([?#].*)?$|^/?repos/[^/]+/[^/]+/(pulls|issues)/comments/\d+/?$",
    re.IGNORECASE,
)


def github_write(path):
    """A GitHub API write: discussion is an external write; anything else can also reach the default branch."""
    if GITHUB_DISCUSSION.match(path):
        return [request("external-write", service="github", discussion=True)]
    return [
        request("external-write", service="github"),
        request("git-remote", service="github", protected=True),
    ]


GRAPHQL_QUERY = re.compile(r"(?:-\w*[fF]=?|--(?:raw-)?field=)?query=(.*)", re.DOTALL)


def graphql_visible(query):
    """True when nothing but `query`/`fragment` words, names and {...} or (...) blocks make up the text."""
    query = re.sub(r'"(?:\\.|[^"\\])*"|#[^\n]*', "", query)
    if "{" not in query:
        return False
    before = None
    while before != query:
        before, query = query, re.sub(r"\{[^{}]*\}|\([^()]*\)", "", query)
    return EMBEDDED not in query and bool(re.fullmatch(r"\s*((query|fragment)\b[\w\s@,]*)?", query))


def gh_api(args):
    lowered = [a.lower() for a in args]
    shorts, _ = short_options(args[1:], GH_API_VALUED)
    # Exact forms, which the hook always read, and short groups (-iXGET); every method given counts.
    exact = {args[i + 1].upper() for i, a in enumerate(lowered[:-1]) if a in {"-x", "--method"}}
    exact |= {a.split("=", 1)[1].upper() for a in lowered if a.startswith("--method=")}
    exact |= {a[2:].upper() for a in args if a.startswith("-X") and len(a) > 2}
    grouped = {v.upper() for letter, v in shorts if letter in "Xx"}
    fields = any(a in {"-f", "-F", "--field", "--raw-field", "--input"} for a in args) or any(
        a.startswith(("--field=", "--raw-field=", "--input=")) for a in lowered
    )
    fields = fields or any(letter in "fF" for letter, _ in shorts)
    valued = {"-q", "--jq", "-t", "--template", "-H", "--header", "-p", "--preview", "--hostname", "--cache"}
    valued |= {"-x", "-X", "--method", "-f", "-F", "--field", "--raw-field", "--input"}
    path, i = "", 1
    while i < len(args):
        if args[i] in valued:
            i += 2
            continue
        if not args[i].startswith("-"):
            path = re.sub(r"^https?://[^/]+", "", args[i])
            break
        i += 1
    if path.strip("/").lower() == "graphql":
        # A query reads; a mutation writes and can reach anything (merge, refs). The hook must see the text:
        # a file, $(...) or $VAR could hold a mutation, so anything not fully written out counts as a write.
        queries = []
        for i, a in enumerate(args):
            if m := GRAPHQL_QUERY.fullmatch(a):
                query = m[1]  # the reader splits a word at an escaped quote followed by a space
                for more in args[i + 1 :]:
                    if query.count("{") <= query.count("}"):
                        break
                    query += " " + more
                queries.append(query)
        mutation = any("mutation" in a or a.split("=", 1)[0] == "--input" for a in lowered)
        if queries and not mutation and all(graphql_visible(q) for q in queries):
            return [request("external-read", service="github")]
        return github_write(path)
    # gh api posts when given fields, unless an exact GET says otherwise; a grouped GET alone does not.
    writes = bool((exact | grouped) - {"GET", "HEAD", ""}) or (fields and not exact & {"GET", "HEAD"})
    if not writes:
        return [request("external-read", service="github")]
    return github_write(path)


# gh commands the hook knows to read; anything else of gh counts as an account change, aliases and extensions included (ADR-0082).
GH_READ_TOP = {"search", "status", "browse", "co", "completion", "help", "version", "licenses"}
GH_READ_SUB = {
    "list", "ls", "view", "watch", "get", "check", "verify", "search", "download", "trusted-root", "logs",
    "preview", "field-list", "item-list", "status",
}  # fmt: skip
GH_GROUPS = {
    "gist", "secret", "variable", "run", "cache", "label", "ssh-key", "gpg-key", "ruleset", "project",
    "codespace", "extension", "alias", "config", "org", "attestation", "agent-task", "skill", "discussion",
    "preview",
}  # fmt: skip
GH_GROUP_ALIASES = {
    "ext": "extension", "extensions": "extension", "skills": "skill", "cs": "codespace", "agent": "agent-task",
    "agents": "agent-task", "agent-tasks": "agent-task", "at": "attestation", "rs": "ruleset",
}  # fmt: skip


# gh forbids aliases and extensions from shadowing these, except `co`, a default alias that can be redefined.
GH_KNOWN = GH_READ_TOP | GH_GROUPS | {"api", "auth", "pr", "release", "repo", "workflow", "issue", "copilot"}
GH_KNOWN |= {
    "accessibility",
    "actions",
    "environment",
    "exit-codes",
    "formatting",
    "mintty",
    "reference",
    "telemetry",
}


def without_repo(args):
    """The words without `-R X`, `-RX`, `--repo X` and `--repo=X` (`-r` is another option)."""
    out, i = [], 0
    while i < len(args):
        word = args[i]
        if word in {"-R", "--repo"}:
            i += 1  # the value is the next word
        elif not (word.startswith("--repo=") or (word.startswith("-R") and len(word) > 2)):
            out.append(word)
        i += 1
    return out


def gh_requests(args):
    raw, args = args, without_repo(args)
    lowered = [a.lower() for a in args]
    if (
        not args
        or lowered[0] == "--version"
        or (lowered[-1] == "--help" or args[-1] == "-h")
        and all(re.fullmatch(r"[a-z][a-z0-9-]*", a) for a in raw[:-1])
        and (len(args) == 1 or GH_GROUP_ALIASES.get(args[0], args[0]) in GH_KNOWN)
    ):  # only plain names before the help flag: an option, even one hidden in $(...) or {-t,}, may take it
        return [request("read-only")]
    group = GH_GROUP_ALIASES.get(lowered[0], lowered[0])
    sub = lowered[1] if len(lowered) > 1 else ""
    if group == "api":
        return gh_api(raw if raw[:1] == ["api"] else args)  # api has no -R: `-R -X` would hide the method
    if len(args) == 1 and (group in GH_GROUPS - {"preview"} or group == "auth"):
        return [request("read-only")]  # a bare group only prints its help
    if group == "repo" and sub == "clone":
        return [request("install")]
    if group == "auth" and sub in {"token", "status"}:
        shorts, _ = short_options(args[2:], set("h"))
        shows = (
            sub == "token"
            or any(a.startswith("--show-token") for a in lowered)
            or any(letter == "t" for letter, _ in shorts)
        )
        return [request("secret-read" if shows else "read-only")]
    if group == "config" and sub == "get" and any("token" in a for a in lowered[2:]):
        return [request("secret-read")]  # `gh config get oauth_token` prints the token
    if group in {"pr", "release", "repo", "workflow", "issue"}:
        if len(lowered) < 2:
            return [request("read-only")]
        read = sub in {"list", "view", "status", "checks", "diff", "download", "checkout"}
        # Opening and discussing pull requests and issues is how branch work reaches the person.
        branch_work = group in {"pr", "issue"}
        discuss = branch_work and sub in {"create", "edit", "comment", "review", "ready", "close", "reopen"}
        if read:
            return [
                request(
                    "external-read",
                    service="github",
                    discussion=branch_work,
                )
            ]
        deletes_branch = any(re.fullmatch(r"-[a-z]*d[a-z]*|--delete-branch(=.*)?", a) for a in lowered[2:])
        if (group, sub) == ("pr", "close") and deletes_branch:
            return github_write("")
        if discuss:
            return [request("external-write", service="github", discussion=True)]
        if group == "release" and sub.startswith("delete"):  # what was published goes away
            return github_write("")
        if group == "release":  # create, upload and edit change what users download
            return [request("publish", service="github")]
        # merging, repository and workflow changes reach the default branch or settings
        return [request("git-remote", service="github", protected=True)]
    if group == "discussion" and sub == "comment" and any(a.startswith("--delete") for a in lowered):
        return github_write("")  # deleting a comment is denied, like the other deletions
    if group in GH_READ_TOP or (group in GH_GROUPS and sub in GH_READ_SUB):
        return [request("read-only")]
    if group == "gist" and sub in {"create", "new", "edit"}:  # a gist is published code
        return [request("external-write", service="github"), request("publish", service="github")]
    if (group, sub) in {("gist", "clone"), ("extension", "install"), ("extension", "upgrade")} or (
        group == "skill" and sub in {"install", "update"}
    ):
        return [request("install")]
    if (group, sub) in {("run", "rerun"), ("run", "cancel"), ("label", "create"), ("label", "edit")} or (
        group == "discussion" and sub in {"create", "comment", "edit"}
    ):
        return [request("external-write", service="github")]
    return github_write("")


DELETERS = {"rm", "unlink", "del", "erase", "rmdir", "rd", "remove-item", "ri"}
CMD_SWITCHES = {"/s", "/q", "/f", "/a", "/p"}


FIND_FILTERS = {"-name", "-iname", "-path", "-ipath", "-regex", "-iregex", "-wholename", "-iwholename"}


def delete_targets(name, args):
    """What a file deletion removes whole, None when it deletes no file.

    The hook only objects when one of them holds the project; a `find` with a name or path filter removes
    part of its starting points, so none of them is removed whole.
    """
    lowered = [a.lower() for a in args]
    if name in DELETERS:
        return [a for a in args if not a.startswith("-") and a.lower() not in CMD_SWITCHES]
    if name == "find" and "-delete" in lowered:
        end = next((i for i, a in enumerate(args) if a[:1] in "-(!"), len(args))
        starts, rest = args[:end] or ["."], args[end:]  # no starting point is the current folder
        return [] if any(a.lower() in FIND_FILTERS for a in rest) else starts
    return None


def deletion(name, args):
    """Disk-level destruction, which is denied."""
    return name in {"shred", "mkfs", "format", "dd"} or name.startswith("mkfs.")


def edits_files(name, args):
    """sed and awk only read, unless sed edits in place (-i, -Ei, --in-place) or an awk program
    edits in place, writes to a file or runs a command.

    shortcut: sed's w and e commands and `cmd | getline` stay reads; upgrade if a script file needs reading.
    """
    if name == "sed":
        return any(a.startswith("--in-place") or (re.match(r"-[^-]", a) and "i" in a) for a in args)
    if name in {"awk", "gawk"}:
        text = " ".join(args)
        return bool(AWK_INPLACE.search(text) or AWK_WRITES.search(text))
    return False


def deploy(name, args):
    lowered = [a.lower() for a in args]
    if name in {"vercel", "netlify"}:
        if name == "vercel" or "deploy" in lowered:
            valued = {"--scope", "-s", "--token", "-t", "--cwd", "--team"}
            words = [a for p, a in zip(["", *lowered], lowered) if not a.startswith("-") and p not in valued]
            production = (
                "--prod" in lowered
                or "--target=production" in lowered
                or ("--target", "production") in zip(lowered, lowered[1:])
                or (
                    name == "vercel" and words[:1] in (["promote"], ["rollback"]) and words[1:2] != ["status"]
                )
                or (name == "netlify" and "-p" in lowered)
            )
            return "production" if production else "preview"
    if name in {"firebase", "fly", "flyctl"} and "deploy" in lowered:
        return "production"
    if name in {"terraform", "tofu"} and lowered[:1] in (["apply"], ["destroy"]):
        return "production"
    if name == "kubectl" and lowered[:1] in (["apply"], ["delete"], ["replace"], ["rollout"]):
        return "production"
    if name == "helm" and lowered[:1] in (["install"], ["upgrade"], ["uninstall"], ["rollback"]):
        return "production"
    if name == "gcloud" and "deploy" in lowered:
        return "production"
    if name in DEPLOYS:
        return changes_production(name, lowered)
    return None


# What changes production, read from the positional words and the options in REMOTE_OPTIONS, and the
# options that keep the call local or simulated. Reads never match.
DEPLOYS = {
    "wrangler": (
        r"^(publish|rollback|delete)\b|^(pages |versions )?(rollback|secret (put|delete|bulk))\b"
        r"|^pages (project|deployment) delete\b|^deployments rollback\b|^d1 (execute|migrations apply)\b.* --remote"
        r"|^(d1|queues|r2 bucket|kv[ :]namespace) delete\b|^(r2 object|kv[ :]key|kv bulk) (put|delete)\b.* --remote",
        {"--dry-run", "--local"},
    ),
    "railway": (r"^(up|deploy|redeploy|down|delete)\b", set()),
    "supabase": (
        r"^(db push|config push|functions (deploy|delete)|secrets (set|unset)|projects delete)\b"
        r"|^(db reset|migration up)\b.* --(linked|db-url)",
        {"--local", "--dry-run"},
    ),
    "prisma": (r"^migrate deploy\b", set()),
    "aws": (
        r"^s3 (rm|rb)\b|^s3 (sync|cp) (\S+ )+s3://|^s3 mv (\S+ )*s3://"
        r"|^(?!s3 )\S+ (deploy|execute-change-set|create-(stack|deployment|invalidation)"
        r"|(delete|terminate|remove|deregister|destroy|put)(-\S+)?|update(-(?!kubeconfig)\S+)?)( |$)",
        {"--dryrun", "--dry-run"},
    ),
    "az": (
        r"^(?!(config|extension|bicep|account|cache|repos|boards|devops|pipelines)\b)(\S+ )*?"
        r"(deploy|delete|delete-batch|create|update|up|upload|upload-batch|sync|purge|swap|stop|restart)( |$)",
        set(),
    ),
    "heroku": (
        r"^(?!local\b)([\w-]+:)*(destroy|set|unset|reset|rollback|release|promote|scale|restart|stop|deploy|delete"
        r"|remove|add|create|upgrade|push|copy|run)(:\S+)?( |$)",
        set(),
    ),
    "eas": (r"^(submit|update|deploy)( |$)|^(update|channel):(delete|edit|republish)|--auto-submit", set()),
    "pulumi": (r"^(up|update|destroy)\b", set()),
    "cdk": (r"^(deploy|destroy)\b", set()),
    "serverless": (r"^(deploy(?! list)|remove|rollback)\b", {"--nodeploy"}),
}
REMOTE_OPTIONS = {"--remote", "--linked", "--db-url", "--auto-submit"}
# Options whose next word is a value, so it is not read as the subcommand.
DEPLOY_VALUE_OPTIONS = {
    "-a", "--app", "-c", "--config", "-e", "--env", "--profile", "--region", "--output", "--endpoint-url",
    "--query", "--subscription", "--workdir", "--schema", "--cwd", "--stage", "--stack", "-s",
    "--acl", "--exclude", "--include", "--content-type", "--content-encoding", "--content-disposition",
    "--content-language", "--cache-control", "--expires", "--metadata", "--metadata-directive",
    "--storage-class", "--sse-kms-key-id", "--grants", "--website-redirect", "--expected-size",
    "--color", "--source-region", "--page-size", "--cli-read-timeout", "--cli-connect-timeout", "--ca-bundle",
}  # fmt: skip


def changes_production(name, lowered):
    pattern, local = DEPLOYS[name]
    own = lowered[: lowered.index("--")] if "--" in lowered else lowered  # the rest is for another program
    pairs = list(zip(own, [*own[1:], ""]))
    if name == "wrangler" and "deploy" in lowered:  # also behind options the table does not know
        dry = [(a, value) for a, value in pairs if a.split("=")[0] in {"--dry-run", "--no-dry-run"}]
        simulated = all(a in {"--dry-run", "--dry-run=true"} and value != "false" for a, value in dry)
        return None if dry and simulated and "pages" not in own else "production"
    if any(a in {"--help", "-h"} or a.removesuffix("=true") in local and v != "false" for a, v in pairs):
        return None
    for option, value in pairs:
        if option.startswith("--endpoint-url") and LOCAL_URL.fullmatch(option.partition("=")[2] or value):
            return None
    words, remote, i = [], [], 0
    while i < len(lowered):
        word = lowered[i]
        takes = word in DEPLOY_VALUE_OPTIONS
        payer = word == "--request-payer" and lowered[i + 1 : i + 2] == ["requester"]
        i += 2 if takes or payer else 1
        if word.startswith("-") and word != "-":  # `-` is stdin, a source
            option = word.split("=", 1)[0]
            remote += [option] if option in REMOTE_OPTIONS else []
            if name == "az" and words:
                break  # the command path of az ends at its first option
        else:
            words.append(word.replace(" ", "_"))  # a quoted value is one word, not a subcommand
    return "production" if re.search(pattern, " ".join(words + remote)) else None


SSH_VALUE_OPTIONS = set("BbcDEeFIiJLlmOopQRSWwP")
# scp -p and sftp -p preserve times and take no value; rsync has its own short options.
SCP_VALUE_OPTIONS = set("cDFiJloPS")
SFTP_VALUE_OPTIONS = set("BbcDFiJloPRSsX")
RSYNC_VALUE_OPTIONS = set("efTBM")
RSYNC_LONG_VALUES = {
    "--exclude", "--include", "--chown", "--rsh", "--filter", "--temp-dir", "--partial-dir",
    "--exclude-from", "--files-from",
}  # fmt: skip


def remote_operands(name, args):
    """Non-option words of an ssh, scp, sftp or rsync command, skipping option values (also grouped: -vl x)."""
    values = {"scp": SCP_VALUE_OPTIONS, "sftp": SFTP_VALUE_OPTIONS, "rsync": RSYNC_VALUE_OPTIONS}.get(
        name, SSH_VALUE_OPTIONS
    )
    words, i = [], 0
    while i < len(args):
        word = args[i]
        i += 1
        if not word.startswith("-") or word == "-":
            words.append(word)
        elif word.startswith("--"):
            i += name == "rsync" and word in RSYNC_LONG_VALUES  # --exclude x, but --exclude=x is one word
        else:
            for n, char in enumerate(word[1:], 1):
                if char in values:
                    i += 0 if word[n + 1 :] else 1  # the value is the rest of the word, or the next word
                    break
    return words


def remote_host(word):
    """Host of an operand written host:path, user@host:path or ssh://user@host:port/, else None (a local path)."""
    word = re.sub(r"^ssh://", "", word)
    match = None if re.match(r"[A-Za-z]:[\\/]", word) else re.match(r"(?:[^@/:]+@)?([^@/:]+)(?::|/|$)", word)
    return match.group(1).lower() if match else None


RSYNC_WRITERS = (  # options that write a local file besides the destination (rsync accepts unique prefixes)
    "--remove-source-files", "--remove-sent-files", "--log-file", "--write-batch", "--only-write-batch",
    "--write-devices",
)  # fmt: skip


def writes_locally(name, args, piped):
    """ssh, sftp or rsync options that write or run something local beyond the host: they count as `remote-host`."""
    shorts = [a[1:] for a in args if a.startswith("-") and not a.startswith("--")]
    longs = [a.split("=", 1)[0] for a in args if a.startswith("--")]
    if name == "rsync":
        return any(len(o) >= 5 and w.startswith(o) for o in longs for w in RSYNC_WRITERS)
    if name == "sftp":  # it only acts on commands from -b, a pipe or a heredoc, and `get` writes the tree
        return True
    return name == "ssh" and any("E" in s for s in shorts)  # -E writes a log file


def rsync_deletes(name, args):
    """What an rsync may delete on this machine: the destination with --delete, the sources it removes."""
    dry = "--dry-run" in args or any(re.fullmatch(r"-[A-Za-z]*n[A-Za-z]*", a) for a in args)
    if name != "rsync" or dry:
        return []
    words = remote_operands(name, args)
    deletes = any(a.startswith("--del") and a != "--delay-updates" for a in args)
    gone = words[-1:] if deletes else []
    if any(a.startswith("--remove-s") for a in args):
        gone = gone + words[:-1]
    return [w for w in gone if ":" not in w or remote_host(w) is None]


def remote_service(name, args, allowlist, piped=False):
    """The allowlisted service a remote shell command goes to (matched by bare host name), else remote-host."""
    if writes_locally(name, args, piped):
        return "remote-host"
    operands = remote_operands(name, args)
    known = {n.lower() for n in allowlist}
    if name in {"ssh", "sftp"}:
        host = remote_host(operands[0]) if operands else None
        return host if host in known else "remote-host"
    hosts = [remote_host(w) if ":" in w else None for w in operands]
    # a local destination (the last operand) writes the project tree: it counts as `remote-host`
    if not hosts or hosts[-1] is None or not all(h in known for h in hosts if h):
        return "remote-host"
    return hosts[-1]


def ruff_reads(name, lowered):
    """ruff check without --fix, ruff format with --check or --diff: they only read."""
    if name != "ruff" or not lowered:
        return False
    shorts = [a[1:] for a in lowered if a.startswith("-") and not a.startswith("--")]
    # -o, -w and -c may sit in a group (-qo f): a short group holding one of them writes or reconfigures
    configured = any(a.startswith("--config") for a in lowered) or any("c" in s for s in shorts)
    if lowered[0] == "check":
        writes = ("--unsafe-fixes", "--add-noqa", "--output-file", "--watch")
        return (
            not configured
            and not any(set("ow") & set(s) for s in shorts)
            and not any(a.split("=", 1)[0] in writes or a.startswith("--fix") for a in lowered)
        )
    return lowered[0] == "format" and not configured and bool({"--check", "--diff"} & set(lowered))


def is_test(words):
    """The command itself runs a test runner or `aifw validate`; an argument that merely names one does not."""
    name, args = program(words)
    lowered = [a.lower() for a in args]
    if name == "aifw":
        return lowered[:1] == ["validate"]
    if name not in TEST_RUNNERS:
        return False
    first = TEST_RUNNERS[name]
    return first is None or lowered[:1] == [first] or lowered[:2] in (["run", "test"], ["run", first])


# What the session log counts as a test run (ADR-0089), beyond is_test, which also decides permissions.
# The value is the first argument that makes the call a test run, if one is needed.
LOG_RUNNERS = {
    "unittest": None, "vitest": None, "jest": None, "mocha": None, "tox": None, "nox": None,
    "playwright": "test", "bun": "test", "deno": "test", "make": "test", "gmake": "test",
    "mingw32-make": "test",
}  # fmt: skip
NPX_RUNNERS = {"vitest", "jest", "mocha", "playwright"}
# help, version or a listing of the tests
NOT_A_RUN = {
    "--help", "-h", "--version", "-V", "--collect-only", "--co", "--fixtures", "--markers", "--list",
    "--list-tests", "--listTests", "--showconfig", "--showConfig", "--list-sessions",
}  # fmt: skip
# The same, for options that mean something else elsewhere: -v is only "verbose" in pytest, tox or go.
MAKE_NOT_A_RUN = {"-v", "-n", "--dry-run", "--just-print"}
NOT_A_RUN_FOR = {
    "vitest": {"-v"}, "jest": {"-v"}, "mvn": {"-v"}, "tox": {"-l"}, "nox": {"-l"},
    "make": MAKE_NOT_A_RUN, "gmake": MAKE_NOT_A_RUN, "mingw32-make": MAKE_NOT_A_RUN,
    "gradle": {"-v", "-m", "--dry-run"}, "gradlew": {"-v", "-m", "--dry-run"},
}  # fmt: skip


def verifies(words):
    """The command runs tests or `aifw validate`; its success counts in the session log unless `counts` drops it."""
    name, args = program(words)
    # mvn -V prints the version and goes on with the build
    if (NOT_A_RUN - ({"-V"} if name in {"mvn", "mvnw"} else set())) & set(args):
        return False
    if name in {"npx", "pnpx", "bunx"}:
        package = package_name(args)
        if package not in NPX_RUNNERS:
            return False
        target = next(i for i, a in enumerate(args) if not a.startswith("-"))
        name, args = package, args[target + 1 :]
    lowered = [a.lower() for a in args]
    listing = (name == "vitest" and lowered[:1] == ["list"]) or (
        name == "tox" and lowered[:1] in (["list"], ["l"])
    )
    if listing or NOT_A_RUN_FOR.get(name, set()) & set(args):
        return False
    if name == "aifw" and ("--level=l0" in lowered or ("--level", "l0") in zip(lowered, lowered[1:])):
        return False  # L0 runs no test gate
    if name in {"npm", "pnpm", "yarn", "bun"}:
        # only npm needs `run` to reach a script
        script = lowered[1:2] if lowered[:1] == ["run"] else [] if name == "npm" else lowered[:1]
        if script and (script[0].startswith("test:") or (name == "bun" and lowered[:2] == ["run", "test"])):
            return True
    if name in LOG_RUNNERS:
        return LOG_RUNNERS[name] is None or lowered[:1] == [LOG_RUNNERS[name]]
    return is_test(words)


def inline_code(name, args, lowered):
    index = next((i for i, a in enumerate(lowered[:-1]) if a in INLINE), None)
    if index is None:
        return None
    return " ".join(args[index + 1 :]) if name in REST_OF_LINE else args[index + 1]


def script_command(args):
    """The command `script` runs: -c CMD, --command CMD or a short cluster ending in c (-qc, -qec)."""
    for i, a in enumerate(args):
        if a.startswith("--command="):
            return a.split("=", 1)[1]
        if (
            a == "--command" or (a.startswith("-") and not a.startswith("--") and a.endswith("c"))
        ) and i + 1 < len(args):
            return args[i + 1]
    return None


def inline_script(name, code):
    """What inline Python or JavaScript can do, read from its text."""
    found = []
    if RUNS_PROGRAMS.search(code):
        found.append(request("opaque"))
    if NETWORK.search(code):
        # a name in code may only be a mention, so it runs unless writes or data deny it (ADR-0090)
        found.append(request("external-write", service="unknown", code=True))  # can send data anywhere
    if WRITES.search(code):
        found.append(request("filesystem-write", destructive=bool(DELETES.search(code))))
    found = found or [request("read-only")]
    # Approvals belong to the person, so they are flagged even inside code that also runs programs.
    if name in PYTHONS and re.search(r"\baifw\b", code) and calls_approval(code):
        found = [dict(r, approval=True) for r in found]
    return found


def calls_approval(code):
    """Whether Python code calls an approval function; code that does not compile calls nothing."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # an invalid escape would reach the hook's stderr
            tree = ast.parse(code.lstrip("\ufeff"))  # Python runs a script that starts with a BOM
        called = (n.func for n in ast.walk(tree) if isinstance(n, ast.Call))
        return any(APPROVES.fullmatch(getattr(f, "id", None) or getattr(f, "attr", "")) for f in called)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False


# Reusing the session that asked can forge its approval; the rest drop the hook or widen permissions (ADR-0063).
CLAUDE_PRINT_BLOCKERS = {
    "-c", "--continue", "-r", "--resume", "--session-id", "--fork-session", "--from-pr", "--bare",
    "--settings", "--setting-sources", "--permission-mode", "--dangerously-skip-permissions",
    "--allow-dangerously-skip-permissions", "--safe-mode", "--restricted",
}  # fmt: skip
# agy flags that may let plan mode edit; unverified against the agy docs, so any of them counts as a write.
AGY_WRITE_FLAGS = {
    "--dangerously-skip-permissions", "--yolo", "--approval-mode", "--accept-edits", "--auto", "--auto-edit",
}  # fmt: skip
CLAUDE_SKIP_ENV = re.compile(r"CLAUDE_CODE_(SIMPLE|SAFE_MODE)", re.I)  # env that skips hooks and settings


def forges_prompt(name, args, text):
    """Running the hook, or a new Claude session, with a message of the agent's choosing."""
    lowered = [a.lower() for a in args]
    # xargs, find -exec and friends run their arguments; other programs only mention the name.
    runs_hook = name in RUNNERS and any(re.search(r"(^|[\s\\/])aifw-hook(\.exe)?(\s|$)", a) for a in lowered)
    module = name.startswith("aifw.hooks") or (  # python -m aifw.hooks arrives as the module
        name in INTERPRETERS and any(a.startswith("aifw.hooks") for a in lowered)
    )
    claude = name == "claude" and bool({"-p", "--print"} & set(lowered))  # a session with a prompt
    if claude and "--chrome" in lowered:  # delegating browser work; a new session cannot approve (ADR-0063)
        claude = any(a.split("=")[0] in CLAUDE_PRINT_BLOCKERS for a in lowered if a.startswith("-"))
    return name == "aifw-hook" or runs_hook or module or claude


RUNNERS = {
    "xargs", "find", "busybox", "parallel", "env", "nohup", "timeout", "watch", "nice", "sudo", "doas",
    "time", "start", "stdbuf", "setsid", "exec", "builtin", "strace", "chroot",
}  # fmt: skip


def package_name(args):
    """The package npx and friends would run: `ctx7@latest` is ctx7, `@scope/tool@1` is @scope/tool."""
    if any(
        a in {"-p", "--package", "--from", "--with"} or a.startswith(("--package=", "--from=")) for a in args
    ):
        return None  # the command name no longer says which package gets installed
    target = next((a for a in args if not a.startswith("-")), "")
    return target.rsplit("@", 1)[0] if target.rfind("@") > 0 else target


# The subcommand with which a package manager runs a command it downloads, besides npx and friends.
RUNNER_SUBCOMMANDS = {
    "npm": ({"exec", "x"},), "pnpm": ({"dlx"},), "yarn": ({"dlx"},), "bun": ({"x"},), "pipx": ({"run"},),
    "uv": ({"tool"}, {"run"}),
}  # fmt: skip
# Runner options known to take no value; after any other one, the next word may be its value.
RUNNER_FLAGS = {
    "-y", "--yes", "-q", "--quiet", "--no-install", "--no", "--bun", "--silent", "-s", "--verbose", "-v",
    "--offline", "--isolated", "--no-cache", "--prefer-offline", "--",
    "-n", "-U", "--upgrade", "--refresh", "--reinstall", "--no-progress", "--native-tls", "--system-certs",
    "--no-config", "--no-index", "--no-env-file", "--no-sources", "--no-build", "--no-binary",
    "--no-build-isolation", "--compile-bytecode", "--lfs", "--managed-python", "--no-managed-python",
    "--no-python-downloads", "--ignore-existing", "--prefer-online", "--workspaces", "--include-workspace-root",
    "--strict-allow-scripts", "--dangerously-allow-all-scripts", "--shell-mode", "--system-site-packages",
    "--pypackages",
}  # fmt: skip
# Packages whose program has another name.
PACKAGE_PROGRAMS = {
    "firebase-tools": "firebase", "netlify-cli": "netlify", "aws-cdk": "cdk", "eas-cli": "eas",
    "@railway/cli": "railway",
}  # fmt: skip


def unsure_option(word):
    return word.startswith("-") and "=" not in word and word not in RUNNER_FLAGS


def runner_commands(name, args):
    """What a package runner may run: word lists, or shell strings (`npx -c "..."`); None for no runner.

    The hook does not list every option: a word after an unknown one is a candidate and so is the next,
    and each is judged as the direct command.
    """
    i = 0
    if name not in FETCH_AND_RUN:
        head = RUNNER_SUBCOMMANDS.get(name)
        if head is None:
            return None
        for token in head:  # found behind global options and their values: `pnpm -C . dlx`
            while i < len(args) and args[i].lower() not in token:
                if not (args[i].startswith("-") or (i and unsure_option(args[i - 1]))):
                    return None
                i += 1
            if i == len(args):
                return None
            i += 1
    found, unsure = [], False
    while i < len(args):
        word = args[i]
        i += 1
        if word.startswith("-"):
            option, equals, value = word.partition("=")
            if name not in {"uv", "uvx", "pipx"} and option in {"-c", "--call"}:
                return [*found, value if equals else " ".join(args[i : i + 1])]
            unsure = unsure_option(word)
            continue
        if name == "pnpm" and " " in word:
            found.append(word)  # shell mode: `pnpm dlx -s "vercel --prod"`
        # `vercel@latest`, `twine >= 5` and `twine[x]` name vercel and twine; a scope's @ stays.
        package = re.sub(r"(?<=.)[@=<>~!\[\s].*$", "", word)
        found.append([PACKAGE_PROGRAMS.get(package, package), *args[i:]])
        if not unsure:
            break
        unsure = False
    return found


def database_request():
    return request("filesystem-write", destructive=True, guarded=True, database=True)


REWRITES = {"--updateSnapshot", "-u", "--update-snapshots", "--snapshot-update", "--fix", "--write"}
REWRITES |= {"--update", "-update", "--update-goldens"}


def rewrites(words):
    """A check told to write: snapshots or the code itself."""
    return bool(REWRITES & {word.split("=")[0] for word in program(words)[1]})


def segment_requests(words, piped, allowlist, depth, cwd=None, stdin=""):
    """The requests of one simple command; `stdin` is the text of the heredocs and the pipe that feed it."""
    name, args = program(words)
    lowered = [a.lower() for a in args]
    text = " ".join(words)
    found = []
    inline = inline_code(name, args, lowered) if name in SHELLS else None
    interpreted = name in INTERPRETERS and bool(INLINE_CODE_FLAGS & set(lowered))
    code = next((args[i + 1] for i, a in enumerate(lowered[:-1]) if a in INLINE_CODE_FLAGS), None)
    if name == BLOCK:
        found.append(request("read-only"))
    elif name in READABLE_INLINE and code is not None and depth <= 3:
        found += inline_script(name, code)
    elif name == "script" and script_command(args) is not None and depth <= 3:
        found += analyze(script_command(args), allowlist, depth + 1, cwd)["requests"]
    elif name in {"invoke-command", "icm", "enter-pssession", "new-pssession"}:
        remote = name != "invoke-command" and name != "icm" or bool(REMOTE_SESSION & set(lowered))
        found.append(request("external-write", service="remote-host") if remote else request("read-only"))
    elif (
        depth > 3
        or name in OPAQUE
        or name.startswith(("$", "%"))
        or name == EMBEDDED
        or interpreted
        or name == "script"
        or (name in SHELLS and (set(lowered) & ENCODED or (piped and not args)))
        or env_splits(words)
    ):
        found.append(request("opaque"))
    elif name in SHELLS and inline is not None:
        found += analyze(inline, allowlist, depth + 1, cwd)["requests"]
    elif (code := indirect.requests(words, name, args, piped, allowlist, depth, cwd)) is not None:
        found += code
    elif name == "git":
        found += git_requests(args)
    elif name in FETCH_AND_RUN:
        found.append(request("install", package=package_name(args)))
    elif name == "gh":
        found += gh_requests(args)
    elif name == "agy":
        # Antigravity CLI: headless in plan mode only reads and answers; any other mode may edit (ADR-0069).
        # every --mode/-m must say plan (a later one would win), and no flag may grant writes on top of it
        modes = [a.split("=", 1)[1] for a in lowered if a.startswith(("--mode=", "-m="))]
        modes += [lowered[i + 1] for i, a in enumerate(lowered[:-1]) if a in {"--mode", "-m"}]
        grants = any(a.split("=", 1)[0] in AGY_WRITE_FLAGS for a in lowered)
        mode = "plan" if modes and set(modes) == {"plan"} and not grants else None
        headless = "-p" in lowered
        found.append(
            request("external-read", service="antigravity")
            if headless and mode == "plan"
            else request("filesystem-write", destructive=False)
        )
    elif name in {"curl", "wget", "invoke-webrequest", "invoke-restmethod", "iwr", "irm"}:
        found += http_request(name, args, allowlist)
        if "proxy" in text.lower():  # `http_proxy=... curl` sends a localhost request elsewhere
            found = [dict(r, local=False) for r in found]
    elif prints_environment(words, name, args):
        found.append(request("secret-read"))
    elif (
        (name in PUBLISH and PUBLISH[name] in lowered[:2])
        or build_publishes(name, args)
        # `dart pub -C app publish`: options may sit between the two words
        or (name in {"dart", "flutter"} and pub_publishes(lowered))
        or (name in {"docker", "podman"} and "--push" in lowered)  # docker buildx build --push
    ):
        found.append(request("publish", service="package-registry"))  # allowlist or not
    elif name in REMOTE_SHELL:
        found.append(request("external-write", service=remote_service(name, args, allowlist, piped)))
        if gone := rsync_deletes(name, args):
            found.append(request("filesystem-write", destructive=True, deletes=gone))
    elif (
        name in INSTALL
        and lowered[:1]
        and lowered[0] in INSTALL[name]
        and not (name == "uv" and lowered[1:2] and lowered[1] in QUERIES)
    ):
        found.append(request("install"))
    elif (gone := delete_targets(name, args)) is not None:
        found.append(request("filesystem-write", destructive=True, deletes=gone))
    elif deletion(name, args):
        found.append(request("filesystem-write", destructive=True, guarded=True))
    elif environment := deploy(name, args):
        found.append(request("deploy", environment=environment))
    elif (
        (is_test(words) and not rewrites(words))
        or ruff_reads(name, lowered)
        or (
            (name in READ_ONLY or name.startswith("format-"))
            and not (name == "find" and {"-exec", "-execdir"} & set(lowered))
            and not edits_files(name, args)
        )
    ):
        found.append(request("read-only"))
    else:
        unknown = name not in FILE_WRITERS and not edits_files(name, args)
        found.append(request("filesystem-write", destructive=False, unknown=unknown))
    # Outside the chain above: an opaque make (too deeply nested) does not hide what the goals do.
    if name in MAKES:
        kinds = make_goal_kinds(args)
        if "deploy" in kinds:
            found.append(request("deploy", environment="production"))
        if "publish" in kinds:
            found.append(request("publish", service="package-registry"))
    # The install item does not hide what the runner runs: it is judged like the direct command.
    if (commands := runner_commands(name, args)) is not None:
        if not any(r["kind"] == "install" for r in found):
            found.append(request("install"))  # `npm -y exec`, behind a global option
        for inner in commands:
            if isinstance(inner, str):
                judged = analyze(inner, allowlist, depth + 1, cwd)["requests"]
            else:
                judged = segment_requests(inner, piped, allowlist, depth + 1, cwd, stdin)
            # With several candidates some word is only an option's value or an argument: the writes
            # read into it are noise (`-C packages/format` is not `format`).
            # A shell string is a command for sure.
            sure = isinstance(inner, str) or len(commands) == 1
            found += [r for r in judged if sure or r["kind"] != "filesystem-write" or r.get("database")]
    lead = words
    while lead and (lead[0] in LEADERS or set(lead[0]) == {"("}):  # `do psql ...`
        lead = lead[1:]
    if destroys_data(*program(lead), stdin):
        found.append(database_request())
    if any(">" in w and set(w) <= set(">&|") for w in words):
        found.append(request("filesystem-write", destructive=False))
    secret, sent = secret_use(name, args, cwd), uploads_secret(name, args, cwd)
    if secret or sent:
        # Showing the content is denied; naming the file runs, unless the same call sends something out.
        # a push in the same call sends what git was given
        staged = name == "git" and git_subcommand(args)[0] in {"add", "stage", "commit", "tag"}
        found.append(request("secret-read", mention=secret != "read", staged=staged, sent=sent))
    # The approval subcommand as consecutive arguments; its help approves nothing.
    approves = any(f"{a} {b}" in APPROVALS for a, b in zip(lowered, lowered[1:]))
    if name == "aifw" and approves and not {"-h", "--help"} & set(lowered):
        found = [dict(r, approval=True) for r in found]
    elif forges_prompt(name, args, text):
        found = [dict(r, approval=True, forges=True) for r in found]
    if name == "claude" and "--chrome" in lowered and {"-p", "--print"} & set(lowered):
        found = [dict(r, chrome_print=True) for r in found]  # analyze() looks for the skip env everywhere
    return found


def join_dir(current, target):
    """The folder a `cd target` leads to from current ("" is where the command started)."""
    target = target.strip("\"'").replace("\\", "/")
    if not target or target == "-":
        return current
    if target.startswith(("/", "~")) or re.match(r"[A-Za-z]:", target):
        return target
    return f"{current}/{target}" if current else target


TOPLEVEL = "git rev-parse --show-toplevel"
CHANGES_FOLDER = {"cd", "set-location", "sl", "pushd", "push-location", "chdir"}
UNREADABLE_PATH = re.compile(rf"[$`%*?{{}}\[]|{EMBEDDED}|{BLOCK}")


def readable(word):
    word = word.strip("\"'").replace("\\", "/")
    return None if UNREADABLE_PATH.search(word) else word


def join_folder(base, target):
    """Like join_dir, but None is a folder the hook cannot tell, which only an absolute path leaves."""
    if target is None:
        return None
    if target.startswith(("/", "~")) or re.match(r"[A-Za-z]:", target):
        return target
    if base is None:
        return None
    return f"{base}/{target}" if base and target else base or target


def git_folder(options):
    """The folder the global options of git move to: every -C adds up."""
    folder, i = "", 0
    while i < len(options):
        if options[i].startswith(("--git-dir", "--work-tree")):
            return None
        if options[i] == "-C" and i + 1 < len(options):
            folder = join_folder(folder, readable(options[i + 1]))
        i += 2 if options[i] in GIT_VALUE_OPTIONS else 1
    return folder


def branch_switch(sub, rest):
    """(branch, how) that `git checkout` or `switch` leaves; a None branch is unknown, None changes nothing.

    A plain `checkout name` may be a file: the hook asks git whether it is a branch.
    """
    words = []
    for word in rest:
        if word and set(word) <= set("()<>&|"):
            if ">" in word and words and words[-1].isdigit():
                words.pop()  # the 2 of `2> err.txt`
            break
        words.append(word)
    while "--conflict" in words:  # its value is no branch
        at = words.index("--conflict")
        del words[at : at + 2]
    if "--" in words:
        if sub == "checkout" and words[words.index("--") + 1 :]:
            return None  # files; `switch -- name` still switches
        words.remove("--")
    if {"-p", "--patch"} & set(words):
        return None
    create = (
        {"-b", "-B", "--orphan"}
        if sub == "checkout"
        else {"-c", "-C", "--create", "--force-create", "--orphan"}
    )
    for i, word in enumerate(words):
        option, equals, value = word.partition("=")
        if option in create:
            name = value if equals else "".join(words[i + 1 : i + 2])
            return readable(name) or None, "created"
        # grouped short options: `-qB main`, `-fbmain`
        if grouped := re.fullmatch(rf"-[qfmlt]*[{'bB' if sub == 'checkout' else 'cC'}](.*)", word):
            name = grouped[1] or "".join(words[i + 1 : i + 2])
            return readable(name) or None, "created"
    if {"--detach", "-d"} & set(words):
        return None, "unknown"
    positional = [w for w in words if w == "-" or not w.startswith("-")]
    if not positional or (sub == "checkout" and len(positional) > 1) or positional[0] == "HEAD":
        return None
    name = positional[0]
    if name == "-" or "@{" in name or readable(name) is None:
        return None, "unknown"
    if any(w in {"-t", "--track"} or w.startswith("--track=") for w in words):
        return name.split("/", 1)[-1], "created"
    return name, sub


# git subcommands that never move HEAD to another branch; `branch`, `rebase`, `stash` and aliases are out.
KEEPS_BRANCH = {
    "add", "commit", "status", "log", "diff", "show", "fetch", "pull", "merge", "push", "rev-parse",
    "restore", "rm", "mv",
}  # fmt: skip
SIMPLE_READERS = PRINTERS | {"ls", "cat", "pwd", "true", "date"}


def wrapped_git(words):
    """git behind a wrapper that may move it (`env -C`, `uv run --directory`, `GIT_DIR=`)."""
    while words and (words[0] in LEADERS or set(words[0]) == {"("}):
        words = words[1:]
    before = words[: program_at(words)]
    return program(words)[0] == "git" and any(
        not ASSIGNMENT.match(w) or w.startswith(("GIT_DIR=", "GIT_WORK_TREE=")) for w in before
    )


def understood(words, inside=False):
    """The command leaves HEAD where the line put it, or moves it in a way `reading_requests` follows."""
    name, args = program(words)
    if name == "git":
        if wrapped_git(words):
            return False
        sub, at = git_subcommand(args)
        if sub in {"checkout", "switch"}:  # inside a substitution only a checkout of files is harmless
            return "xargs" not in words and not (inside and branch_switch(sub, args[at + 1 :]))
        return sub in KEEPS_BRANCH
    return name in SIMPLE_READERS or (not inside and name in CHANGES_FOLDER | {"popd", "pop-location"})


def body_understood(body):
    """A substitution or block runs only commands that are understood and switch nothing."""
    command, heredocs = split_heredocs(body)
    if any(not quoted and ("$(" in text or "`" in text) for text, quoted in heredocs):
        return False
    try:
        command, bodies = split_embedded(command)
    except ValueError:
        return False
    return all(
        parts is not None and all(understood(words, inside=True) for words, _ in parts if words)
        for parts in readings(command)
    ) and all(body_understood(b) for b in bodies)


def placed(item, folder, events):
    """A push seen from one place of the line around it: under `folder`, after those branch changes."""
    push = item["push"]
    inner = [(join_folder(folder, where), name, how) for where, name, how in push.get("events", [])]
    return dict(
        item,
        push=dict(
            targets=push["targets"],
            flags=push["flags"],
            folder=join_folder(folder, push.get("folder", "")),
            events=[*events, *inner],
        ),
    )


def spread(items, places):
    """The items with each push judged in every place the line may run it from."""
    found = []
    for item in items:
        for new in [placed(item, *place) for place in places] if "push" in item else [item]:
            if "push" not in new or new not in found:
                found.append(new)
    return found


def distinct(places):
    """Places without repeats; past a few of them the hook only knows that it does not know."""
    out = list(dict.fromkeys(places))
    return out if len(out) <= 8 else [*out[:7], (None, ((None, None, "unknown"),))]


def quoted_literal(command, words):
    """A lone quoted word that is no path: PowerShell prints it, nothing runs."""
    word = words[0] if len(words) == 1 else ""
    if not word or re.search(r"[\\/]", word):
        return False
    quoted = r"""(^|[;&|\n(])\s*(["'])""" + re.escape(word) + r"""\2\s*($|[;&|)\n])"""
    return bool(re.search(quoted, command))


def rank(item):
    return SEVERITY.index("destructive" if item.get("destructive") else item["kind"])


def reading_requests(parts, command, heredocs, bodies, allowlist, depth, cwd):
    found, previous, fed, said = [], "", "", ""  # the pipe so far: what was printed, and every word
    workdir = read_from = ""  # `read_from` follows cd also for relative secret files
    # For pushes, a place is (folder, branch changes). `seen` has every place the line passed through;
    # `current` is what the next command runs in, trusted only along a chain of `&&` of understood commands.
    seen = current = [("", ())]
    parentheses, snapshots, used = [], [], 0  # what each open `(` saved: None for one inside a command
    # an unquoted heredoc runs its substitutions, which the parts below do not show
    hidden = any(not quoted and ("$(" in text or "`" in text) for text, quoted in heredocs)
    for words, operator in parts:
        received = said if feeds_client(words) else fed
        here, stdin = [], [received] if previous in {"|", "|&"} else []
        for _ in [w for w in words if w.startswith("<<") and not w.startswith("<<<")]:
            text, quoted = heredocs.pop(0) if heredocs else ("", True)
            stdin.append(text)
            here += heredoc_requests(words, text, quoted, allowlist, depth, cwd)
        if previous not in {"|", "|&"} and quoted_literal(command, words):
            here.append(request("read-only"))  # a string on its own line, as PowerShell prints it
        else:
            piped = previous in {"|", "|&"}
            here += segment_requests(words, piped, allowlist, depth, cwd, "\n".join(stdin))
        piping = operator in {"|", "|&"}
        fed = piped_text(words, "\n".join(stdin)) if piping else ""
        earlier = [said] if previous in {"|", "|&"} else []
        said = "\n".join([*earlier, *stdin, *words]) if piping else ""
        lead, negated = words, False
        brackets = "".join(w for w in words if set(w) <= set("();<>|&"))
        while lead and (lead[0] in LEADERS or set(lead[0]) == {"("}):
            negated = negated or lead[0] == "!"
            lead = lead[1:]
        opening = "".join(w for w in words[: len(words) - len(lead)] if set(w) <= set("();<>|&")).count("(")
        # entering a subshell, a block or an `if` ends what `&&` proves
        if words[0] in LEADERS | {"fi", "done", "esac"} or opening or any(BLOCK in w for w in words):
            current = seen
        parentheses += [([folder for folder, _ in seen], read_from)] * opening
        parentheses += [None] * (brackets.count("(") - opening)
        first = used
        for word in words:
            for _ in range(word.count(EMBEDDED) + word.count(BLOCK)):
                snapshots.append(seen)
                used += 1
        substituted = hidden or not all(body_understood(b) for b in bodies[first:used])
        substituted = substituted or wrapped_git(words)
        if substituted:  # they run before the command does, or it may run git somewhere else
            current = seen
        here = spread(here, current)
        name, args = program(lead)
        moved = None
        if name == "git":
            sub, at = git_subcommand(args)
            if sub in {"checkout", "switch"} and (switched := branch_switch(sub, args[at + 1 :])):
                there = git_folder(args[:at])
                moved = [(f, (*done, (join_folder(f, there), *switched))) for f, done in current]
        elif name in CHANGES_FOLDER:
            operands = [a for a in args if a == "-" or not a.startswith("-") and a.lower() != "/d"]
            target = operands[0] if operands else "~"
            # `cd "$(git rev-parse --show-toplevel)"` stays in the same working tree
            if target.strip() == EMBEDDED and first < len(bodies) and bodies[first].strip() == TOPLEVEL:
                target = ""
            else:
                target = None if target == "-" or target.startswith("(") else readable(target)
            moved = [(join_folder(f, target), done) for f, done in current]
        elif name in {"popd", "pop-location"}:
            current = seen  # back to a folder the line was already in
        if moved:
            seen = distinct(seen + moved)
            # after `||`, `!` or in a pipe the change may not have happened
            current = seen if negated or previous in {"||", "|", "|&"} else distinct(moved)
        if operator != "&&" or substituted or not understood(lead):
            current = seen
        name, args = program(words)
        if name in CHANGES_FOLDER:
            workdir = join_dir(workdir, next((a for a in args if not a.startswith("-")), ""))
        name, args = program(lead)
        if name in CHANGES_FOLDER:
            read_from = join_dir(
                read_from, next((a for a in args if not a.startswith("-") and a != ")"), "~")
            )
        elif read_from:
            moved_to = [
                join_dir(read_from, re.sub(r"^(\.[\\/])+", "", a)) if a.lower().endswith(".npmrc") else a
                for a in args
            ]
            if secret_use(name, moved_to, cwd) == "read":
                here.append(request("secret-read"))
        for _ in range(brackets.count(")")):
            saved = parentheses.pop() if parentheses else None
            if saved:  # a subshell gives the folder back, never the branch
                folders, read_from = saved
                seen = current = distinct([(f, done) for f in folders for _, done in seen])
        for r in here:
            if "deletes" in r and workdir:
                r["workdir"] = workdir  # relative targets are those of the folder the cd moved to
        found += here
        previous = operator
    if used != len(bodies):  # a block the lexer dropped: judge every block wherever the line went
        snapshots = [seen] * len(bodies)
    return found, snapshots


def analyze(command, allowlist=(), depth=0, cwd=None):
    """The most severe request in the command, with every request under "requests"."""
    whole = command
    command, heredocs = split_heredocs(command)
    text = command
    try:
        command, bodies = split_embedded(command)
    except ValueError:
        bodies, command = [], None
    reads = readings(command) if command is not None and depth <= 3 else [None]
    if reads == [None]:
        found = [request("opaque")]
    else:
        found, inner, places = [], [], [[] for _ in bodies]
        for body in bodies:
            judged = analyze(body, allowlist, depth + 1, cwd)["requests"]
            # what reaches the screen is judged on the whole text, which knows where the block stands
            inner.append([r for r in judged if not r.get("shown")])
        for parts in reads:  # each reading keeps its own state
            if parts is None:
                found.append(request("opaque"))
                continue
            seen, snapshots = reading_requests(parts, command, heredocs[:], bodies, allowlist, depth, cwd)
            found += seen
            places = [known + new for known, new in zip(places, snapshots)]
        # A block runs where the line stands when it appears: `git checkout main; if ($?) { git push }`.
        found = [r for judged, at in zip(inner, places) for r in spread(judged, at or [("", ())])] + found
    if shows_secret(text):
        found.append(request("secret-read", shown=True))
    found = found or [request("read-only")]
    if CLAUDE_SKIP_ENV.search(whole):  # the env may be set in another segment or outside a nested shell
        found = [dict(r, approval=True) if r.get("chrome_print") else r for r in found]
    dominant = min(found, key=rank)
    return dict(
        dominant,
        mutation=any(r["mutation"] for r in found),
        approval=any(r.get("approval") for r in found),
        destructive=any(r.get("destructive") for r in found),
        forges=any(r.get("forges") for r in found),
        requests=found,
    )


def counts(words, idle):
    """verifies, without an `aifw validate` whose arguments `idle` says run no test."""
    if not verifies(words):
        return False
    name, args = program(words)
    return not (idle and name == "aifw" and idle(args))


def runs_tests(command, idle=None):
    """True only when every reading is readable and has a test: a reading that hides one is no verification."""
    return all(any(counts(words, idle) for words, _ in parts or []) for parts in readings(command))


def only_verifies(command):
    """The line runs a test or `aifw validate` the project knows, and every other command only reads."""

    def reads(words):
        name, args = program(words)
        if name == "set" and args and args[0].startswith("-"):  # shell options only
            return True
        return all(r["kind"] == "read-only" for r in segment_requests(words, False, (), 0))

    def checks(words):  # no redirect to a file and no option that rewrites snapshots or code
        redirects = any(">" in w and set(w) <= set(">&|") for w in words)
        return verifies(words) and not redirects and not rewrites(words)

    return all(
        parts
        and any(checks(words) for words, _ in parts)
        and all(checks(words) if verifies(words) else reads(words) for words, _ in parts)
        for parts in readings(command)
    )


def validate_runs(command):
    """The arguments of each `aifw validate` of the line, and whether nothing else in it runs tests."""
    runs = [program(words) for parts in readings(command) for words, _ in parts or [] if verifies(words)]
    found = [args for name, args in runs if name == "aifw"]
    return found, bool(found) and len(found) == len(runs)


def verification_visible(command, idle=None):
    """False when the exit status of the last test command is hidden by a later | ; || or &, in any reading."""
    pipefail = "pipefail" in command
    for parts in readings(command):
        if not parts:
            return False
        tests = [i for i, (words, _) in enumerate(parts) if counts(words, idle)]
        after = [operator for _, operator in parts[tests[-1] : -1]] if tests else []
        if not all(op == "&&" or (op in {"|", "|&"} and pipefail) for op in after):
            return False
    return True
