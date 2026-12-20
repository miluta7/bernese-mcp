"""Checks bernese_mcp against a small made-up Bernese tree. Run: python test_bernese_mcp.py (or pytest)."""
import gzip, os, tempfile
from pathlib import Path

import bernese_mcp as b

FILES = {
    "BERN54/SUPGUI/HLP/GPSEST.HLP": '<html><a name="CAMPAIGN" default=""></a>\n<p><b>GENERAL</b>\n<p>GPSEST estimates\n'
                                    'parameters &amp; more.\n\n<!-- hidden -->\n<p>Ambiguity resolution is elsewhere.</html>',
    "GPSUSER54/PCF/PPP.PCF": "PID SCRIPT   OPT_DIR  CAMPAIGN\n001 PPP_COP  PPP_GEN\nV_A    ''  APR\n",
    "GPSUSER54/PAN/USER.CPU": "",
    "GPSUSER54/OPT/PPP_GEN/GPSEST.INP": (
        '! comment\nCAMPAIGN 1  "${P}/EXAMPLE"\n  ## widget = initmenu\n\nDESCR_CAMPAIGN 1  "Active campaign"\n\n'
        'DELETE_FILES 2\n  "AUXFIL"\n  "KINSCR"\n\nEMPTY 0\n\n'
        '# BEGIN_PANEL NO_CONDITION ####\n# TITLE            # CAMPAIGN\nLATE 1  "panel layout, not a keyword"\n'),
    "CAMPAIGN54/EXAMPLE/BPE/PPP_20190440.RUN": "\nStatus of PPP.PCF at 01-Jan-2020\n\nSession 190440: error\n",
    "CAMPAIGN54/EXAMPLE/BPE/PPP_20190440.OUT": " t 0440 001_000 PPP_COP PPP_GEN : Script finished  OK\n"
                                               " t 0440 002_000 GPSEST  PPP_GEN : Script finished  ERROR\n",
    "CAMPAIGN54/EXAMPLE/BPE/PPP1900440_002_000.LOG": "start\n *** PG GPSEST: no observations\n",
    "CAMPAIGN54/EXAMPLE/.netrc": "machine x login y password z\n",
}


def test_all():
    tmp = Path(tempfile.mkdtemp()).as_posix()
    for name, text in FILES.items():
        Path(tmp, name).parent.mkdir(parents=True, exist_ok=True)
        Path(tmp, name).write_text(text)
    os.makedirs(f"{tmp}/CAMPAIGN54/EXAMPLE/STA")
    with gzip.open(f"{tmp}/CAMPAIGN54/EXAMPLE/STA/EXAMPLE.CRD.gz", "wt") as f:
        f.write("WETT 14201M010   4075580.0\n")
    Path(tmp, "BERN54/LOADGPS.setvar").write_text(
        f'export VERSION="54"\nexport C="{tmp}/BERN54"\nexport HLP="${{C}}/SUPGUI/HLP"\n'
        f'export U="{tmp}/GPSUSER54"\nexport P="{tmp}/CAMPAIGN54"\n')
    os.environ["BERNESE_LOADGPS"] = f"{tmp}/BERN54/LOADGPS.setvar"
    os.environ.pop("BERNESE_MCP_ALLOW_RUN", None)

    env = b.environment()
    assert "campaigns in ${P}: EXAMPLE" in env and "PCFs in ${U}/PCF: PPP" in env, env
    panel = b.read_panel("${U}/OPT/PPP_GEN/GPSEST.INP")
    assert 'CAMPAIGN = "${P}/EXAMPLE"   # Active campaign' in panel and '"AUXFIL" | "KINSCR"' in panel, panel
    assert "EMPTY = " in panel and "LATE" not in panel and "DESCR_" not in panel, panel
    hlp = b.program_help("gpsest")
    assert 'CAMPAIGN (default "")' in hlp and "parameters & more" in hlp and "hidden" not in hlp, hlp
    assert b.program_help("gpsest", grep="ambiguity").startswith("Ambiguity"), "help grep"
    st = b.bpe_status("EXAMPLE")
    assert "1 scripts finished OK, 1 not OK" in st and "*** PG GPSEST: no observations" in st, st
    assert "EXAMPLE.CRD.gz" in b.list_files("EXAMPLE", recursive=True)
    assert "BPE/PPP1900440_002_000.LOG:2:" in b.list_files("EXAMPLE", recursive=True, grep=r"^\s*\*\*\* ")
    assert b.read_file("${P}/EXAMPLE/STA/EXAMPLE.CRD.gz").startswith("WETT"), "gz read"
    assert b.read_file("${U}/PCF/PPP.PCF", grep="^V_") == "3: V_A    ''  APR", "pcf grep"
    assert ".netrc" not in b.list_files("EXAMPLE")
    try:  # a symlink leading out of the Bernese tree is neither listed nor searched
        os.symlink(__file__, f"{tmp}/CAMPAIGN54/EXAMPLE/STA/OUT.LNK")
        assert "OUT.LNK" not in b.list_files("EXAMPLE/STA") and "(no match)" == b.list_files("EXAMPLE/STA", grep="import")
    except (OSError, NotImplementedError):
        pass  # no symlink permission (Windows without developer mode)
    for bad in ("${P}/EXAMPLE/.netrc", f"{tmp}/../outside", "/etc/passwd"):
        try:
            b.read_file(bad)
            raise AssertionError(f"not refused: {bad}")
        except ValueError:
            pass
    assert b.run_bpe("PPP", "EXAMPLE", 2019, "0440").startswith("run_bpe is disabled")
    os.environ["BERNESE_MCP_ALLOW_RUN"] = "1"
    assert b.run_bpe("PPP", "EXAMPLE", 2019, "0440").startswith("DRY RUN"), "dry run"
    for args in (("PPP;rm", "EXAMPLE", 2019, "0440"), ("PPP", "../x", 2019, "0440"), ("PPP", "..", 2019, "0440"), ("PPP", "EXAMPLE", 2019, "44")):
        try:
            b.run_bpe(*args)
            raise AssertionError(f"not refused: {args}")
        except ValueError:
            pass
    os.environ.pop("BERNESE_MCP_ALLOW_RUN")


if __name__ == "__main__":
    test_all()
    print("all checks passed")
