"""Historical cutoff rule of Benchmark_Spec_v2 section 3 (decision cutoff, filing admissibility), as testable code.

Cutoff instant: 23:59:59 America/New_York on the day before the first documented contact. When the contact date is
known only to the month, the cutoff is the last day of the previous month. A filing is admissible for a deal when
  (1) its EDGAR filing date is on or before the cutoff date, and
  (2) its acceptance date-time, read as UTC (the submissions API prints it with a Z suffix) and converted to
      America/New_York, is on or before the cutoff instant, and
  (3) its filing date is inside the window of `years` years ending on the cutoff date.
Both (1) and (2) must hold, so a filing accepted after 17:30 ET (dated the next business day) and a filing whose
acceptance is later than its filing date are both judged by the later of the two dates. This is conservative: the
SEC filing date is not the exact moment the document became public.
"""
import datetime as dt
from zoneinfo import ZoneInfo

ET = ZoneInfo('America/New_York')


def cutoff_from_contact(contact, precision):
    """contact: 'YYYY-MM-DD' (precision 'day' or 'day_on_or_about') or 'YYYY-MM' (precision 'month')."""
    if precision == 'month':
        y, m = map(int, contact[:7].split('-'))
        return dt.date(y, m, 1) - dt.timedelta(days=1)
    if precision in ('day', 'day_on_or_about'):
        return dt.date.fromisoformat(contact) - dt.timedelta(days=1)
    raise ValueError(f'no cutoff for precision {precision!r}')


def cutoff_instant(cutoff_date):
    return dt.datetime.combine(cutoff_date, dt.time(23, 59, 59), tzinfo=ET)


def acceptance_et(acceptance_utc):
    """'2016-03-01T14:12:29.000Z' -> aware datetime in America/New_York."""
    s = acceptance_utc.replace('Z', '+00:00')
    t = dt.datetime.fromisoformat(s)
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return t.astimezone(ET)


def window_start(cutoff_date, years=3):
    try:
        return cutoff_date.replace(year=cutoff_date.year - years) + dt.timedelta(days=1)
    except ValueError:  # Feb 29 cutoff
        return cutoff_date.replace(year=cutoff_date.year - years, day=28) + dt.timedelta(days=1)


def admissible(filing_date, acceptance_utc, cutoff_date, years=3):
    """Return (ok, reason)."""
    fd = dt.date.fromisoformat(filing_date) if isinstance(filing_date, str) else filing_date
    if fd > cutoff_date:
        return False, 'filing_date_after_cutoff'
    if acceptance_utc is None:
        return False, 'acceptance_missing'
    if acceptance_et(acceptance_utc) > cutoff_instant(cutoff_date):
        return False, 'acceptance_after_cutoff'
    if fd < window_start(cutoff_date, years):
        return False, 'before_window'
    return True, 'ok'
