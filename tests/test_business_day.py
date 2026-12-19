from datetime import date

import pytest

from recap_agent.sessions import last_business_day


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (date(2026, 12, 14), date(2026, 12, 11)),
        (date(2026, 12, 15), date(2026, 12, 14)),
        (date(2026, 12, 18), date(2026, 12, 17)),
        (date(2026, 12, 19), date(2026, 12, 18)),
        (date(2026, 12, 20), date(2026, 12, 18)),
        (date(2027, 1, 1), date(2026, 12, 31)),
    ],
)
def test_last_business_day(today: date, expected: date) -> None:
    assert last_business_day(today) == expected
