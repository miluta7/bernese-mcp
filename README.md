<h1><img src="docs/banner.png" alt="bernese-mcp: an MCP server for the Bernese GNSS Software 5.4" width="100%"></h1>

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25475589.svg)](https://doi.org/10.5281/zenodo.25475589)

A [Model Context Protocol](https://modelcontextprotocol.io) server for the
[Bernese GNSS Software](https://www.bernese.unibe.ch) 5.4. With it, an AI assistant such as Claude
Code, Claude Desktop or any other MCP client can look into a Bernese installation the way you do in the
menu: campaigns, option panels, program help, process control files (PCF), BPE run status and output
files. It can search the documentation by topic: the help of every program option, the PCF READMEs and
documents you add, such as the user manual or a BSWmail archive. It can also build station coordinate time series and velocities from your daily solutions, and
with [IGN's pytrf](https://github.com/IGNF/pytrf) fit trajectory and noise models to them.

If you allow it, the assistant can also do the work: set panel options, edit station and other Bernese
files, create a campaign, download products and data from the GNSS servers, copy them in, run a single
program or a whole BPE, stop a run, and, if you switch it on as well, run shell commands. Each of these
tools is off until the operator enables it, shows what it would do before doing it, backs up what it
changes and logs every change.

It is one Python file with one dependency (`mcp`). It contains no Bernese code or files and needs your
own licensed Bernese installation. It is not affiliated with the Astronomical Institute of the
University of Bern (AIUB), which develops the Bernese GNSS Software.

## Tools

Reading (always on):

| Tool | What it returns |
|---|---|
| `environment` | Version, `${C} ${U} ${P} ${D} ${S} ${T}`, campaigns, your PCFs and option directories, free disk, BPE or Bernese programs running now |
| `list_files` | Files in a Bernese directory with sizes. With `grep`, matching lines across files, e.g. every `***` error message in a campaign |
| `read_file` | Any Bernese text file (OUT, PRC, LOG, CRD, STA, PCF, SINEX, `.gz` too), by line range or regex |
| `read_panel` | A program panel (INP) as `KEYWORD = value   # label`, e.g. the GPSEST options a PCF step uses |
| `program_help` | A program's help (GPSEST, ADDNEQ2, ...), one section per option with keyword and default, or the README of a standard PCF (PPP, RNX2SNX, ...) |
| `search_docs` | Ranked passages for a topic ("troposphere gradients") from the help of every option, the PCF READMEs and your own documents, with the program and option to look at next |
| `bpe_status` | The latest BPE runs of a campaign: status, scripts finished OK or not, failed steps, first error messages |
| `station_series` | One station's East/North/Up series from daily SINEX or CRD files: linear velocity, RMS, largest residuals, the residuals themselves |
| `fit_series` | With pytrf installed: trajectory model (velocity, annual and semi-annual terms, known offsets) with white or white + flicker noise, outliers removed |

Doing the work (each **off by default**, see [Doing the work](#doing-the-work)):

| Tool | What it does | Switch |
|---|---|---|
| `set_panel_option` | Changes one option in a panel under `${U}/OPT` or `${U}/PAN`, checked against the panel's own rules (range, list of values, type) | `ALLOW_WRITE` |
| `write_file` | Creates or changes a text file: STA, CRD, ABB, CLU, a PCF, a script, a file in `${GLOBAL}/CONFIG`. Replaces one exact piece of text, or the whole file | `ALLOW_WRITE` |
| `create_campaign` | A new campaign with the standard folders, added to the menu's campaign list | `ALLOW_WRITE` |
| `import_files` | Copies files (RINEX, orbits, CRD...) from the datapool or another readable folder into a campaign folder | `ALLOW_WRITE` |
| `download` | Downloads a file from a GNSS server (AIUB, EPN-CB, BKG, IGN, ESA, IGS, IERS, TU Wien) into the Bernese tree, or lists a server folder | `ALLOW_WRITE` |
| `run_program` | Runs one program (CODSPP, GPSEST, ADDNEQ2...) outside a BPE, on a panel filled in for a campaign and session the way a BPE step fills it, with a PCF's variables | `ALLOW_RUN` |
| `run_bpe` | Starts a PCF for one session | `ALLOW_RUN` |
| `stop_bpe` | Stops a BPE, program or command this server started, with everything it started | `ALLOW_RUN` |
| `run_command` | Runs a shell command on the Bernese machine, with the Bernese environment | `ALLOW_SHELL` |

Paths may use Bernese variables (`${P}/EXAMPLE/STA`, `${U}/OPT/PPP_GEN/GPSEST.INP`) or be relative to `${P}`.

Things to ask:

- "Which campaigns and PCFs do I have?"
- "Why did the last BPE run of campaign EXAMPLE fail?"
- "What elevation cut-off and troposphere mapping does GPSEST use in PPP_GEN? What does the help say about them?"
- "Which program and option control the troposphere gradients, and what is the default?"
- "What did BSWmail announce about the switch to IGc20?" (with a BSWmail archive in `BERNESE_MCP_DOCS`)
- "What is the velocity of WTZR from the daily SINEX files in `${S}/20??/SOL`, and are there jumps?"
- "Fit WTZR with flicker noise and an offset on the date of its last antenna change."
- "Set up a campaign MYNET for 2025 day 1: download CODE's final products, copy the RINEX files from
  the datapool, and run RNX2SNX for that day." (with the switches on)
- "Change the elevation cut-off of GPSEST in RNX2SNX's options to 10 degrees, then rerun the BPE."

## Install

Python 3.10 or later, on the machine where Bernese is installed:

```sh
pip install git+https://github.com/miluta7/bernese-mcp
```

or, without installing anything permanently, run it with [uv](https://docs.astral.sh/uv/):
`uvx --from git+https://github.com/miluta7/bernese-mcp bernese-mcp`.

For `fit_series`, add pytrf (it brings numpy, scipy, matplotlib, cartopy and more):

```sh
pip install "bernese-mcp[trf] @ git+https://github.com/miluta7/bernese-mcp"
```

To search PDF documents (a user manual, say), add pypdf: `pip install "bernese-mcp[pdf] @ git+https://github.com/miluta7/bernese-mcp"`.

The server learns the Bernese directories from `LOADGPS.setvar`. Point `BERNESE_LOADGPS` at yours, or
start the server from a shell that has sourced it.

**Claude Code:**

```sh
claude mcp add bernese --env BERNESE_LOADGPS=/path/to/BERN54/LOADGPS.setvar -- bernese-mcp
```

**Claude Desktop** (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "bernese": {
      "command": "bernese-mcp",
      "env": { "BERNESE_LOADGPS": "/path/to/BERN54/LOADGPS.setvar" }
    }
  }
}
```

**Bernese on another machine:** the server talks over stdin/stdout, so ssh can carry it. No port is
opened, and ssh does the authentication:

```sh
claude mcp add bernese -- ssh gnss-server env BERNESE_LOADGPS=/path/to/BERN54/LOADGPS.setvar bernese-mcp
```

**Bernese in a container:** install the package in the image and run the server with
`podman run -i --rm ...` (or `docker run -i`) as the command, with the user area and campaigns mounted.
Mount them read-only unless you enable the tools that act.

## Configuration

| Variable | Meaning |
|---|---|
| `BERNESE_LOADGPS` | Path to `LOADGPS.setvar`. Without it, the server uses the environment it was started in |
| `BERNESE_MCP_ROOTS` | Extra readable directories, e.g. an archive of results, separated by `:` (`;` on Windows) |
| `BERNESE_MCP_DOCS` | Folders of documents for `search_docs`: the manual, mail archives, notes. Absolute paths (`~` and variables are not expanded), separated like `BERNESE_MCP_ROOTS`. Every file in them also becomes readable with `read_file`, so use folders that hold only documents |
| `BERNESE_MCP_ALLOW_WRITE` | `1` enables `set_panel_option`, `write_file`, `create_campaign`, `import_files` and `download` |
| `BERNESE_MCP_ALLOW_RUN` | `1` enables `run_bpe`, `run_program` and `stop_bpe` |
| `BERNESE_MCP_ALLOW_SHELL` | `1` enables `run_command` (and `stop_bpe`, for the commands it starts) |
| `BERNESE_MCP_HOSTS` | More servers `download` may use, comma-separated host names (HTTPS only). `host/path` allows only that path on the host |
| `BERNESE_MCP_RULES` | Your own rules, a text file given to the model (see [Your own rules](#your-own-rules)) |
| `BERNESE_MCP_PROTECT` | Paths the tools that write never write: absolute glob patterns, separated like `BERNESE_MCP_ROOTS`; a folder covers what it holds |
| `BERNESE_MCP_BUSY` | A regular expression for your own jobs' command lines: while one runs, the tools that act refuse, as during a BPE (Linux and macOS; on Windows they stay off) |

## Doing the work

The tools that act are off until the operator starts the server with the switches, in three groups:
changing files (`BERNESE_MCP_ALLOW_WRITE=1`), running Bernese (`BERNESE_MCP_ALLOW_RUN=1`) and running
shell commands (`BERNESE_MCP_ALLOW_SHELL=1`). With all three on, the assistant can do what an assistant
with a terminal does on a Bernese machine. They all work the same way:

- **Preview first.** Without `confirm=True` a tool only says what it would do: the line it would change
  in a panel, a diff of a file, the files it would copy or download, the command it would run.
- **Backups and a log.** A changed file is first copied to `<name>.<UTC time>.bak`, never over an earlier
  backup. Every change, start, stop, download and command is appended to `${U}/bernese_mcp_changes.log`.
- **Nothing is overwritten** by `download`, `import_files` or `create_campaign`: files that exist are left
  alone and named in the answer. A copy or download gets its real name only once it is complete. The
  change log, backups and read-only files are never written.
- **Not during a run.** `set_panel_option`, `write_file`, `import_files`, `run_program` and `run_bpe`
  refuse while a BPE or Bernese program is running on the machine.
- **Only inside the Bernese tree.** Files are written only below `${U} ${P} ${D} ${S} ${GLOBAL}`, never in
  the programs; hidden and secret-looking names are refused. That is still a lot: the BPE runs the
  scripts and PCFs in `${U}`, so `write_file` alone can change what the next BPE does, and with
  `BERNESE_MCP_ALLOW_RUN` as well the assistant can run code it wrote. A program writes its output where
  its panel says, which can be outside these folders.

`set_panel_option` changes options with one value and checks it as the menu would (number type and
range, list choices, dates). A radio button set to 1 switches off the others of its group on the same
page. An option whose value comes from a template line (`# $(ORB)_$YYYSS+0`, filled by the menu and the
BPE) is refused: change the template with `write_file`. `create_campaign` makes the campaign's folders,
copies the default session table to `GEN`, and adds the campaign to the menu's list in
`${U}/PAN/MENU_CMP.INP`, after a backup.

`run_program` asks the menu to fill in the panel, as a BPE step does: the campaign, the session's date
variables (`$YSS+0`) and the PCF's variables (`$(ORB)`, `$(PCV)`), taken from the PCF you name. A
variable a BPE script sets per station (`$(CLUSTER)`) you give in `variables`; the program does not start
while one is missing. Its screen output goes to `${P}/<campaign>/BPE/MCP_<program>_<year><session>.LOG`
and the filled panel stays in `${U}/WORK`.

`stop_bpe` stops a BPE, program or command this server started, with every process in its group.
It knows only the runs of the running server: after a restart, or for a process that left its group
(a BPE client started over ssh, a command ending in `&`), stop it yourself. A foreground `run_command`
waits at most 600 s, and the server answers nothing else meanwhile: use `background=True` for long
commands.

`download` uses HTTPS with a verified certificate, and redirects must stay on the allowed servers. A
server that sends you to a login page is refused: CDDIS needs an Earthdata account, so the operator
downloads from there. A URL ending in `/` lists that folder without asking for `confirm`, as it writes
nothing; for AIUB, whose files are in an S3 bucket, it asks the bucket for the list. Other servers are
added with `BERNESE_MCP_HOSTS`.

## Your own rules

Every installation has rules the server cannot know: which campaign is the reference, which scripts
start the processing, what must never be changed without asking. Write them in a text file and give it
to the server with `BERNESE_MCP_RULES`. The model gets the file when it connects (as the server's
instructions, which MCP clients add to the model's context) and again at the end of every `environment`
answer. Both give the text the server read when it started: after you change the file, `environment` says
so, and the change applies once the server is restarted. The file is UTF-8 or UTF-16 text of at most
20 000 bytes. While it cannot be read, the tools that act stay off.

The model follows rules; it can also misread them. What the server can enforce, it enforces:

```sh
BERNESE_MCP_RULES=/data/bernese/MCP_RULES.md
BERNESE_MCP_PROTECT='/data/bernese/DATAPOOL/REF*:/data/bernese/*/SOL/FIN_*:/data/bernese/*.sh'
BERNESE_MCP_BUSY='run_chain\.sh|my_daily\.py'
```

- `BERNESE_MCP_PROTECT`: these paths are never written by `set_panel_option`, `write_file`,
  `create_campaign`, `import_files` or `download`, and neither is the rules file.
  - Each pattern must be an absolute path once `${P}`, `${D}` and the other Bernese variables are filled
    in; a relative one, or one with another variable or `~`, stops all writing until it is fixed.
  - `*` also crosses folders: `/data/bernese/*.sh` covers every `.sh` below `/data/bernese`.
  - Matching ignores letter case, since macOS, Windows and network drives do. Links are followed both
    ways: a protected file is not reached through a link, and a link's name is protected too.
- `BERNESE_MCP_BUSY`: while a command line matching it runs, `set_panel_option`, `write_file`,
  `create_campaign`, `import_files`, `download`, `run_program` and `run_bpe` refuse, as during a BPE.
  - The pattern is searched in the whole command line, without the process id; the server's own process
    and the ones that started it don't count. A refusal shows the program and the part that matched,
    not the whole command line.
  - It works on Linux and macOS. Windows doesn't show the server other programs' command lines, so there
    the tools that act stay off while it is set.
  - A pattern that is not a valid regular expression keeps the tools that act off and says why.
- Not covered:
  - what a program, a BPE or `run_command` does: a program writes where its panel says, and a shell can
    do anything, so keep `run_command` off where the rules matter;
  - the server's own files: the change log, the backup it makes next to a file it changes, and its
    logs and filled-in panels in `${U}/WORK` and the campaign's BPE folder.

## Documentation search

`search_docs` ranks passages with BM25, in plain Python: no vector database or embedding model to install,
and nothing leaves your machine to build the index. It searches:

- the help of every program, one passage per option, with its keyword and default
  (options that share one help text, like `RADIUS1, RADIUS2`, stay together);
- the PCF READMEs in `${C}/USER/PCF`, or your own copies in `${U}/PCF`;
- your documents in `BERNESE_MCP_DOCS` and `${DOC}`: `.txt .md .rst .html .eml` (also gzipped; a mail's
  body is decoded) and `.pdf` with pypdf. Text is cut into passages at headings and mail subjects, a PDF
  into pages. Hidden folders, secret-looking names and links that lead out of the folder are left out.

Each result names where to read on: `file:line` for text (the line numbering `read_file` uses), the page of
a PDF, the part of an HTML page or mail, and for an option the `program_help` call that shows its whole help.
The first line of the answer says what was left out (unreadable files, PDFs without pypdf, a full index).

Words are matched whole, in any script, with English plurals folded (`ambiguities` finds `ambiguity`):
search for "gradient", not "grad*". The index is built at the first search, in about 2 s for a Bernese
installation plus a few hundred documents, and rebuilt when a file is added, changed or removed.

## Time series

`station_series` reads the station's position from each file a glob pattern matches: the
SOLUTION/ESTIMATE block of a SINEX file, or the station line of a Bernese CRD file. Values that are not
geocentric positions are skipped, such as the entries Bernese writes for stations removed from a
solution. Unreadable files, such as a truncated download, are skipped and counted. It returns offsets
from the mean position in East/North/Up and fits a straight line. The
sigma of that line assumes white noise and is several times too small for GNSS series.

`fit_series` passes the same series to pytrf for a proper trajectory model. Declare known offsets
(antenna changes, earthquakes) with `jumps`, because an undeclared offset biases the velocity.
`flicker=True` adds flicker noise for realistic velocity uncertainties. Neither tool aligns the daily
solutions to a reference frame or stacks normal equations: that is pytrf's own work, outside this
server.

## Safety

- **Read-only by default.** The nine reading tools are on; the nine that act are off until the operator
  switches them on (see [Doing the work](#doing-the-work)). MCP clients see which are read-only.
- **Confined paths.** The server reads only below `${C} ${U} ${P} ${D} ${S} ${T}`,
  `BERNESE_MCP_ROOTS` and `BERNESE_MCP_DOCS`, after resolving `..` and symlinks. It refuses hidden files and names that look like
  secrets (`.netrc`, keys, tokens, cookies). Binary files, devices and FIFOs are not read.
- **No other variables.** Only the Bernese variables are expanded in paths, so `${SOME_API_KEY}` stays
  literal text and its value is never echoed back. Paths are checked as text before the file system is
  touched: on Windows, merely resolving `\\host\share` would connect to that host.
- **Bounded work.** One answer is at most 50 000 characters, lines are cut at 10 000 characters, one call
  reads at most 500 MB (decompressed, so a gzip bomb stops there) and visits at most 50 000 files and
  directories. A station series reads at most 100 MB of each file and 5 GB in all. The documentation index reads at most
  50 million characters (about 600 MB of memory at that limit), at most 100 MB of any one file and at most
  50 000 files and folders. Every search checks the folders for changes; any change re-reads the changed
  files and rebuilds the whole index, which takes seconds per 10 million characters. One limit is missing:
  Python's regular expressions have no timeout, so a pathological `grep` pattern can keep the server
  busy. If that happens, restart the server.
- **`confirm` is not a safeguard by itself.** Every tool that acts only previews without `confirm=True`,
  and its description tells the model to show the preview to the user first. But the model sets
  `confirm` itself, so the real gate is your MCP client asking you before each call. The busy check sees
  only the processes of its own machine or container.
- **`run_command` is a shell.** It can do anything the server's account can, including deleting data and
  sending it anywhere. Switch it on only for an assistant you watch, on an account that cannot damage
  what matters. The other tools need no shell: arguments are validated, the BPE is started through the
  interface documented in `${BPE}/startBPE.pm`, a program through the menu as `RUNBPE.pm` does it.
- **Production systems.** Leave the switches off where your own scripts run the processing, or give the
  assistant its own copy of the user area and campaigns. If you do switch them on there, give the server
  your rules, protected paths and jobs ([Your own rules](#your-own-rules)).
- **Files can carry instructions.** RINEX headers, site logs, downloaded products and mail archives are
  written by others, and a model may follow text in them that reads like an instruction (prompt injection). The tool
  descriptions tell the model that file content is data. That helps, but it is no guarantee. The real
  safeguards are yours:
  - Keep your client asking before every call of a tool that acts, and never allow one permanently.
  - An assistant that reads outside content, can see confidential data and can send data out is never
    safe: remove one of the three. `run_command` can send data out; so can `download`, a little, through
    the addresses it asks the GNSS servers for. Keep those two off where the data is confidential.
- **Your data goes to the model.** Whatever a tool returns is sent to the AI model your client uses.
  Check that this is allowed for your station data.

## Tested

- Bernese 5.4 on Linux (Rocky 8 container), Python 3.10 and 3.13:
  - All read tools on a production network.
  - The tools that act, in a throwaway container with the EXAMPLE campaign, session 2019 0440:
    - `run_bpe` with PPP.PCF: 174 scripts OK in about 4 minutes; a second start during the run was refused.
    - `stop_bpe` on a running PPP BPE: nine Bernese processes before, none after.
    - `run_program`: CODSPP alone, on the PPP_GEN panel with PPP.PCF's variables, in 26 s. It refused
      to start until the two per-station variables were given, and a BPE start meanwhile was refused.
    - `create_campaign` on the menu's own campaign list, then `import_files`: 30 RINEX and 6 orbit files;
      a second import copied none.
    - `write_file` on `EXAMPLE.STA`: a one-line diff, a backup, and a byte-exact restore.
    - `set_panel_option` on the PPP panels: CODSPP's MINEL changed and restored byte-exact; GPSEST's
      RADIO1_2 switches off RADIO1_1 of its page; an option filled from a template line refused.
    - `download`: AIUB's CONFIG folder listed (62 files, from its S3 bucket) and `SAT_2019.CRX` fetched;
      CDDIS refused at the Earthdata login.
    - `run_command` in the foreground, and in the background then stopped with `stop_bpe`.
- `search_docs` on a Bernese 5.4 installation (109 help files, 7 PCF READMEs) plus about 100 Markdown
  documents: 17 217 passages, the index built in 2.4 s, a search in 0.004 s when nothing changed. For
  2 818 of the 2 901 help options, the `program_help` call it suggests returns that option's help first;
  for the other 83 it comes after an option that mentions the same keyword. PDF pages with pypdf 6.
  Four threads searching while a fifth kept changing a document: 262 searches, no error.
- The MCP protocol layer with the `mcp` library 1.28 and 2.3, with and without pytrf. The operator's rules
  arrive with the server's instructions at connect with `mcp` 1.30 and 2.3.
- `BERNESE_MCP_PROTECT` with a production rules file: 14 patterns checked against 15 real paths of a
  Bernese 5.4 machine (reference frame, published solutions, scripts, GLOBAL, mounts, a case variant),
  all as intended, in 2.8 ms per write.
- Time series on 1 095 daily SINEX files (3 years, one station):
  - `station_series` and pytrf agree within 0.25 mm/yr with white noise, and within 0.6 mm/yr with flicker noise.
  - Both are within 1.5 mm/yr of a 23-year TRF stack of the same network.
  - Flicker noise raises the velocity sigmas about tenfold, to 0.3 mm/yr horizontal and 1.8 mm/yr up.
- The 75 checks in `test_bernese_mcp.py` use a small made-up Bernese tree and need no installation. Run
  `python test_bernese_mcp.py` or `pytest`. They pass on Windows and Linux, also as root. Each check was
  seen failing once its guard was broken; the menu and the program `run_program` starts are stand-ins there.
- Independent reviews before each release. For 0.2: path, limit and parsing bugs, all fixed except the
  regular-expression timeout noted under Safety. For 0.3: `program_help` hints without the option text, a
  race between searches and a rebuild, slow folder walks, weak memory limits, drifting line numbers and
  tokenizer gaps, all fixed. For 0.4: radio groups that span pages, options filled from a template line,
  cut-off downloads saved as complete, copies cut off by a full disk, commands that outlived their
  timeout, a missed `$(NAME)` in options with several values, and writes to the change log, backups and
  read-only files, all fixed. For 0.5: protected paths reached through links, other letter cases or
  Windows stream names (`NAME::$DATA`); patterns that matched nothing; a busy pattern that broke
  `environment`, did nothing on Windows or showed passwords from command lines; `create_campaign` and
  `download` not waiting; two rule texts that could disagree after a change. All fixed, except that the
  server's own files are not checked against protected paths (listed under Your own rules).
- Windows: the checks pass, including `stop_bpe` ending a whole process tree and `run_command`. The read tools should work. `search_docs` over 5 000 notes: index built in 4.4 s, a search in
  1.9 s when nothing changed (the folder walk). The busy check does not see running processes there, and
  `run_bpe` and `run_program` are untested.

## Citation

bernese-mcp is by Miluță Dulea-Flueraș ([miluta7](https://github.com/miluta7)). The code was written with
Claude (Anthropic) in Claude Code.

If you use bernese-mcp, please cite it through its Zenodo DOI, which covers all versions:
[10.5281/zenodo.25475589](https://doi.org/10.5281/zenodo.25475589). This version, 0.5.0, has its own DOI:
[10.5281/zenodo.25506026](https://doi.org/10.5281/zenodo.25506026).

```bibtex
@software{bernese_mcp_2026,
  title   = {bernese-mcp: A Model Context Protocol server for the Bernese GNSS Software 5.4},
  author  = {Dulea-Flueras, Miluta},
  year    = {2026},
  version = {0.5.0},
  publisher = {Zenodo},
  doi     = {10.5281/zenodo.25475589},
  url     = {https://github.com/miluta7/bernese-mcp},
}
```

## License

MIT. The Bernese GNSS Software itself has its own licence from AIUB.
