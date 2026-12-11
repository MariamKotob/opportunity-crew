"""Importing a hand-kept tracker workbook. All rows are fictional. No network, no LLM."""

from __future__ import annotations

from pathlib import Path

import pytest
from openpyxl import Workbook
from streamlit.testing.v1 import AppTest

from opportunity_crew.controllers.run_controller import RunPaths, import_excel
from opportunity_crew.services import views
from opportunity_crew.services.importer import channel_of, eligibility_of, years_of
from opportunity_crew.services.store import Store

POSTING_HEADER = [
    "Date Found", "Company", "Job Title", "Job URL", "Source Website", "Location Eligibility",
    "Egypt Eligibility Evidence", "Employment Type", "Experience Required", "Support Channel",
    "Salary", "Key Requirements", "Fit Assessment", "Concerns / Gaps", "Application Status",
    "Notes", "Found By",
]  # fmt: skip
RECRUITER_HEADER = [
    "Date Found", "Recruiter Name", "Title", "Organization", "Why Relevant (public evidence)",
    "Profile / Contact URL", "Status", "Notes", "Connection Note Draft (≤300 chars)",
    "Follow-up Message Draft", "Found By",
]  # fmt: skip


def write_tracker(path: Path, extra_status: str = "Shortlisted") -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Opportunity Tracker"
    ws.append(POSTING_HEADER)
    ws.append([
        "2026-11-29", "ExampleCorp", "Support Engineer", "https://jobs.lever.co/examplecorp/1",
        "Employer board (Lever)", "Egypt listed, remote", "Location reads 'Egypt - Remote'",
        "Full-time", "2+ years in support", "Chat and email", "Not stated",
        "Zendesk; SQL basics", "Strong", "Needs 2 years", "New", "Ask about pay",
        "Agent A (manual run)",
    ])  # fmt: skip
    ws.append([
        "2026-11-30", "Other Ltd", "Help Desk", "https://jobs.lever.co/other/2", "Lever",
        "Remote; countries not stated", "", "", "", "Phone, email and chat", "", "", "",
        "", extra_status, "", "",
    ])  # fmt: skip
    ws.append([None] * len(POSTING_HEADER))  # blank rows are dropped
    rs = wb.create_sheet("Recruiter Outreach")
    rs.append(RECRUITER_HEADER)
    rs.append([
        "2026-11-29", "Nadia Example", "Recruiter", "Example Talent",
        "Posts support roles open to Egypt", "https://www.linkedin.com/in/nadia-example",
        "Draft ready", "No fees seen", "Hello Nadia, short note", "Subject: Hello\n\nLonger",
        "Agent A (scheduled)",
    ])  # fmt: skip
    log = wb.create_sheet("Run Log")
    log.append(["Run Date", "New Roles Added", "To Verify", "New Recruiters", "Notes / Problems"])
    log.append(["2026-11-29", "2", "1", "1", "Board X was down"])
    log.append(["2026-11-29", "0", "0", "0", "Second run"])
    sources = wb.create_sheet("Job Sources")
    sources.append(["Website / Source", "URL", "Active?"])
    sources.append(["Example board", "https://board.example", "Yes"])
    readme = wb.create_sheet("Read Me")
    readme.append(["Tracker", None])
    readme.append(["Purpose", "Track roles"])
    wb.save(path)
    return path


@pytest.fixture
def imported(tmp_path: Path, monkeypatch) -> RunPaths:
    db = tmp_path / "crew.sqlite"
    paths = RunPaths.for_files(db=db)
    write_tracker(paths.tracker)
    monkeypatch.setenv("OPPORTUNITY_CREW_DB", str(db))
    for var in ("PROFILE", "CANDIDATE", "LLM"):
        monkeypatch.delenv(f"OPPORTUNITY_CREW_{var}", raising=False)
    import_excel(paths)
    return paths


def test_rows_become_records_and_every_sheet_is_kept(imported: RunPaths) -> None:
    with Store(imported.db) as store:
        postings = store.list_postings()
        assert [p.posting.company for p in postings] == ["ExampleCorp", "Other Ltd"]
        first, second = postings
        assert first.posting.eligibility == "eligible"
        assert "Egypt - Remote" in (first.posting.eligibility_quote or "")
        assert first.posting.channel == "written"
        assert first.posting.experience_years_min == 2
        assert first.posting.requirements == ["Zendesk", "SQL basics"]
        assert first.posting.found_by == "Agent A (manual run)"
        assert not first.posting.found_by_system  # no documents built as if the system found it
        assert first.workflow_status == "new"
        assert second.posting.eligibility == "to_verify"
        assert second.posting.channel == "phone_first"
        assert second.workflow_status == "shortlisted"  # the sheet's decision is kept

        [rec] = store.list_recruiters()
        assert rec.lead.status == "new" and rec.lead.org == "Example Talent"
        assert [r.run_id for r in store.list_runs()] == [
            "spreadsheet-2026-11-29-1",
            "spreadsheet-2026-11-29-2",
        ]
        tables = views.sheet_tables(store)
        assert {k: len(v) for k, v in tables.items()} == {
            "Opportunity Tracker": 2,
            "Recruiter Outreach": 1,
            "Run Log": 2,
            "Job Sources": 1,
            "Read Me": 1,
        }
        assert tables["Read Me"][0] == {"row": 2, "Tracker": "Purpose", "Detail": "Track roles"}
        sheet = store.sheet_row_for("posting", first.id)
        assert sheet is not None and sheet.data["Fit Assessment"] == "Strong"


def test_import_again_updates_without_copies_and_keeps_app_decisions(imported: RunPaths) -> None:
    with Store(imported.db) as store:
        pid = store.list_postings()[0].id
        store.set_workflow_status(pid, "applied", actor="human")
    write_tracker(imported.tracker, extra_status="Rejected")
    result = import_excel(imported)
    assert result.postings == 2 and not result.skipped
    with Store(imported.db) as store:
        postings = store.list_postings()
        assert len(postings) == 2 and len(store.list_recruiters()) == 1
        assert len(store.list_runs()) == 2 and len(store.list_sheet_rows()) == 7
        assert postings[0].workflow_status == "applied"  # set in the app, not undone
        assert postings[1].workflow_status == "shortlisted"  # not new, so the sheet waits


def test_bad_rows_are_reported_and_still_kept(tmp_path: Path) -> None:
    path = tmp_path / "Opportunity_Tracker.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "Opportunity Tracker"
    ws.append(POSTING_HEADER)
    ws.append(["2026-11-29", "Acme", "Support", "not a url"] + [""] * 13)
    wb.save(path)
    result = import_excel(RunPaths.for_files(db=tmp_path / "crew.sqlite"), path)
    assert result.postings == 0 and "row 2" in result.skipped[0]
    with Store(tmp_path / "crew.sqlite") as store:
        assert len(store.list_sheet_rows("Opportunity Tracker")) == 1


@pytest.mark.parametrize(
    ("location", "evidence", "expected"),
    [
        ("Egypt listed, remote", "Location reads Egypt", "eligible"),
        ("Egypt, remote", "Employer page could not be opened", "to_verify"),
        ("Egypt eligibility unconfirmed", "x", "to_verify"),
        ("Remote - EMEA", "Middle East listed", "to_verify"),
        ("Egypt listed", "", "to_verify"),
    ],
)
def test_eligible_only_with_egypt_and_evidence(location, evidence, expected) -> None:
    assert eligibility_of(location, evidence) == expected


def test_channel_and_years() -> None:
    assert channel_of("Not stated on the posting (likely tickets)") is None
    assert channel_of("Tickets plus incident bridge calls") == "mixed"
    assert channel_of("Slack, email and support tooling") == "written"
    assert years_of("3 to 6 years in technical support") == 3
    assert years_of("No years stated") is None


def test_spreadsheet_page_shows_every_sheet(imported: RunPaths) -> None:
    def script() -> None:
        from opportunity_crew.ui import pages

        pages.spreadsheet_page()

    at = AppTest.from_function(script, default_timeout=30).run()
    assert not at.exception
    assert [t.label for t in at.tabs] == [
        "Opportunity Tracker (2)",
        "Recruiter Outreach (1)",
        "Run Log (2)",
        "Job Sources (1)",
        "Read Me (1)",
    ]
    at.button(key="import_excel").click().run()
    assert not at.exception
    assert any("2 roles, 1 recruiters" in s.value for s in at.success)


def test_recruiters_page_shows_spreadsheet_drafts(imported: RunPaths) -> None:
    def script() -> None:
        from opportunity_crew.ui import pages

        pages.recruiters_page()

    at = AppTest.from_function(script, default_timeout=30).run()
    assert not at.exception
    assert any("Hello Nadia, short note" in c.value for c in at.code)
