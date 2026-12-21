"""dry_summary parses GNU time -v output and refuses logs without start_commit/manifest_sha."""
from tools.estimate import dry_summary as d

GOOD = ("LAUNCH B_s0 start_commit=" + "a" * 40 + " manifest_sha=" + "b" * 64 + " cap=0.01\n"
        "\tElapsed (wall clock) time (h:mm:ss or m:ss): 1:02.50\n\tMaximum resident set size (kbytes): 2048\n")


def test_parse_and_refuse(tmp_path):
    (tmp_path / "B_s0.log").write_text(GOOD)
    r = d.parse(str(tmp_path / "B_s0.log"))
    assert r["wall_s"] == 62.5 and r["peak_rss_kb"] == 2048 and r["start_commit"] == "a" * 40
    assert d.main([str(tmp_path)]) == 0
    (tmp_path / "P_s0.log").write_text(GOOD.replace("manifest_sha=", "x="))
    assert d.main([str(tmp_path)]) == 1
