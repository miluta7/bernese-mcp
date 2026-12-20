#!/usr/bin/env python3
"""bernese-mcp: a Model Context Protocol server for the Bernese GNSS Software 5.4.

An MCP client (Claude Code, Claude Desktop, any other) can look into a Bernese installation the way a
user does in the menu: campaigns, option panels (INP), program help, process control files (PCF), BPE
run status and output files. Starting a BPE is off unless the operator sets BERNESE_MCP_ALLOW_RUN=1.

Environment:
  BERNESE_LOADGPS        path to LOADGPS.setvar (or start the server from a shell that sourced it)
  BERNESE_MCP_ROOTS      extra readable directories, separated by os.pathsep
  BERNESE_MCP_ALLOW_RUN  "1" enables run_bpe

Not affiliated with AIUB; contains no Bernese code. Needs a licensed Bernese installation.
"""
import fnmatch, functools, glob, gzip, html, os, re, shutil, subprocess

__version__ = "0.1.0"
CAP = 50_000  # max characters one tool call returns
SECRET = re.compile(r"(?i)netrc|cookie|secret|passw|token|credential|\.pem$|\.key$|id_rsa|id_ed25519|^\.env$")


def _expand(s, env):
    return re.sub(r"\$\{(\w+)\}", lambda m: env.get(m[1], m[0]), s)


def _bsw():
    """The Bernese environment: this process's variables, overlaid with LOADGPS.setvar if one is named."""
    env = dict(os.environ)
    if env.get("BERNESE_LOADGPS"):
        # ponytail: reads plain `export NAME="value"` lines only, which is all LOADGPS.setvar holds
        for line in open(env["BERNESE_LOADGPS"], errors="replace"):
            m = re.match(r'\s*export\s+(\w+)="?([^"]*)"?\s*$', line)
            if m:
                env[m[1]] = _expand(m[2], env)
    if not env.get("C"):
        raise RuntimeError("Bernese environment not found: set BERNESE_LOADGPS=/path/to/BERN54/LOADGPS.setvar "
                           "or start the server from a shell that sourced LOADGPS.setvar")
    return env


def _roots(env):
    extra = [r for r in env.get("BERNESE_MCP_ROOTS", "").split(os.pathsep) if r]
    return [env[k] for k in ("C", "U", "P", "D", "S", "T") if env.get(k)] + extra


def _safe(path, env):
    """Real path inside a Bernese directory, with no hidden or secret-looking name below it; else ValueError."""
    p = os.path.realpath(os.path.join(env.get("P") or os.sep, _expand(path, env)))
    for root in map(os.path.realpath, _roots(env)):
        if p == root or p.startswith(root.rstrip(os.sep) + os.sep):
            if any(x.startswith(".") or SECRET.search(x) for x in p[len(root):].split(os.sep) if x):
                raise ValueError(f"refused (hidden or secret-looking name): {p}")
            return p
    raise ValueError(f"outside the Bernese directories {_roots(env)}: {p}")


def _open(p):
    return gzip.open(p, "rt", errors="replace") if p.endswith(".gz") else open(p, errors="replace")


def _is_text(p):
    if p.endswith(".gz"):
        return True
    with open(p, "rb") as f:
        return b"\0" not in f.read(4096)


def _rel(f, root):
    return os.path.relpath(f, root).replace(os.sep, "/")


def _cap(s):
    return s if len(s) <= CAP else s[:CAP] + f"\n... [cut at {CAP} characters: narrow the request]"


def _bpe_procs(env):
    """BPE clients and Bernese programs running now, as 'pid command' (Linux /proc, else ps; Windows: none)."""
    xg, rows = env.get("XG") or "\0", []
    if os.path.isdir("/proc"):
        for c in glob.glob("/proc/[0-9]*/cmdline"):
            try:
                rows.append(c.split("/")[2] + " " + open(c, "rb").read().replace(b"\0", b" ").decode(errors="replace"))
            except OSError:
                pass  # process ended meanwhile
    elif os.name == "posix":
        rows = subprocess.run(["ps", "-eo", "pid,args"], capture_output=True, text=True).stdout.splitlines()[1:]
    rows = [" ".join(r.split()) for r in rows]
    return [r[:200] for r in rows if "RUNBPE" in r or "startBPE" in r or xg in r]


def environment() -> str:
    """Overview of the Bernese installation: version, the directory variables (C, U, P, D, S, T),
    campaigns, the user's PCFs and option directories, free disk and any BPE or Bernese program running
    now. Call this first."""
    e = _bsw()
    out = [f"Bernese GNSS Software {e.get('VERSION', '?')} (C={e['C']})"]
    out += [f"  {k:<4}= {e.get(k, '(unset)')}" for k in ("U", "P", "D", "S", "T", "HLP")]
    P, U = e.get("P", ""), e.get("U", "")
    if os.path.isdir(P):
        out.append("campaigns in ${P}: " + (" ".join(sorted(d for d in os.listdir(P) if os.path.isdir(os.path.join(P, d)))) or "none"))
        out.append(f"free disk at ${{P}}: {shutil.disk_usage(P).free / 1e9:.1f} GB")
    out.append("PCFs in ${U}/PCF: " + (" ".join(sorted(os.path.basename(x)[:-4] for x in glob.glob(f"{U}/PCF/*.PCF"))) or "none"))
    out.append("option dirs in ${U}/OPT: " + (" ".join(sorted(os.listdir(f"{U}/OPT"))) if os.path.isdir(f"{U}/OPT") else "none"))
    procs = _bpe_procs(e)
    out.append("running BPE/Bernese processes:" + ("\n  " + "\n  ".join(procs) if procs else " none"))
    return "\n".join(out)


def list_files(path: str, pattern: str = "*", recursive: bool = False, grep: str = "", limit: int = 200) -> str:
    """List files in a Bernese directory, with sizes. Paths may use Bernese variables (${P}/EXAMPLE/STA,
    ${U}/PCF, ${D}) or be relative to ${P}. pattern is a glob on file names. With grep (a regex), search the
    text files instead and return matching lines as file:line: text, e.g. grep=r'^\\s*\\*\\*\\* ' finds
    Bernese error messages, grep=r'^\\s*### ' warnings."""
    e = _bsw()
    root = _safe(path, e)
    rx, rows = re.compile(grep) if grep else None, []
    walk = os.walk(root) if recursive else [(root, [], os.listdir(root))]
    for d, dirs, names in walk:
        dirs[:] = sorted(x for x in dirs if not x.startswith(".") and not SECRET.search(x))
        for n in sorted(names):
            f = os.path.join(d, n)
            if n.startswith(".") or SECRET.search(n) or not fnmatch.fnmatch(n, pattern):
                continue
            try:
                _safe(f, e)  # a symlink may point out of the Bernese directories
            except ValueError:
                continue
            if not rx:
                rows.append(f"{os.path.getsize(f) if os.path.isfile(f) else '<dir>':>12}  {_rel(f, root)}")
            elif os.path.isfile(f) and _is_text(f):
                with _open(f) as fh:
                    rows += [f"{_rel(f, root)}:{i}: {l.rstrip()}" for i, l in enumerate(fh, 1) if rx.search(l)]
            if len(rows) >= limit:
                return _cap("\n".join(rows[:limit] + [f"... first {limit} shown"]))
    return _cap("\n".join(rows) or "(no match)")


def read_file(path: str, start: int = 1, count: int = 300, grep: str = "") -> str:
    """Read a Bernese text file: program output (OUT), protocols (PRC, LOG, PRT), station files (CRD, VEL,
    STA, ABB, CLU, BLQ), PCF, panels, SINEX, session tables; .gz is read transparently. start/count select
    lines; grep (a regex) keeps only matching lines, with their numbers (e.g. grep='^V_' on a PCF lists its
    variables). Binary files (observations, normal equations) are refused."""
    p = _safe(path, _bsw())
    if not _is_text(p):
        raise ValueError(f"binary file: {p}")
    rx, out = re.compile(grep) if grep else None, []
    with _open(p) as f:
        for i, line in enumerate(f, 1):
            if rx and rx.search(line):
                out.append(f"{i}: {line.rstrip()}")
            elif not rx and i >= start:
                out.append(line.rstrip())
            if len(out) >= count:
                break
    return _cap("\n".join(out) or "(nothing in that range / no match)")


def read_panel(path: str, grep: str = "") -> str:
    """The option values of a Bernese program panel (INP file) as KEYWORD = value, with the label the menu
    shows. Example: read_panel('${U}/OPT/PPP_GEN/GPSEST.INP') for the options a PCF step uses, or
    read_panel('${U}/PAN/GPSEST.INP') for the menu's current ones. grep (a regex, case-insensitive) filters
    on keyword, value or label."""
    lines = _open(_safe(path, _bsw())).read().splitlines()
    vals, labels, i = {}, {}, 0
    while i < len(lines):
        if lines[i].startswith("# BEGIN_PANEL"):  # the menu layout follows; no more keywords
            break
        m = re.match(r"([A-Z][A-Z0-9_]*) +(\d+)(?: +(.*))?$", lines[i])
        i += 1
        if not m:
            continue
        key, n, val = m[1], int(m[2]), (m[3] or "").strip()
        if n and not val:  # multi-line value: n lines follow
            val, i = " | ".join(l.strip() for l in lines[i:i + n]), i + n
        if key.startswith(("DESCR_", "MSG_")):
            labels[key.split("_", 1)[1]] = val.strip('"')
        else:
            vals[key] = val
    rx = re.compile(grep, re.I) if grep else None
    rows = [f"{k} = {v}" + (f"   # {labels[k]}" if k in labels else "") for k, v in vals.items()]
    return _cap("\n".join(r for r in rows if not rx or rx.search(r)) or "(no keyword matched)")


def program_help(name: str, grep: str = "") -> str:
    """Help text of a Bernese program (e.g. GPSEST, ADDNEQ2, CODSPP) from the installation's help files,
    or the README of a standard PCF (e.g. PPP, RNX2SNX). grep (a regex, case-insensitive) keeps only the
    paragraphs that match."""
    if not re.fullmatch(r"\w+", name):
        raise ValueError(f"invalid program or PCF name: {name!r}")
    e = _bsw()
    hlp = e.get("HLP") or f"{e['C']}/SUPGUI/HLP"
    for f in (f"{hlp}/{name.upper()}.HLP", f"{e.get('U')}/PCF/{name}_README.md", f"{e['C']}/USER/PCF/{name}_README.md"):
        if os.path.isfile(f):
            break
    else:
        raise ValueError(f"no help or README found for {name}")
    s = _open(_safe(f, e)).read()
    if f.endswith(".HLP"):
        s = re.sub(r"(?s)<!--.*?-->", "", s)
        s = re.sub(r'(?i)<a name="(\w+)"\s+default="([^"]*)"\s*>', r'\n\1 (default "\2")', s)
        s = re.sub(r"(?i)<(br|p|hr|tr|li)\b[^>]*>", "\n", s)
        s = html.unescape(re.sub(r"<[^>]+>", "", s))
    s = re.sub(r"\n\s*\n\s*\n+", "\n\n", s).strip()
    if grep:
        rx = re.compile(grep, re.I)
        s = "\n\n".join(p for p in s.split("\n\n") if rx.search(p)) or "(no paragraph matched)"
    return _cap(s)


def bpe_status(campaign: str, runs: int = 3) -> str:
    """Status of the latest BPE runs of a campaign, from ${P}/<campaign>/BPE: the status (RUN) file, how
    many scripts finished OK or with ERROR, the failed steps, and the first Bernese error messages (***)
    in the BPE logs."""
    e = _bsw()
    d = _safe(f"${{P}}/{campaign}/BPE", e)
    status = sorted(glob.glob(f"{d}/*.RUN"), key=os.path.getmtime)[-runs:]
    if not status:
        return f"no BPE status files (*.RUN) in {d}"
    out = []
    for r in status:
        out.append(f"== {os.path.basename(r)}: " + " / ".join(l.strip() for l in open(r, errors="replace") if l.strip())[:600])
        o = r[:-4] + ".OUT"
        if os.path.exists(o):
            fin = [l.rstrip() for l in open(o, errors="replace") if re.search(r"finished\s+\w+", l)]
            bad = [l for l in fin if not re.search(r"finished\s+OK", l)]
            out.append(f"   {len(fin) - len(bad)} scripts finished OK, {len(bad)} not OK" + "".join(f"\n   {l}" for l in bad[:20]))
    since = min(map(os.path.getmtime, status)) - 86400
    errs = []
    for f in sorted(glob.glob(f"{d}/*.LOG")):
        if os.path.getmtime(f) >= since:
            errs += [f"{os.path.basename(f)}: {l.rstrip()}" for l in open(f, errors="replace") if re.match(r"\s*\*\*\* ", l)]
    out.append("error messages in BPE logs:" + ("\n  " + "\n  ".join(errs[:30]) if errs else " none"))
    return _cap("\n".join(out))


# Perl driver for the BPE, using the interface documented in ${BPE}/startBPE.pm
_PERL = r"""
use lib $ENV{BPE}; use startBPE;
my ($pcf, $cpu, $camp, $year, $sess, $tag, $task) = @ARGV;
my $bpe = new startBPE();
$$bpe{PCF_FILE} = $pcf; $$bpe{CPU_FILE} = $cpu; $$bpe{BPE_CAMPAIGN} = $camp;
$$bpe{YEAR} = $year; $$bpe{SESSION} = $sess; $$bpe{SYSOUT} = $tag; $$bpe{STATUS} = "$tag.RUN"; $$bpe{TASKID} = $task;
$bpe->resetCPU(); $bpe->run(); exit $$bpe{ERROR_STATUS};
"""


def run_bpe(pcf: str, campaign: str, year: int, session: str, cpu: str = "USER", confirm: bool = False) -> str:
    """Start a BPE run: PCF ${U}/PCF/<pcf>.PCF on campaign ${P}/<campaign> for one session (4 characters,
    day of year + session character, e.g. '0440' or '044A'), with CPU file ${U}/PAN/<cpu>.CPU. Disabled
    unless the server runs with BERNESE_MCP_ALLOW_RUN=1. Without confirm=True it only says what it would
    do. Refuses while another BPE or Bernese program is running. Follow progress with bpe_status."""
    e = _bsw()
    if os.environ.get("BERNESE_MCP_ALLOW_RUN") != "1":
        return "run_bpe is disabled: the operator enables it by starting the server with BERNESE_MCP_ALLOW_RUN=1"
    year = int(year)
    for value, rx in ((pcf, r"\w+"), (campaign, r"\w[\w.-]*"), (session, r"\d{3}[0-9A-Xa-x]"), (cpu, r"\w+")):
        if not re.fullmatch(rx, str(value)):
            raise ValueError(f"invalid value: {value!r}")
    if not 1980 <= year <= 2099:
        raise ValueError(f"invalid year: {year}")
    for f in (f"{e['U']}/PCF/{pcf}.PCF", f"{e['U']}/PAN/{cpu}.CPU", f"{e['P']}/{campaign}/BPE"):
        if not os.path.exists(f):
            raise ValueError(f"not found: {f}")
    busy = _bpe_procs(e)
    if busy:
        return "refused: a BPE or Bernese program is running now:\n  " + "\n  ".join(busy)
    tag = f"{pcf}_{year}{session}"
    plan = (f"{pcf}.PCF on campaign {campaign}, year {year}, session {session}, CPU file {cpu}.CPU; "
            f"status in ${{P}}/{campaign}/BPE/{tag}.RUN")
    if not confirm:
        return f"DRY RUN, nothing started. Would run {plan}. Call again with confirm=True to start."
    with open(f"{e['P']}/{campaign}/BPE/{tag}_server.log", "w") as log:
        p = subprocess.Popen(["perl", "-e", _PERL, pcf, cpu, f"${{P}}/{campaign}", str(year), session, tag, "MC"],
                             env=e, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    return f"started (pid {p.pid}): {plan}. Follow it with bpe_status('{campaign}')."


READ_TOOLS = (environment, list_files, read_file, read_panel, program_help, bpe_status)


def _with_messages(fn, tool_error):
    """Show the model why a call failed (mcp 2.x hides the text of other exceptions)."""
    @functools.wraps(fn)
    def call(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (ValueError, RuntimeError, OSError) as x:
            raise tool_error(str(x)) from x
    return call


def main():
    try:  # mcp 2.x renamed FastMCP to MCPServer
        from mcp.server.mcpserver import MCPServer as Server
        from mcp.server.mcpserver.exceptions import ToolError
    except ImportError:
        from mcp.server.fastmcp import FastMCP as Server
        from mcp.server.fastmcp.exceptions import ToolError
    from mcp.types import ToolAnnotations
    mcp = Server("bernese")
    for fn in READ_TOOLS:
        mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))(_with_messages(fn, ToolError))
    mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False))(_with_messages(run_bpe, ToolError))
    mcp.run()  # stdio: stdout belongs to the protocol, so nothing else may print


if __name__ == "__main__":
    main()
