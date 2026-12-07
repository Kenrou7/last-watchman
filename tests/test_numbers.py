"""Formato corto de cantidades grandes."""

import pytest

from game.ui.numbers import compact


@pytest.mark.parametrize(
    ("amount", "text"),
    [
        (0, "0"),
        (99_999, "99999"),
        (100_000, "100k"),
        (2_500_000, "2.5M"),
        (999_960_000, "1B"),  # no "1000M"
        (243_086_534_597, "243.1B"),
        (7 * 10**12, "7T"),
        (10**18, "1.00e+18"),
    ],
)
def test_compact(amount, text):
    assert compact(amount) == text


def test_huge_amounts_stay_short():
    assert len(compact(10**200)) <= 9


def test_negative_amount_fails():
    with pytest.raises(ValueError, match="negativa"):
        compact(-1)
