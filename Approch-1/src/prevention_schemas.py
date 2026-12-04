"""Operational evidence contracts. Entity references never become ML features."""
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, field_validator, model_validator

Reference = Annotated[str, Field(min_length=1, max_length=64, pattern=r'^[A-Za-z0-9][A-Za-z0-9_.:-]*$')]
Money = Annotated[Decimal, Field(ge=0, le=1_000_000_000, decimal_places=2, allow_inf_nan=False)]


class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

    @field_validator('*', mode='before')
    @classmethod
    def no_boolean_numbers(cls, value, info):
        if isinstance(value, bool) and info.field_name not in ('include_history',):
            raise ValueError('Boolean values are not claim evidence')
        return value


class ModelContext(Contract):
    age: StrictInt = Field(ge=0, le=120)
    gender: Literal['F', 'M']
    annual_income_inr: Money
    marital_status: Literal['Divorced', 'Married', 'Single', 'Widowed']
    employment_status: Literal['Employed', 'Retired', 'Student', 'Unemployed']
    provider_specialty: Literal['Cardiology', 'General Practice', 'Neurology', 'Orthopedics', 'Pediatrics']
    submission_method: Literal['Online', 'Paper', 'Phone']


class ClaimedItem(Contract):
    service_code: Reference
    quantity: StrictInt = Field(ge=1, le=10_000)
    unit_price_inr: Money
    discount_inr: Money = Decimal('0')
    tax_inr: Money = Decimal('0')

    @model_validator(mode='after')
    def valid_discount(self):
        if self.discount_inr > self.quantity * self.unit_price_inr:
            raise ValueError('Line discount exceeds the line gross amount')
        return self


class OperationalClaim(Contract):
    claim_ref: Reference
    member_ref: Reference
    provider_ref: Reference
    invoice_ref: Reference | None = None
    service_code: Reference | None = None
    service_start: date
    service_end: date
    claim_type: Literal['Emergency', 'Inpatient', 'Outpatient', 'Routine']
    amount_inr: Money
    invoice_total_inr: Money | None = None
    coverage_start: date | None = None
    coverage_end: date | None = None
    claimed_items: list[ClaimedItem] = Field(default_factory=list, max_length=50)
    replaces_claim_ref: Reference | None = None
    model_context: ModelContext | None = None

    @field_validator('claim_ref', 'member_ref', 'provider_ref', 'invoice_ref', 'service_code', 'replaces_claim_ref')
    @classmethod
    def canonical_reference(cls, value):
        return value.upper() if value else value

    @field_validator('service_start', 'service_end', 'coverage_start', 'coverage_end', mode='before')
    @classmethod
    def exact_date(cls, value):
        if value is None or type(value) is date:
            return value
        if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
            raise ValueError('Use an exact YYYY-MM-DD date')
        return value

    @model_validator(mode='after')
    def consistent_dates(self):
        for value in (self.service_start, self.service_end, self.coverage_start, self.coverage_end):
            if value and not 1900 <= value.year <= 2100:
                raise ValueError('Dates must be between 1900 and 2100')
        if self.service_end < self.service_start:
            raise ValueError('Service end precedes its start')
        if (self.coverage_start is None) != (self.coverage_end is None):
            raise ValueError('Supply both coverage dates or neither')
        if self.coverage_start and self.coverage_end < self.coverage_start:
            raise ValueError('Coverage end precedes its start')
        return self


class ScreenRequest(Contract):
    records: list[OperationalClaim] = Field(min_length=1, max_length=100)
    include_history: StrictBool = True

    @model_validator(mode='after')
    def unique_references(self):
        refs = [row.claim_ref for row in self.records]
        if len(refs) != len(set(refs)):
            raise ValueError('Claim references must be unique within an upload')
        return self


class SaveRequest(ScreenRequest):
    request_key: str = Field(min_length=16, max_length=64, pattern=r'^[A-Za-z0-9-]+$')


class ReviewChange(Contract):
    expected_version: StrictInt = Field(ge=1)
    status: Literal['OPEN', 'IN_REVIEW', 'AWAITING_DOCUMENTS', 'ESCALATED', 'RESOLVED']
    note: str = Field(min_length=8, max_length=2000)
    resolution: Literal['CORRECTION_REQUESTED', 'NO_ISSUE_FOUND', 'REFERRED_FOR_INVESTIGATION', 'INSUFFICIENT_EVIDENCE'] | None = None

    @model_validator(mode='after')
    def resolution_contract(self):
        if len(self.note.strip()) < 8:
            raise ValueError('Explain the reviewer action in at least eight characters')
        if (self.status == 'RESOLVED') != (self.resolution is not None):
            raise ValueError('A resolution is required only when resolving a review')
        return self


class ReviewNote(Contract):
    expected_version: StrictInt = Field(ge=1)
    note: str = Field(min_length=8, max_length=2000)

    @field_validator('note')
    @classmethod
    def substantive(cls,value):
        if len(value.strip())<8:raise ValueError('Explain the reviewer note in at least eight characters')
        return value.strip()
