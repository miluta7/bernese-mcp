# bernese-mcp

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25475589.svg)](https://doi.org/10.5281/zenodo.25475589)

A [Model Context Protocol](https://modelcontextprotocol.io) server for the
[Bernese GNSS Software](https://www.bernese.unibe.ch) 5.4. With it, an AI assistant such as Claude
Code, Claude Desktop or any other MCP client can look into a Bernese installation the way you do in the
menu: campaigns, option panels, program help, process control files (PCF), BPE run status and output
files. It can search the documentation by topic: the help of every program option, the PCF READMEs and
documents you add, such as the user manual or a BSWmail archive. It can also build station coordinate time series and velocities from your daily solutions, and
with [IGN's pytrf](https://github.com/IGNF/pytrf) fit trajectory and noise models to them. If you allow
it, the assistant can also start a BPE.

It is one Python file with one dependency (`mcp`). It contains no Bernese code or files and needs your
own licensed Bernese installation. It is not affiliated with the Astronomical Institute of the
University of Bern (AIUB), which develops the Bernese GNSS Software.

## Tools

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
| `run_bpe` | Starts a PCF for one session. **Off by default**, see Safety |

Paths may use Bernese variables (`${P}/EXAMPLE/STA`, `${U}/OPT/PPP_GEN/GPSEST.INP`) or be relative to `${P}`.

Things to ask:

- "Which campaigns and PCFs do I have?"
- "Why did the last BPE run of campaign EXAMPLE fail?"
- "What elevation cut-off and troposphere mapping does GPSEST use in PPP_GEN? What does the help say about them?"
- "Which program and option control the troposphere gradients, and what is the default?"
- "What did BSWmail announce about the switch to IGc20?" (with a BSWmail archive in `BERNESE_MCP_DOCS`)
- "What is the velocity of WTZR from the daily SINEX files in `${S}/20??/SOL`, and are there jumps?"
- "Fit WTZR with flicker noise and an offset on the date of its last antenna change."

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
Mount them read-only unless you enable `run_bpe`.

## Configuration

| Variable | Meaning |
|---|---|
| `BERNESE_LOADGPS` | Path to `LOADGPS.setvar`. Without it, the server uses the environment it was started in |
| `BERNESE_MCP_ROOTS` | Extra readable directories, e.g. an archive of results, separated by `:` (`;` on Windows) |
| `BERNESE_MCP_DOCS` | Folders of documents for `search_docs`: the manual, mail archives, notes. Absolute paths (`~` and variables are not expanded), separated like `BERNESE_MCP_ROOTS`. Every file in them also becomes readable with `read_file`, so use folders that hold only documents |
| `BERNESE_MCP_ALLOW_RUN` | `1` enables `run_bpe` |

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

- **Read-only by default.** Nine of the ten tools only read. MCP clients see them marked read-only.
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
- **Starting a BPE is off by default.** The operator enables it by starting the server with
  `BERNESE_MCP_ALLOW_RUN=1`. Without `confirm=True`, `run_bpe` only describes what it would start, and
  its description tells the model to show that to the user first. But `confirm` is a flag the model sets
  itself, so the real gate is your MCP client asking you before the call. `run_bpe` refuses while
  another BPE or Bernese program is running; it sees only the processes of its own machine or container.
  Arguments are validated, and the BPE is started through the interface documented in
  `${BPE}/startBPE.pm`, without a shell. Leave it off on a production system: there, the processing
  should be started by your own scripts.
- **Files can carry instructions.** RINEX headers, site logs, downloaded products and mail archives are
  written by others, and a model may follow text in them that reads like an instruction (prompt injection). The tool
  descriptions tell the model that file content is data. That helps, but it is no guarantee. The real
  safeguards are yours:
  - Keep your client asking before every `run_bpe` call, and never allow it permanently.
  - An assistant that reads outside content, can see confidential data and can send data out is never
    safe: remove one of the three. Keep `run_bpe` off, or don't give the same assistant tools that send
    data out.
- **Your data goes to the model.** Whatever a tool returns is sent to the AI model your client uses.
  Check that this is allowed for your station data.

## Tested

- Bernese 5.4 on Linux (Rocky 8 container), Python 3.10 and 3.13:
  - All read tools on a production network.
  - `run_bpe` with PPP.PCF on the EXAMPLE campaign, session 2019 0440. The run finished with 174 scripts
    OK in about 4 minutes, and a second start during the run was refused.
- `search_docs` on a Bernese 5.4 installation (109 help files, 7 PCF READMEs) plus about 100 Markdown
  documents: 17 217 passages, the index built in 2.4 s, a search in 0.004 s when nothing changed. For
  2 818 of the 2 901 help options, the `program_help` call it suggests returns that option's help first;
  for the other 83 it comes after an option that mentions the same keyword. PDF pages with pypdf 6.
  Four threads searching while a fifth kept changing a document: 262 searches, no error.
- The MCP protocol layer with the `mcp` library 1.28 and 2.3, with and without pytrf.
- Time series on 1 095 daily SINEX files (3 years, one station):
  - `station_series` and pytrf agree within 0.25 mm/yr with white noise, and within 0.6 mm/yr with flicker noise.
  - Both are within 1.5 mm/yr of a 23-year TRF stack of the same network.
  - Flicker noise raises the velocity sigmas about tenfold, to 0.3 mm/yr horizontal and 1.8 mm/yr up.
- The 49 checks in `test_bernese_mcp.py` use a small made-up Bernese tree and need no installation. Run
  `python test_bernese_mcp.py` or `pytest`. Each check was seen failing once its guard was broken.
- Independent reviews before each release. For 0.2: path, limit and parsing bugs, all fixed except the
  regular-expression timeout noted under Safety. For 0.3: `program_help` hints without the option text, a
  race between searches and a rebuild, slow folder walks, weak memory limits, drifting line numbers and
  tokenizer gaps, all fixed.
- Windows: the read tools should work. `search_docs` over 5 000 notes: index built in 4.4 s, a search in
  1.9 s when nothing changed (the folder walk). The busy check does not see running processes there, and
  `run_bpe` is untested.

## Citation

bernese-mcp is by Miluță Dulea-Flueraș ([miluta7](https://github.com/miluta7)). The code was written with
Claude (Anthropic) in Claude Code.

If you use bernese-mcp, please cite it through its Zenodo DOI, which covers all versions:
[10.5281/zenodo.25475589](https://doi.org/10.5281/zenodo.25475589). This version, 0.3.0, has its own DOI:
[10.5281/zenodo.25478144](https://doi.org/10.5281/zenodo.25478144).

```bibtex
@software{bernese_mcp_2026,
  title   = {bernese-mcp: A Model Context Protocol server for the Bernese GNSS Software 5.4},
  author  = {Dulea-Flueras, Miluta},
  year    = {2026},
  version = {0.3.0},
  publisher = {Zenodo},
  doi     = {10.5281/zenodo.25475589},
  url     = {https://github.com/miluta7/bernese-mcp},
}
```

## License

MIT. The Bernese GNSS Software itself has its own licence from AIUB.
