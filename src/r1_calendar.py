"""US federal holiday calendar for FRED business-day grid (R1 S2).
FRED daily series publish on business days excluding US federal holidays;
a holiday is an EXPECTED absence, not a data gap. Pre-eval eligibility fix
(deviation q1-s2-business-calendar): strict Mon-Fri grid treated holidays
as gaps and left S2 dev with 5 tasks / 2 clusters, contradicting the plan's
~59 eval-month projection. Holiday-aware grid restores the intended rule
"business days without gaps" (gap = missing observation on a day FRED
should have published). Eval outcomes NOT opened at fix time.
"""
from __future__ import annotations
from datetime import date, timedelta


def _nth_weekday(y, m, weekday, n):
    d = date(y, m, 1)
    off = (weekday - d.weekday()) % 7
    return d + timedelta(days=off + 7 * (n - 1))


def _last_weekday(y, m, weekday):
    d = date(y, m + 1, 1) - timedelta(days=1) if m < 12 else date(y, 12, 31)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d):
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def us_federal_holidays(year):
    hs = set()
    hs.add(_observed(date(year, 1, 1)))            # New Year
    if year >= 1986:
        hs.add(_nth_weekday(year, 1, 0, 3))        # MLK (3rd Mon Jan)
    hs.add(_nth_weekday(year, 2, 0, 3))            # Presidents (3rd Mon Feb)
    hs.add(_last_weekday(year, 5, 0))              # Memorial (last Mon May)
    if year >= 2021:
        hs.add(_observed(date(year, 6, 19)))       # Juneteenth
    hs.add(_observed(date(year, 7, 4)))            # Independence
    hs.add(_nth_weekday(year, 9, 0, 1))            # Labor (1st Mon Sep)
    hs.add(_nth_weekday(year, 10, 0, 2))           # Columbus (2nd Mon Oct)
    hs.add(_observed(date(year, 11, 11)))          # Veterans
    hs.add(_nth_weekday(year, 11, 3, 4))           # Thanksgiving (4th Thu Nov)
    hs.add(_observed(date(year, 12, 25)))          # Christmas
    # New Year observed Dec 31 of prior year when Jan 1 is Saturday
    if date(year + 1, 1, 1).weekday() == 5:
        hs.add(date(year, 12, 31))
    return {d.isoformat() for d in hs}


def is_business_day(d, holidays):
    return d.weekday() < 5 and d.isoformat() not in holidays


def next_business_day(d, holidays):
    d += timedelta(days=1)
    while not is_business_day(d, holidays):
        d += timedelta(days=1)
    return d


def holidays_for_range(d0, d1):
    hs = set()
    for y in range(d0.year - 1, d1.year + 2):
        hs |= us_federal_holidays(y)
    return hs