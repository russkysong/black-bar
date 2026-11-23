"""Owner-only checks for pytest CI shard helpers (not collected by default)."""
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(_ROOT / "tests"))
from conftest import parse_shard, shard_split  # noqa: E402


@pytest.mark.parametrize("total", [1, 2, 3])
def test_shards_are_disjoint_and_cover_every_test(total):
    items = list(range(17))
    shards = [shard_split(items, k, total)[0] for k in range(1, total + 1)]
    flat = [item for shard in shards for item in shard]
    assert sorted(flat) == items
    assert len(flat) == len(set(flat))


@pytest.mark.parametrize("value", ["0/2", "3/2", "2", "a/b"])
def test_malformed_shard_value_is_rejected(value):
    with pytest.raises(ValueError):
        parse_shard(value)
