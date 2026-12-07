import pytest

from core.river_client import check_river_connection


def test_empty_api_key_is_rejected():
    with pytest.raises(ValueError, match="River API key is empty"):
        check_river_connection(" ")
