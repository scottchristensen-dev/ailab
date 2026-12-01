"""🔒 Lane B wall in the Craft Book: explicit fix wording is never kept as an example."""
from ailab import craft


def test_lane_b_words():
    assert craft._lane_b("make her fully naked") and craft._lane_b("nsfw pose")
    assert not craft._lane_b("move the sign higher and make the letters bigger")
