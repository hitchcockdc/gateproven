import json
import shutil
import zipfile
from datetime import date

import pytest
import yaml

from gateproven.__main__ import main
from gateproven.exceptions import load_exceptions, state
from gateproven.pack import check_pack, make_pack
from gateproven.policy import PolicyError, load

from .test_rules import NOW, SAMPLE, SETUP, crossing, finish

WAIVER = {"app": "old-reporting-tool", "rule": "must use the gateway", "reason": "replaced in spring",
          "risk": "spending is not tracked", "approved_by": ["security"],
          "starts": date(2027, 1, 1), "ends": date(2027, 1, 10)}


@pytest.fixture
def pack(tmp_path):
    finish(crossing(tmp_path / "reports"))
    (tmp_path / "waivers").mkdir()
    (tmp_path / "waivers" / "old-tool.yaml").write_text(yaml.safe_dump(WAIVER))
    out = tmp_path / "evidence.zip"
    make_pack([load(SAMPLE)], [SAMPLE], tmp_path / "reports", SETUP, out, tmp_path / "waivers", NOW)
    return out


def rewrite(pack, name, change):
    copy = pack.with_suffix(".new")
    with zipfile.ZipFile(pack) as old, zipfile.ZipFile(copy, "w") as new:
        for item in old.namelist():
            new.writestr(item, change(old.read(item)) if item == name else old.read(item))
    shutil.move(copy, pack)


def test_pack_holds_the_evidence_and_says_what_it_does_not_prove(pack):
    with zipfile.ZipFile(pack) as files:
        text = files.read("README.md").decode()
        assert len([n for n in files.namelist() if n.endswith(".json") and n.startswith("reports/")]) == 6
    assert "Move complete" in text and "does not show that you meet any law" in text
    assert "| 2027-01-10 | EXPIRED |" in text
    assert check_pack(pack) == []


def test_changes_to_a_pack_are_found(pack):
    name = "reports/invoice-extractor/3-shadow.json"
    rewrite(pack, name, lambda data: data.replace(b"600", b"601") + b" ")
    assert check_pack(pack) == [f"{name} was changed"]


def test_a_report_that_contradicts_itself_is_found(tmp_path):
    move = crossing(tmp_path / "reports")
    finish(move, "inventory")
    move.decide("baseline", {"min_requests": 1})
    path = move.folder / "2-baseline.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {"decision": "CLEAR"}))
    out = tmp_path / "evidence.zip"
    make_pack([load(SAMPLE)], [SAMPLE], tmp_path / "reports", SETUP, out, now=NOW)
    assert len(check_pack(out)) == 1


@pytest.mark.parametrize("change", [
    {"ends": None}, {"ends": date(2030, 1, 1)}, {"ends": date(2026, 1, 1)}, {"approved_by": []}, {"reason": ""}])
def test_open_ended_exceptions_are_refused(tmp_path, change):
    (tmp_path / "a.yaml").write_text(yaml.safe_dump(WAIVER | change))
    with pytest.raises(PolicyError):
        load_exceptions(tmp_path)


def test_exception_states():
    assert [state(WAIVER, day) for day in (date(2026, 12, 31), date(2027, 1, 10), date(2027, 1, 11))] == [
        "not started", "open", "EXPIRED"]


def test_status_command_fails_when_a_clear_no_longer_counts(tmp_path, capsys):
    (tmp_path / "policies").mkdir()
    shutil.copy(SAMPLE, tmp_path / "policies")
    from datetime import datetime, timezone
    finish(crossing(tmp_path / "reports", now=datetime.now(timezone.utc)))
    command = ["status", "--policies", str(tmp_path / "policies"), "--reports", str(tmp_path / "reports"), "--setup"]
    assert main([*command, SETUP]) == 0
    assert main([*command, "gateway 2"]) == 1
    assert "the gateway changed" in capsys.readouterr().out
