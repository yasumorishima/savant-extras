"""Tests for year_to_year module."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from savant_extras import EmptySavantResponse

from savant_extras.year_to_year import year_to_year

# Shape of the live answer (2026-12-04): year picks the players, so every
# listed player has a value in that season and some lack the earlier one.
SAMPLE_CSV = (
    "name,entity_id,2023,2024,delta_2023_2024\n"
    '"Soto, Juan",665742,0.410,0.425,0.015\n'
    '"Rookie, A",700001,,0.330,\n'
)


def _mock_response(csv_text):
    mock = MagicMock()
    mock.content = csv_text.encode("utf-8")
    mock.raise_for_status = MagicMock()
    return mock


class TestYearToYear:
    @patch("requests.get")
    def test_returns_dataframe(self, mock_get):
        mock_get.return_value = _mock_response(SAMPLE_CSV)
        df = year_to_year(2024)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2

    @patch("requests.get")
    def test_url_contains_year(self, mock_get):
        mock_get.return_value = _mock_response(SAMPLE_CSV)
        year_to_year(2024)
        url = mock_get.call_args[0][0]
        assert "year=2024" in url

    @patch("requests.get")
    def test_player_type_in_url(self, mock_get):
        mock_get.return_value = _mock_response(SAMPLE_CSV)
        year_to_year(2024, player_type="pitcher")
        url = mock_get.call_args[0][0]
        assert "group=Pitcher" in url
        assert "type=xwoba" in url
        assert "type=pitcher" not in url

    def test_invalid_player_type(self):
        with pytest.raises(ValueError):
            year_to_year(2024, player_type="team")

    @patch("requests.get")
    def test_empty_response(self, mock_get):
        with pytest.warns(EmptySavantResponse):
            mock_get.return_value = _mock_response("")
            assert year_to_year(2024).empty


class TestSeasonGuard:
    @patch("requests.get")
    def test_list_of_another_season_raises(self, mock_get):
        # Savant's 2025 list, which it serves when it does not read year=
        csv = (
            "name,entity_id,2024,2025,delta_2024_2025\n"
            '"Soto, Juan",665742,0.425,0.420,-0.005\n'
            '"Rookie, A",700001,,0.330,\n'
        )
        mock_get.return_value = _mock_response(csv)
        with pytest.raises(ValueError, match="qualified in 2024"):
            year_to_year(2024)

    @patch("requests.get")
    def test_requested_season_missing_raises(self, mock_get):
        csv = "name,entity_id,2024,2025\n" '"Soto, Juan",665742,,0.420\n'
        mock_get.return_value = _mock_response(csv)
        with pytest.raises(ValueError):
            year_to_year(2023)

    @patch("requests.get")
    def test_later_full_columns_are_fine(self, mock_get):
        # year=2025 live: 2025 and 2026 are both fully filled
        csv = (
            "name,entity_id,2024,2025,2026\n"
            '"Soto, Juan",665742,0.425,0.420,0.410\n'
            '"Rookie, A",700001,,0.330,0.340\n'
        )
        mock_get.return_value = _mock_response(csv)
        assert len(year_to_year(2025)) == 2

    @patch("requests.get")
    def test_empty_answer_still_only_warns(self, mock_get):
        mock_get.return_value = _mock_response("name,entity_id,2025,2026\n")
        with pytest.warns(UserWarning):
            df = year_to_year(2026)
        assert df.empty
