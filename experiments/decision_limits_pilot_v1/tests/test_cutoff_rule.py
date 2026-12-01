import datetime as dt
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from cutoff_rule import acceptance_et, admissible, cutoff_from_contact, window_start  # noqa: E402

D = dt.date


def test_cutoff_day_and_month():
    assert cutoff_from_contact('2024-01-17', 'day') == D(2024, 1, 16)
    assert cutoff_from_contact('2022-09-02', 'day_on_or_about') == D(2022, 9, 1)
    assert cutoff_from_contact('2020-10', 'month') == D(2020, 9, 30)     # Mirati: NDA in October 2020
    assert cutoff_from_contact('2024-03', 'month') == D(2024, 2, 29)     # leap year
    assert cutoff_from_contact('2023-01-01', 'day') == D(2022, 12, 31)   # year boundary


def test_unknown_precision_rejected():
    try:
        cutoff_from_contact('2020', 'year')
    except ValueError:
        return
    raise AssertionError('year precision must not yield a cutoff')


def test_utc_to_et_standard_and_daylight():
    assert acceptance_et('2016-01-04T22:28:27.000Z').isoformat() == '2016-01-04T17:28:27-05:00'   # EST
    assert acceptance_et('2016-07-01T21:30:00.000Z').isoformat() == '2016-07-01T17:30:00-04:00'   # EDT


def test_dst_spring_forward_night():
    # 2023-03-12 02:00 EST -> 03:00 EDT. 03:30Z on Mar 13 is 23:30 EDT on Mar 12: inside a Mar 12 cutoff.
    assert admissible('2023-03-12', '2023-03-13T03:30:00.000Z', D(2023, 3, 12)) == (True, 'ok')
    # 04:30Z on Mar 13 is 00:30 EDT Mar 13: after the cutoff instant even though dated Mar 12.
    assert admissible('2023-03-12', '2023-03-13T04:30:00.000Z', D(2023, 3, 12)) == (False, 'acceptance_after_cutoff')


def test_dst_fall_back_night():
    # 2023-11-05 back to EST. 04:59Z on Nov 6 is 23:59 EST Nov 5.
    assert admissible('2023-11-05', '2023-11-06T04:59:00.000Z', D(2023, 11, 5)) == (True, 'ok')
    assert admissible('2023-11-05', '2023-11-06T05:00:00.000Z', D(2023, 11, 5)) == (False, 'acceptance_after_cutoff')


def test_after_1730_friday_dated_monday():
    # Accepted Friday 2023-07-28 18:10 EDT, EDGAR filing date Monday 2023-07-31. Cutoff Saturday 2023-07-29.
    assert admissible('2023-07-31', '2023-07-28T22:10:00.000Z', D(2023, 7, 29)) == (False, 'filing_date_after_cutoff')
    # Same filing with cutoff on the Monday is admissible.
    assert admissible('2023-07-31', '2023-07-28T22:10:00.000Z', D(2023, 7, 31)) == (True, 'ok')


def test_acceptance_later_than_filing_date():
    # One of the 86 anomalies: filing date before acceptance. The later acceptance governs.
    assert admissible('2021-06-30', '2021-07-02T14:00:00.000Z', D(2021, 6, 30)) == (False, 'acceptance_after_cutoff')


def test_window():
    c = D(2023, 7, 31)
    assert window_start(c) == D(2020, 8, 1)
    assert admissible('2020-08-01', '2020-08-01T14:00:00.000Z', c) == (True, 'ok')
    assert admissible('2020-07-31', '2020-07-31T14:00:00.000Z', c) == (False, 'before_window')
    assert window_start(D(2024, 2, 29)) == D(2021, 3, 1)


def test_missing_acceptance_is_excluded():
    assert admissible('2022-01-03', None, D(2022, 6, 1)) == (False, 'acceptance_missing')
