"""Shared pytest fixtures for deckbridge unit tests."""

import copy

import pandas as pd
import pytest

from deckbridge.deck.blocks import ChartBlock
from deckbridge.deck.specs import ChartSpec
from deckbridge.themes.default import THEME


@pytest.fixture
def sample_wide_df():
    """Return a small wide-format DataFrame suitable for charts."""
    return pd.DataFrame(
        {
            "quarter": ["Q1", "Q2", "Q3"],
            "revenue": [10, 20, 30],
            "cost": [5, 12, 18],
        }
    )


@pytest.fixture
def sample_long_df():
    """Return a small long-format DataFrame suitable for pivoting."""
    return pd.DataFrame(
        {
            "quarter": ["Q2", "Q2", "Q1", "Q1"],
            "metric": ["A", "B", "A", "B"],
            "value": [20.0, None, 10.0, 15.0],
        }
    )


@pytest.fixture
def sample_scatter_df():
    """Return a numeric DataFrame suitable for scatter charts."""
    return pd.DataFrame(
        {
            "x_val": [1.0, 2.0, 3.0],
            "y_val": [2.0, 4.0, 6.0],
        }
    )


@pytest.fixture
def sample_chart_spec(sample_wide_df):
    """Return a basic wide-format line ChartSpec."""
    return ChartSpec(
        chart_type="line",
        data=sample_wide_df,
        x="quarter",
        y=["revenue", "cost"],
    )


@pytest.fixture
def sample_chart_block(sample_chart_spec):
    """Return a ChartBlock wrapping sample_chart_spec."""
    return ChartBlock(
        chart=sample_chart_spec,
        chart_title="Quarterly Performance",
        chart_subtitle="USD Millions",
        value_axis_title="Amount",
        category_axis_title="Quarter",
    )


@pytest.fixture
def sample_theme():
    """Return a deep copy of the default THEME."""
    return copy.deepcopy(THEME)
