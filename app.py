from pathlib import Path
from typing import Annotated

from akademtranslit import convert, migration_report, validate
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, JsonValue, model_validator

from catalog import Script, Source, migrate_catalog

app = FastAPI(
    title="Uzbek Alphabet Migration API",
    version="2.1.0",
    description="Prepare Uzbek text and records for the 2026 Latin alphabet.",
)
INDEX = Path(__file__).with_name("index.html")
LAW_URL = "https://www.lex.uz/en/docs/8548754"
Text = Annotated[str, Field(min_length=1, max_length=10_000)]
RecordId = Annotated[str, Field(min_length=1, max_length=120)]


class TextRequest(BaseModel):
    text: Text
    source: Source = "auto"
    target: Script = "latin_2026"


class Record(BaseModel):
    id: RecordId
    text: Text


class MigrationRequest(BaseModel):
    source: Source = "auto"
    target: Script = "latin_2026"
    records: Annotated[list[Record], Field(min_length=1, max_length=100)]

    @model_validator(mode="after")
    def validate_batch(self):
        if len({row.id for row in self.records}) != len(self.records):
            raise ValueError("Record IDs must be unique")
        if sum(len(row.text) for row in self.records) > 100_000:
            raise ValueError("Batch text must not exceed 100,000 characters")
        return self


class Finding(BaseModel):
    start: int
    end: int
    code: str
    suggestion: str | None


class ConvertedRecord(BaseModel):
    id: str
    text: str
    changed: bool
    findings: list[Finding]
    input_findings: list[Finding]
    round_trip: bool | None = None


class MigrationResponse(BaseModel):
    source: Source
    target: Script
    total: int
    changed: int
    needs_review: int
    records: list[ConvertedRecord]


def findings(items):
    return [
        Finding(start=start, end=end, code=code, suggestion=suggestion)
        for start, end, code, suggestion in items
    ]


def convert_text(text: str, source: Source, target: Script) -> str:
    return text if source == target else convert(text, source=source, target=target)


def migrate_record(row: Record, source: Source, target: Script) -> ConvertedRecord:
    if source == "latin_1995" and target == "latin_2026":
        report = migration_report(row.text)
        result = report["result"]
        input_findings = findings(report["check"])
        round_trip = report["round_trip"]
    else:
        result = convert_text(row.text, source, target)
        input_findings = [] if source == "auto" else findings(validate(row.text, source))
        round_trip = None
    return ConvertedRecord(
        id=row.id, text=result, changed=row.text != result,
        findings=findings(validate(result, target)),
        input_findings=input_findings,
        round_trip=round_trip,
    )


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(INDEX)


@app.get("/api/v1/standard")
def standard():
    return {
        "default_target": "latin_2026",
        "signed_on": "2026-10-21",
        "effective_on": "2027-04-22",
        "law": "O‘RQ-1184",
        "source_url": LAW_URL,
    }


@app.post("/api/transliterate", tags=["Compatibility"])
def transliterate(payload: TextRequest):
    return {"text": convert_text(payload.text, payload.source, payload.target)}


@app.post("/api/v1/migrate", response_model=MigrationResponse)
def migrate(payload: MigrationRequest):
    records = [migrate_record(row, payload.source, payload.target) for row in payload.records]
    return MigrationResponse(
        source=payload.source, target=payload.target, total=len(records),
        changed=sum(row.changed for row in records),
        needs_review=sum(bool(row.findings or row.input_findings or row.round_trip is False) for row in records),
        records=records,
    )


class CatalogRequest(BaseModel):
    catalog: dict[str, JsonValue] | list[JsonValue]
    source: Source = "auto"
    target: Script = "latin_2026"
    exclude: Annotated[list[str], Field(max_length=100)] = Field(default_factory=list)


class CatalogResponse(BaseModel):
    catalog: dict[str, JsonValue] | list[JsonValue]
    changed: int
    changed_paths: list[str]


@app.post("/api/v1/catalog", response_model=CatalogResponse, tags=["Localization"])
def migrate_locale_catalog(payload: CatalogRequest):
    try:
        catalog, paths = migrate_catalog(
            payload.catalog, payload.source, payload.target, payload.exclude
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return CatalogResponse(catalog=catalog, changed=len(paths), changed_paths=paths)
