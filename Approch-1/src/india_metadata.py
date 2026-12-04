"""Optional administrative context. Never a served-model feature contract."""
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

STATES = json.loads((Path(__file__).resolve().parents[1] / 'knowledge/india/states.json').read_text(encoding='utf-8'))
STATE_CODES = {row['code'] for row in STATES}
METADATA_COLUMNS = ('claim_mode', 'policy_type', 'tpa_name', 'hospital_network_status', 'state_code', 'pin_code')


class IndiaMetadata(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    claim_mode: Literal['Cashless', 'Reimbursement'] | None = None
    policy_type: Literal['Individual', 'Family floater', 'Group', 'Government scheme'] | None = None
    tpa_name: str | None = Field(default=None, max_length=80)
    hospital_network_status: Literal['Network', 'Non-network'] | None = None
    state_code: str | None = None
    pin_code: str | None = Field(default=None, pattern=r'^[1-9][0-9]{5}$')

    @field_validator('state_code')
    @classmethod
    def known_state(cls, value):
        if value is not None and value not in STATE_CODES:
            raise ValueError('Choose a supported state or union territory')
        return value
