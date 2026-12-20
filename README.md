# bernese-mcp

A [Model Context Protocol](https://modelcontextprotocol.io) server for the
[Bernese GNSS Software](https://www.bernese.unibe.ch) 5.4. With it, an AI assistant such as Claude
Code, Claude Desktop or any other MCP client can look into a Bernese installation the way you do in the
menu: campaigns, option panels, program help, process control files (PCF), BPE run status and output
files. If you allow it, the assistant can also start a BPE.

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
| `program_help` | A program's help text (GPSEST, ADDNEQ2, ...) or the README of a standard PCF (PPP, RNX2SNX, ...) |
| `bpe_status` | The latest BPE runs of a campaign: status, scripts finished OK or not, failed steps, first error messages |
| `run_bpe` | Starts a PCF for one session. **Off by default**, see Safety |

Paths may use Bernese variables (`${P}/EXAMPLE/STA`, `${U}/OPT/PPP_GEN/GPSEST.INP`) or be relative to `${P}`.

Things to ask:

- "Which campaigns and PCFs do I have?"
- "Why did the last BPE run of campaign EXAMPLE fail?"
- "What elevation cut-off and troposphere mapping does GPSEST use in PPP_GEN? What does the help say about them?"
- "List the stations in EXAMPLE/STA/EXAMPLE.CRD that have no velocity in EXAMPLE.VEL."

## Install

Python 3.10 or later, on the machine where Bernese is installed:

```sh
pip install git+https://github.com/miluta7/bernese-mcp
```

or, without installing anything permanently, run it with [uv](https://docs.astral.sh/uv/):
`uvx --from git+https://github.com/miluta7/bernese-mcp bernese-mcp`.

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
| `BERNESE_MCP_ROOTS` | Extra readable directories, separated by `:` (`;` on Windows) |
| `BERNESE_MCP_ALLOW_RUN` | `1` enables `run_bpe` |

## Safety

- **Read-only by default.** Six of the seven tools only read. MCP clients see them marked read-only.
- **Confined paths.** The server reads only below `${C} ${U} ${P} ${D} ${S} ${T}` and `BERNESE_MCP_ROOTS`,
  after resolving `..` and symlinks. It refuses hidden files and names that look like secrets
  (`.netrc`, keys, tokens, cookies). Binary files are not read, and one answer is at most 50 000
  characters.
- **Starting a BPE takes three steps.** The operator starts the server with
  `BERNESE_MCP_ALLOW_RUN=1`. Even then, `run_bpe` first only describes what it would start, and starts
  it only when called again with `confirm=True`. It refuses while another BPE or Bernese program is
  running. Arguments are validated, and the BPE is started through the interface documented in
  `${BPE}/startBPE.pm`, without a shell. Leave it off on a production system: there, the processing
  should be started by your own scripts.
- **Your data goes to the model.** Whatever a tool returns is sent to the AI model your client uses.
  Check that this is allowed for your station data.

## Tested

- Bernese 5.4 on Linux (Rocky 8 container), Python 3.10 and 3.13: all read tools on a production
  network, and `run_bpe` with PPP.PCF on the EXAMPLE campaign, session 2019 0440. The run finished with
  174 scripts OK in about 4 minutes, and a second start during the run was refused.
- The MCP protocol layer with the `mcp` library 1.28 and 2.3.
- The checks in `test_bernese_mcp.py` use a small made-up Bernese tree and need no installation. Run
  `python test_bernese_mcp.py` or `pytest`.
- Windows: the read tools should work. The busy check does not see running processes there, and
  `run_bpe` is untested.

## License

MIT. The Bernese GNSS Software itself has its own licence from AIUB.
