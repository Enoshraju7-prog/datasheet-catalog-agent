"""Automation: a zip from outside goes in, a checked catalog comes out, and the agent switches to it only when safe.
No AI and no datasheets needed: the tests make their own PDFs and zips."""
import zipfile

from catalog.intake import intake
from make_pdf import make_pdf

from agent import ingest, tools

H = ["Spec type", "Attribute", "Value"]


def _zip(tmp_path):
    a = make_pdf(tmp_path / "A_Box_datasheet.pdf", "A Box", ["A fanless box."],
                 tables=[[H, ["General", "Device Type", "System-on-Module"], ["Power", "Power Envelope", "10–20 W"]]])
    b = make_pdf(tmp_path / "B_Box_datasheet.pdf", "B Box", ["Another box."],
                 tables=[[H, ["General", "Device Type", "System-on-Module"], ["Power", "Power Envelope", "7–15 W"],
                          ["I/O", "Radar Interface", "2x CAN-FD"]]])
    brief = make_pdf(tmp_path / "brief.pdf", "A Brochure", ["Only prose."])
    z = tmp_path / "in.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.write(a, "sheets/A_Box_datasheet.pdf")
        zf.write(a, "sheets/A_Box_datasheet (1).pdf")       # same bytes: a duplicate
        zf.write(b, "B_Box_datasheet.pdf")
        zf.write(brief, "brief.pdf")                         # unknown layout: skipped and reported
        zf.writestr("../../evil_datasheet.pdf", a.read_bytes())
        zf.writestr("notes.txt", "hello")
        zf.writestr("fake.pdf", "not a pdf")
        zf.writestr("__MACOSX/._A_Box.pdf", "junk")
    return z


def test_zip_intake_keeps_real_pdfs_and_explains_every_file_left_out(tmp_path):
    run = intake(_zip(tmp_path), tmp_path / "batches")
    assert sorted(run.accepted) == ["A_Box_datasheet.pdf", "B_Box_datasheet.pdf", "brief.pdf"]
    why = dict(run.rejected)
    assert "duplicate" in why["sheets/A_Box_datasheet (1).pdf"]      # the original name is the one kept
    assert "unsafe path" in why["../../evil_datasheet.pdf"]
    assert why["notes.txt"] == "not a PDF" and "no %PDF header" in why["fake.pdf"]
    assert not (tmp_path / "evil_datasheet.pdf").exists() and not any(tmp_path.parent.glob("evil*"))
    assert run.catalog.skipped == ["brief.pdf"] and len(run.catalog.sheets) == 2
    assert {p.name for p in run.csvs} == {"catalog.csv", "facts.csv", "relations.csv", "review.csv", "fields.csv"}
    assert "B Box" in (run.folder / "csv" / "catalog.csv").read_text(encoding="utf-8-sig")
    again = intake(_zip(tmp_path), tmp_path / "batches")          # same zip -> same batch, same catalog
    assert again.folder == run.folder and again.fingerprint == run.fingerprint


def test_checks_pass_and_activation_switches_the_tools_without_a_restart(tmp_path, monkeypatch):
    run = intake(_zip(tmp_path), tmp_path / "batches")
    assert ingest.check(run) == []
    monkeypatch.delenv("CATALOG_PATH", raising=False)
    monkeypatch.setattr(tools, "ACTIVE", tmp_path / "active_catalog.txt")
    assert "Jetson TX2" in tools._load()["facts"]                  # the committed catalog
    ingest.activate(run.xlsx)
    assert sorted(tools._load()["facts"]) == ["A Box", "B Box"]    # same process, new catalog
    assert tools.get_product("B Box")["values"]["power_max"]["value"] == 15
    src = tools.get_source("B Box", "Radar Interface")              # a printed name not in the registry yet
    assert src["value"] == "2x CAN-FD" and src["page"] == 1 and "not a catalog column yet" in src["note"]
    assert tools.get_source("B Box", "power envelope max (w)")["value"] == 15   # a column's label works too
    assert "not stated" in tools.get_source("B Box", "CUDA cores")["result"]
    tools.ACTIVE.unlink()
    assert "Jetson TX2" in tools._load()["facts"]                  # reset


def test_generated_questions_come_from_the_catalog_itself(tmp_path):
    run = intake(_zip(tmp_path), tmp_path / "batches")
    qs = ingest.questions(run.xlsx, 5)
    assert {q["values"][0] for q in qs if "values" in q} <= {"10", "20", "7", "15"}
    assert all(q["file"].endswith(".pdf") for q in qs if "values" in q)
