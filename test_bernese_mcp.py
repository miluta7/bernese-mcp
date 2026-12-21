"""Checks bernese_mcp against a small made-up Bernese tree. Run: python test_bernese_mcp.py (or pytest)."""
import gzip, os, tempfile
from pathlib import Path

import bernese_mcp as b

TMP = Path(tempfile.mkdtemp()).as_posix()


def _sinex(epoch, x, y, z, span="21:001:00000 21:001:00000"):
    rows = [f"     {i} STA{c}   TEST  A    1 {epoch} m    2 {v:.15E} 1.00000E-03" for i, (c, v) in enumerate(zip("XYZ", (x, y, z)), 1)]
    return f"%=SNX 2.02 TST 21:001:00000 TST {span} P 00003 2 S\n+SOLUTION/ESTIMATE\n*INDEX TYPE__ CODE\n" + "\n".join(rows) + "\n-SOLUTION/ESTIMATE\n%ENDSNX\n"


def _crd(epoch, x):
    return (f"TEST DAY\n----\nLOCAL GEODETIC DATUM: IGS20             EPOCH: {epoch}\n\n"
            f"NUM  STATION NAME           X (M)          Y (M)          Z (M)     FLAG\n\n"
            f"  1  TESTX 99999M002 {7e6:15.5f}{0.0:15.5f}{0.0:15.5f}    A\n"
            f"  2  TEST 99999M001  {x:15.5f}{0.0:15.5f}{0.0:15.5f}    A\n")


# A station on the equator at longitude 0, so East = Y, North = Z, Up = X - a. Epochs 365.25 days apart:
# it moves +10 mm/yr East and -5 mm/yr North. One more file has a non-position value and is skipped.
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
    "CAMPAIGN54/EXAMPLE/api_token.txt": "abc123\n",
    "CAMPAIGN54/EXAMPLE/OUT/ONELINE.OUT": "x" * 50_000,
    "CAMPAIGN54/EXAMPLE/OUT/LONG.OUT": "A" * 10_000 + " *** not a line of its own\nsecond\n",
    "CAMPAIGN54/EXAMPLE/OUT/MANY.OUT": "abcdefghi\n" * 10_000,
    "CAMPAIGN54/EXAMPLE/SOL/D25001.SNX.gz": "not gzip",
    "CAMPAIGN54/EXAMPLE/SOL0/E21.SNX": _sinex("00:000:00000", 6378137.0, 0.00, 0.0, "21:001:00000 21:002:00000"),
    "CAMPAIGN54/EXAMPLE/SOL0/E22.SNX": _sinex("00:000:00000", 6378137.0, 0.01, 0.0, "22:001:00000 22:002:00000"),
    "CAMPAIGN54/EXAMPLE/SOL0/E23.SNX": _sinex("00:000:00000", 6378137.0, 0.02, 0.0, "23:001:00000 23:002:00000"),
    "CAMPAIGN54/EXAMPLE/SOL/D21001.SNX": _sinex("21:001:00000", 6378137.000, 0.000, 0.000),
    "CAMPAIGN54/EXAMPLE/SOL/D22001.SNX": _sinex("22:001:21600", 6378137.000, 0.010, -0.005),
    "CAMPAIGN54/EXAMPLE/SOL/D23001.SNX": _sinex("23:001:43200", 6378137.000, 0.020, -0.010),
    "CAMPAIGN54/EXAMPLE/SOL/D24001.SNX": _sinex("24:001:00000", -0.000075, 0.0, 0.0),
    "CAMPAIGN54/EXAMPLE/STA/D1.CRD": _crd("2021-01-01 00:00:00", 6378137.000),
    "CAMPAIGN54/EXAMPLE/STA/D2.CRD": _crd("2022-01-01 06:00:00", 6378137.004),
    "CAMPAIGN54/EXAMPLE/STA/D3.CRD": _crd("2023-01-01 12:00:00", 6378137.008),
}
for name, text in FILES.items():
    Path(TMP, name).parent.mkdir(parents=True, exist_ok=True)
    Path(TMP, name).write_text(text)
with gzip.open(f"{TMP}/CAMPAIGN54/EXAMPLE/STA/EXAMPLE.CRD.gz", "wt") as f:
    f.write("WETT 14201M010   4075580.0\n")
Path(TMP, "BERN54/LOADGPS.setvar").write_text(
    f'export VERSION="54"\nexport C="{TMP}/BERN54"\nexport HLP="${{C}}/SUPGUI/HLP"\n'
    f'export U="{TMP}/GPSUSER54"\nexport P="{TMP}/CAMPAIGN54"\n')
os.environ["BERNESE_LOADGPS"] = f"{TMP}/BERN54/LOADGPS.setvar"
os.environ.pop("BERNESE_MCP_ALLOW_RUN", None)


def _refused(fn, *args):
    return _refusal(fn, *args) is not None


def _refusal(fn, *args):
    """The message of the ValueError the call raises, or None."""
    try:
        fn(*args)
    except ValueError as x:
        return str(x)
    return None


def test_environment_lists_campaigns_and_pcfs():
    env = b.environment()
    assert "campaigns in ${P}: EXAMPLE" in env and "PCFs in ${U}/PCF: PPP" in env, env


def test_read_panel_gives_values_with_their_menu_labels():
    panel = b.read_panel("${U}/OPT/PPP_GEN/GPSEST.INP")
    assert 'CAMPAIGN = "${P}/EXAMPLE"   # Active campaign' in panel and '"AUXFIL" | "KINSCR"' in panel, panel
    assert "EMPTY = " in panel and "DESCR_" not in panel, panel


def test_read_panel_stops_where_the_menu_layout_starts():
    assert "LATE" not in b.read_panel("${U}/OPT/PPP_GEN/GPSEST.INP")


def test_program_help_is_plain_text_with_keyword_defaults():
    hlp = b.program_help("gpsest")
    assert 'CAMPAIGN (default "")' in hlp and "parameters & more" in hlp and "hidden" not in hlp, hlp


def test_program_help_grep_keeps_matching_paragraphs():
    assert b.program_help("gpsest", grep="ambiguity") == "Ambiguity resolution is elsewhere."


def test_bpe_status_names_failed_steps_and_error_messages():
    st = b.bpe_status("EXAMPLE")
    assert "1 scripts finished OK, 1 not OK" in st and "*** PG GPSEST: no observations" in st, st


def test_list_files_grep_finds_bernese_error_messages():
    assert "BPE/PPP1900440_002_000.LOG:2:  *** PG GPSEST: no observations" in b.list_files("EXAMPLE", recursive=True, grep=r"^\s*\*\*\* ")


def test_read_file_reads_gzip():
    assert b.read_file("${P}/EXAMPLE/STA/EXAMPLE.CRD.gz") == "WETT 14201M010   4075580.0"


def test_read_file_grep_lists_pcf_variables():
    assert b.read_file("${U}/PCF/PPP.PCF", grep="^V_") == "3: V_A    ''  APR"


def test_read_file_cuts_lines_without_newlines():
    assert len(b.read_file("EXAMPLE/OUT/ONELINE.OUT", count=1)) == 10_000


def test_the_rest_of_a_long_line_is_skipped_not_read_as_lines():
    assert b.read_file("EXAMPLE/OUT/LONG.OUT", grep="second") == "2: second"
    assert b.read_file("EXAMPLE/OUT/LONG.OUT", grep=r"\*\*\*") == "(nothing in that range / no match)"


def test_scan_budget_stops_reading():
    saved, b.SCAN_BYTES = b.SCAN_BYTES, 20_000
    try:
        assert b.read_file("EXAMPLE/OUT/MANY.OUT", count=100_000).count("\n") == 1_999
    finally:
        b.SCAN_BYTES = saved


def test_paths_outside_the_bernese_tree_are_refused():
    assert _refused(b.read_file, "/etc/passwd")
    assert _refused(b.read_file, f"{TMP}/../outside")


def test_other_environment_variables_are_not_expanded():
    os.environ["FAKE_API_KEY"] = "sk-fake-1234"
    try:
        message = _refusal(b.read_file, "${FAKE_API_KEY}")
        assert message and "sk-fake-1234" not in message, message
        assert "sk-fake-1234" not in (_refusal(b.station_series, "TEST", "${FAKE_API_KEY}/*.SNX") or "")
    finally:
        os.environ.pop("FAKE_API_KEY")


def test_network_paths_and_glob_patterns_outside_the_tree_are_refused():
    assert _refused(b.read_file, r"\\host\share\x.OUT")
    assert _refused(b.station_series, "TEST", "/**/*.SNX")


def test_bpe_status_refuses_glob_characters_in_the_campaign():
    assert _refused(b.bpe_status, "*")
    assert _refused(b.bpe_status, "[E]XAMPLE")


def test_hidden_and_secret_files_are_refused_and_not_listed():
    assert _refused(b.read_file, "${P}/EXAMPLE/.netrc")
    assert ".netrc" not in b.list_files("EXAMPLE")


def test_secret_looking_names_are_refused_even_when_not_hidden():
    assert _refused(b.read_file, "${P}/EXAMPLE/api_token.txt")
    assert "api_token" not in b.list_files("EXAMPLE")


def test_symlinks_leading_out_of_the_tree_are_skipped():
    try:
        os.symlink(__file__, f"{TMP}/CAMPAIGN54/EXAMPLE/STA/OUT.LNK")
    except (OSError, NotImplementedError):
        return  # no symlink permission (Windows without developer mode)
    assert "OUT.LNK" not in b.list_files("EXAMPLE/STA")
    assert b.list_files("EXAMPLE/STA", grep="import") == "(no match)"


def test_run_bpe_is_off_by_default():
    assert b.run_bpe("PPP", "EXAMPLE", 2019, "0440").startswith("run_bpe is disabled")


def test_run_bpe_without_confirm_only_describes_the_run():
    os.environ["BERNESE_MCP_ALLOW_RUN"] = "1"
    saved, b._bpe_procs = b._bpe_procs, lambda env: []  # independent of BPEs running on this machine
    try:
        assert b.run_bpe("PPP", "EXAMPLE", 2019, "0440").startswith("DRY RUN, nothing started. Would run PPP.PCF on campaign EXAMPLE")
    finally:
        b._bpe_procs = saved
        os.environ.pop("BERNESE_MCP_ALLOW_RUN")


def test_run_bpe_refuses_while_a_bpe_is_running():
    os.environ["BERNESE_MCP_ALLOW_RUN"] = "1"
    saved, b._bpe_procs = b._bpe_procs, lambda env: ["4242 perl RUNBPE.pm"]
    try:
        assert b.run_bpe("PPP", "EXAMPLE", 2019, "0440", confirm=True).startswith("refused: a BPE or Bernese program is running now")
    finally:
        b._bpe_procs = saved
        os.environ.pop("BERNESE_MCP_ALLOW_RUN")


def test_run_bpe_rejects_unsafe_arguments():
    os.environ["BERNESE_MCP_ALLOW_RUN"] = "1"
    try:
        assert _refused(b.run_bpe, "PPP;rm", "EXAMPLE", 2019, "0440")
        assert _refused(b.run_bpe, "PPP", "..", 2019, "0440")
        assert _refused(b.run_bpe, "PPP", "EXAMPLE", 2019, "44")
        assert _refused(b.run_bpe, "PPP", "EXAMPLE", 2019, "3670")
    finally:
        os.environ.pop("BERNESE_MCP_ALLOW_RUN")


def test_station_series_from_sinex_gives_the_velocity():
    s = b.station_series("TEST", "${P}/EXAMPLE/SOL/*.SNX*")
    assert s.startswith("TEST: 3 epochs (5 files, 1 unreadable), 2021-01-01 to 2023-01-01 (2.00 yr)"), s
    assert "East    +10.00 +- 0.00 mm/yr" in s and "North    -5.00 +- 0.00 mm/yr" in s and "Up       +0.00" in s, s


def test_station_series_reads_bernese_crd_files():
    s = b.station_series("TEST 99999M001", "${P}/EXAMPLE/STA/D*.CRD")
    assert "Up       +4.00 +- 0.00 mm/yr" in s, s


def test_station_series_does_not_take_a_longer_name_for_the_station():
    assert "Up       +4.00 +- 0.00 mm/yr" in b.station_series("TEST", "${P}/EXAMPLE/STA/D*.CRD")


def test_station_series_dates_an_estimate_without_epoch_by_the_file_span():
    s = b.station_series("TEST", "${P}/EXAMPLE/SOL0/*.SNX", max_rows=0)
    assert s.startswith("TEST: 3 epochs (3 files), 2021-01-01 to 2023-01-01"), s
    assert "East    +10.0" in s, s


def test_station_series_rejects_a_bad_station_name():
    assert _refused(b.station_series, "../x", "${P}/EXAMPLE/SOL/*.SNX")


if __name__ == "__main__":
    tests = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} checks passed")
