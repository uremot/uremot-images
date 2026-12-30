from datetime import datetime, timedelta

from tides import level, table, turns

DAY = datetime(2026, 6, 12)


def test_high_and_low_water_take_turns():
    kinds = [turn["kind"] for turn in turns(DAY)]
    assert all(a != b for a, b in zip(kinds, kinds[1:]))


def test_a_day_has_three_or_four_turns():
    for i in range(30):
        assert len(turns(DAY + timedelta(days=i))) in (3, 4)


def test_springs_are_larger_than_neaps():
    def ranges(day):
        heights = [turn["metres"] for turn in turns(day)]
        return max(heights) - min(heights)

    month = [ranges(DAY + timedelta(days=i)) for i in range(30)]
    assert max(month) > 1.5 * min(month)


def test_the_page_gets_what_it_draws():
    today = table(DAY + timedelta(hours=9))
    assert today["now"]["metres"] == round(level(DAY + timedelta(hours=9)), 2)
    assert len(today["curve"]) == 145
    assert len(today["week"]) == 7
