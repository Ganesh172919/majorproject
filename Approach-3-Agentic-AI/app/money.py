"""Standalone display mapping. The launcher supplies the shared scalar."""
from decimal import Decimal, ROUND_HALF_UP, localcontext
import math
import os

INR_PER_MODEL_UNIT = float(os.getenv('INR_PER_MODEL_UNIT', '83'))
if not math.isfinite(INR_PER_MODEL_UNIT) or INR_PER_MODEL_UNIT <= 0:
    raise ValueError('INR_PER_MODEL_UNIT must be finite and positive')


def format_model_money(value):
    number = Decimal(str(value))
    with localcontext() as context:
        context.prec = max(28, number.adjusted() + 16)
        raw = f'{(number * Decimal(str(INR_PER_MODEL_UNIT))).quantize(Decimal(".01"), rounding=ROUND_HALF_UP):.2f}'
    sign = '-' if raw.startswith('-') else ''
    whole, fraction = raw.lstrip('-').split('.')
    tail, head = whole[-3:], whole[:-3]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return sign + '₹' + ','.join([*groups, tail]) + '.' + fraction
