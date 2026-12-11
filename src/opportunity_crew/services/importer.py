"""Import a hand-kept tracker workbook (data/Opportunity_Tracker.xlsx) into the store.

This is a one-way import of rows that people and other agents wrote before this system ran.
It is not the read-only export, and nothing is ever written back to the workbook.

Every row of every sheet is kept as it was (`sheet_rows`), so no column is lost. Rows of the
three sheets the app knows become real records:

- "Opportunity Tracker" rows become postings, so they can be shortlisted in the app.
- "Recruiter Outreach" rows become recruiters with status "new": a person still checks them.
- "Run Log" rows become run log entries.

Provenance is kept: found_by is the sheet's "Found By" text, never this system's prefix, so the
system does not build documents for them as if it had found and verified them itself.
Eligibility is "eligible" only where the eligibility column names Egypt and the evidence column
gives the wording; everything else stays "to_verify". Re-running the import updates the same
records instead of adding copies, and keeps any status a person changed in the app.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from pydantic import ValidationError

from opportunity_crew.models.config import Channel, Eligibility
from opportunity_crew.models.posting import VerifiedPosting
from opportunity_crew.models.recruiter import RecruiterChecks, RecruiterLead
from opportunity_crew.models.run import RunReport
from opportunity_crew.services.store import SheetRow, Store, WorkflowStatus

POSTINGS_SHEET = "Opportunity Tracker"
RECRUITERS_SHEET = "Recruiter Outreach"
RUNS_SHEET = "Run Log"
IMPORT_FLAG = "from spreadsheet"
UNKNOWN_FINDER = "spreadsheet (finder not recorded)"

# The tracker's own status words, mapped to the app's workflow statuses.
_WORKFLOW = {
    "shortlisted": "shortlisted",
    "applied": "applied",
    "interview": "interview",
    "interviewing": "interview",
    "offer": "offer",
    "rejected": "rejected",
    "archived": "archived",
    "closed": "archived",
}
_PHONE = ("phone", "call", "video")
_WRITTEN = ("chat", "email", "ticket", "written", "slack", "github", "whatsapp", "inbox")
_YEARS = re.compile(r"(\d+(?:\.\d+)?)\s*(?:\+|to\s+\d+)?\s*years", re.IGNORECASE)


@dataclass
class ImportResult:
    workbook: Path
    sheets: dict[str, int] = field(default_factory=dict)
    postings: int = 0
    recruiters: int = 0
    runs: int = 0
    skipped: list[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = [
            f"Imported {self.workbook.name}: {self.postings} roles, {self.recruiters} "
            f"recruiters, {self.runs} run log rows.",
            "Rows kept per sheet: " + ", ".join(f"{k} {v}" for k, v in self.sheets.items()),
        ]
        lines += [f"Skipped: {s}" for s in self.skipped]
        return "\n".join(lines)


# Reading the workbook -----------------------------------------------------------------------


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return (
            value.date().isoformat() if value.time() == datetime.min.time() else value.isoformat()
        )
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _header(cells: Iterable[Any]) -> list[str]:
    names: list[str] = []
    for i, cell in enumerate(cells, start=1):
        name = _text(cell) or ("Detail" if i == 2 else f"Column {i}")
        while name in names:
            name += " (2)"
        names.append(name)
    return names


def read_sheets(path: Path) -> dict[str, list[tuple[int, dict[str, str]]]]:
    """Every non-empty row of every sheet, as (row number, column name to text)."""
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        out: dict[str, list[tuple[int, dict[str, str]]]] = {}
        for ws in wb.worksheets:
            rows = ws.iter_rows(values_only=True)
            first = next(rows, None)
            if first is None:
                out[ws.title] = []
                continue
            header = _header(first)
            kept = []
            for row_no, values in enumerate(rows, start=2):
                data = {h: _text(v) for h, v in zip(header, values, strict=False)}
                data = {k: v for k, v in data.items() if v}
                if data:
                    kept.append((row_no, data))
            out[ws.title] = kept
        return out
    finally:
        wb.close()


# Mapping rows to records --------------------------------------------------------------------


def _found_at(text: str) -> datetime:
    try:
        return datetime.fromisoformat(text[:10]).replace(tzinfo=UTC)
    except ValueError:
        return datetime.now(UTC)


def channel_of(text: str) -> Channel | None:
    """The support channel from the tracker's free text, or None when it is not stated."""
    low = text.lower()
    if not low or low.startswith("not stated"):
        return None
    phone = any(w in low for w in _PHONE)
    written = any(w in low for w in _WRITTEN)
    if phone and low.startswith("phone"):
        return "phone_first"
    if phone:
        return "mixed"
    return "written" if written else None


_DOUBT = re.compile(
    r"not stated|unconfirmed|to verify|unverified|not verified|not independently|could not"
)


def eligibility_of(location: str, evidence: str) -> Eligibility:
    """Eligible only when the eligibility column names Egypt, evidence says why, and neither
    column says the claim is unverified."""
    if "egypt" not in location.lower() or not evidence:
        return "to_verify"
    if _DOUBT.search(location.lower()) or _DOUBT.search(evidence.lower()):
        return "to_verify"
    return "eligible"


def years_of(text: str) -> float | None:
    match = _YEARS.search(text)
    return float(match.group(1)) if match else None


def posting_from_row(data: dict[str, str]) -> VerifiedPosting:
    location = data.get("Location Eligibility", "")
    evidence = data.get("Egypt Eligibility Evidence", "")
    eligibility = eligibility_of(location, evidence)
    quote = "; ".join(x for x in (location, evidence) if x) or None
    experience = data.get("Experience Required", "")
    requirements = [r.strip() for r in data.get("Key Requirements", "").split(";") if r.strip()]
    return VerifiedPosting(
        url=data["Job URL"],
        title=data["Job Title"],
        company=data["Company"],
        source=data.get("Source Website") or "spreadsheet",
        status="live",
        eligibility=eligibility,
        eligibility_quote=quote,
        employment_type=data.get("Employment Type") or None,
        experience_required=experience or None,
        experience_years_min=years_of(experience),
        channel=channel_of(data.get("Support Channel", "")),
        salary_text=data.get("Salary") or None,
        flags=[IMPORT_FLAG],
        requirements=requirements,
        found_by=data.get("Found By") or UNKNOWN_FINDER,
        found_at=_found_at(data.get("Date Found", "")),
    )


def recruiter_from_row(data: dict[str, str]) -> RecruiterLead:
    return RecruiterLead(
        name=data.get("Recruiter Name") or "Not named",
        title=data.get("Title", ""),
        org=data["Organization"],
        profile_url=data["Profile / Contact URL"],
        contact_method=data.get("Published Contact Method", ""),
        why_relevant=data.get("Why Relevant (public evidence)", ""),
        checks=RecruiterChecks(notes=data.get("Notes", "")),
        status="new",
        found_by=data.get("Found By") or UNKNOWN_FINDER,
        found_at=_found_at(data.get("Date Found", "")),
    )


def _count(text: str) -> int:
    try:
        return int(float(text))
    except ValueError:
        return 0


def run_from_row(data: dict[str, str], run_id: str) -> RunReport:
    notes = data.get("Notes / Problems", "")
    return RunReport(
        run_id=run_id,
        started_at=_found_at(data.get("Run Date", "")),
        counts={
            "listed": _count(data.get("New Roles Added", "")),
            "to_verify": _count(data.get("To Verify", "")),
            "recruiters_checked": _count(data.get("New Recruiters", "")),
        },
        problems=[notes] if notes else [],
    )


# The import ---------------------------------------------------------------------------------


def _workflow(text: str) -> WorkflowStatus | None:
    return _WORKFLOW.get(text.strip().lower())  # type: ignore[return-value]


def import_tracker(store: Store, path: Path) -> ImportResult:
    """Import every sheet of the workbook into the store. Safe to run again."""
    path = Path(path)
    sheets = read_sheets(path)
    result = ImportResult(workbook=path, sheets={k: len(v) for k, v in sheets.items()})
    kept: list[SheetRow] = []

    with store.transaction():
        for sheet, rows in sheets.items():
            run_dates: dict[str, int] = {}
            for row_no, data in rows:
                kind, record_id = None, None
                where = f"{sheet} row {row_no}"
                try:
                    if sheet == POSTINGS_SHEET and data.get("Job URL"):
                        kind, record_id = "posting", _import_posting(store, data)
                        result.postings += 1
                    elif sheet == RECRUITERS_SHEET and data.get("Profile / Contact URL"):
                        kind, record_id = "recruiter", _import_recruiter(store, data)
                        result.recruiters += 1
                    elif sheet == RUNS_SHEET and data.get("Run Date"):
                        day = data["Run Date"][:10]
                        run_dates[day] = run_dates.get(day, 0) + 1
                        store.add_run(run_from_row(data, f"spreadsheet-{day}-{run_dates[day]}"))
                        kind, result.runs = "run", result.runs + 1
                except (ValidationError, KeyError, ValueError) as exc:
                    result.skipped.append(f"{where}: {str(exc).splitlines()[0]}")
                    kind, record_id = None, None
                kept.append(
                    SheetRow(
                        workbook=path.name,
                        sheet=sheet,
                        row_no=row_no,
                        kind=kind,
                        record_id=record_id,
                        data=data,
                    )
                )
        store.replace_sheet_rows(path.name, kept)
    return result


def _import_posting(store: Store, data: dict[str, str]) -> int:
    posting_id = store.upsert_posting(posting_from_row(data))
    wanted = _workflow(data.get("Application Status", ""))
    stored = store.get_posting(posting_id)
    # The sheet records a person's decision; never undo one made since in the app.
    if wanted and stored and stored.workflow_status == "new":
        store.set_workflow_status(posting_id, wanted, actor="human")
    return posting_id


def _import_recruiter(store: Store, data: dict[str, str]) -> int:
    recruiter_id = store.upsert_recruiter(recruiter_from_row(data))
    status = data.get("Status", "").lower()
    stored = store.get_recruiter(recruiter_id)
    if stored and stored.lead.status == "new":
        if "contacted" in status:
            store.set_recruiter_status(recruiter_id, "contacted", actor="human")
        elif "rejected" in status:
            store.set_recruiter_status(recruiter_id, "rejected", actor="human")
    return recruiter_id
