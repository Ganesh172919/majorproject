"""Display-only rupee mapping; checkpoints and preprocessors keep their units."""
from decimal import Decimal, ROUND_HALF_UP, localcontext
from .config import INR_PER_MODEL_UNIT

CLAIM_PROVIDER_FIELDS = ('ClaimAmount', 'PatientIncome', 'PatientAge', 'PatientGender',
    'ProviderSpecialty', 'PatientMaritalStatus', 'PatientEmploymentStatus', 'ClaimType',
    'ClaimSubmissionMethod', 'ClaimDate', 'Cluster')


def units_to_inr(value):
    number = Decimal(str(value))
    with localcontext() as context:
        context.prec = max(28, number.adjusted() + 16)
        return float((number * Decimal(str(INR_PER_MODEL_UNIT))).quantize(Decimal('.01'), rounding=ROUND_HALF_UP))


def format_inr(value):
    number = Decimal(str(value))
    with localcontext() as context:
        context.prec = max(28, number.adjusted() + 16)
        raw = f'{number.quantize(Decimal(".01"), rounding=ROUND_HALF_UP):.2f}'
    sign = '-' if raw.startswith('-') else ''
    whole, fraction = raw.lstrip('-').split('.')
    tail, head = whole[-3:], whole[:-3]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return sign + '₹' + ','.join([*groups, tail]) + '.' + fraction


def format_model_money(value):
    return format_inr(units_to_inr(value))


def provider_claim(claim):
    """Explicit allowlist excludes names, IDs, PIN/state and arbitrary metadata."""
    result = {key: claim[key] for key in CLAIM_PROVIDER_FIELDS if key in claim}
    for key in ('ClaimAmount', 'PatientIncome'):
        if key in result:
            result[key] = units_to_inr(result[key])
    result.update(amount_currency='INR', inr_per_model_unit=INR_PER_MODEL_UNIT)
    return result
