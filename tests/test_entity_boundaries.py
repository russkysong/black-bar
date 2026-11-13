"""Boundary regressions for addresses, organizations and Korean names."""

from redactor.config import Settings
from redactor.detection.engine import build_engine
from redactor.models import Category


def _detect(text, category):
    engine = build_engine(
        "deterministic", Settings(gliner_enabled=False, presidio_enabled=False)
    )
    return [s.text for s in engine.detect(text) if s.category is category]


def test_korean_road_address_keeps_floor_and_unit():
    text = (
        "Send the originals to 광주광역시 북구 무등로 204, 9층 902호.\n"
        "Copies go to 울산광역시 남구 삼산로 17, 비동 1203호 by courier.\n"
        "Storage: 대구광역시 수성구 달구벌대로 2450, 4층"
    )
    assert _detect(text, Category.ADDRESS) == [
        "광주광역시 북구 무등로 204, 9층 902호",
        "울산광역시 남구 삼산로 17, 비동 1203호",
        "대구광역시 수성구 달구벌대로 2450, 4층",
    ]


def test_korean_road_address_does_not_take_following_prose():
    text = "본점은 대구광역시 수성구 달구벌대로 2450, 행동 강령은 별지로 정한다."
    assert _detect(text, Category.ADDRESS) == ["대구광역시 수성구 달구벌대로 2450"]
