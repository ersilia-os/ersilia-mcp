"""Tests for catalog fetching and formatting."""

from unittest.mock import MagicMock, patch

from ersilia_mcp.utils.search_api import (
    format_search_results,
    search_catalog,
)


def test_format_search_results():
    """Test formatting search API results."""
    results = [
        {
            "Identifier": "eos2gth",
            "Slug": "maip-malaria-surrogate",
            "Title": "MAIP distillation: antimalarial potential prediction",
            "score": 12.0,
            "matched_keywords": 'Title: "malaria"(x1)',
        },
        {
            "Identifier": "eos4rta",
            "Slug": "malaria-mmv",
            "Title": "Antimalarial activity (MMV Data)",
            "score": 12.0,
            "matched_keywords": 'Title: "malaria"(x1)',
        },
    ]
    lines = format_search_results(results)
    assert len(lines) == 2
    assert (
        'eos2gth  maip-malaria-surrogate — MAIP distillation: antimalarial potential prediction (score: 12.0, matched: Title: "malaria"(x1))'
        in lines[0]
    )


def test_format_search_results_empty():
    """Test formatting empty search results."""
    lines = format_search_results([])
    assert lines == []


def test_format_search_results_skips_invalid():
    """Test that search results missing required fields are skipped."""
    results = [
        {"Identifier": "eos2gth"},  # missing Slug
        {"Slug": "malaria-mmv"},  # missing Identifier
        {
            "Identifier": "eos4rta",
            "Slug": "malaria-mmv",
            "Title": "Valid result",
            "score": 10.0,
        },
    ]
    lines = format_search_results(results)
    assert len(lines) == 1
    assert "eos4rta" in lines[0]


@patch("ersilia_mcp.utils.search_api.requests.get")
def test_search_catalog_success(mock_get):
    """Test searching catalog when API succeeds."""
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "count": 2,
        "results": [
            {
                "Identifier": "eos2gth",
                "Slug": "maip-malaria-surrogate",
                "Title": "MAIP distillation test",
                "score": 12.0,
                "matched_keywords": 'Title: "malaria"',
            },
            {
                "Identifier": "eos4rta",
                "Slug": "malaria-mmv",
                "Title": "Antimalarial activity test",
                "score": 11.5,
                "matched_keywords": 'Title: "malaria"',
            },
        ],
    }
    mock_get.return_value = mock_response

    output = search_catalog("malaria")

    assert "eos2gth" in output
    assert "eos4rta" in output
    assert "score:" in output
    assert "matched:" in output
    mock_get.assert_called_once()


@patch("ersilia_mcp.utils.search_api.requests.get")
def test_search_catalog_no_results(mock_get):
    """Test search when no results are found."""
    mock_response = MagicMock()
    mock_response.json.return_value = {"count": 0, "results": []}
    mock_get.return_value = mock_response

    output = search_catalog("nonexistent")

    assert "No results found" in output


@patch("ersilia_mcp.utils.search_api.requests.get")
def test_search_catalog_request_failure(mock_get):
    """Test search_catalog when the API request fails."""
    mock_get.side_effect = Exception("Network error")
    output = search_catalog("malaria")
    assert "Search API request failed" in output or "Failed to search catalog" in output


@patch("ersilia_mcp.utils.search_api.requests.get")
def test_search_catalog_sends_limit(mock_get):
    """Test the default limit is small and a caller-supplied limit is clamped."""
    mock_response = MagicMock()
    mock_response.json.return_value = {"count": 0, "results": []}
    mock_get.return_value = mock_response

    search_catalog("malaria")
    assert mock_get.call_args.kwargs["params"]["limit"] == 11

    search_catalog("malaria", limit=500)
    # One result over the limit is requested, to see whether any were left out
    assert mock_get.call_args.kwargs["params"]["limit"] == 51

    search_catalog("malaria", limit=0)
    assert mock_get.call_args.kwargs["params"]["limit"] == 2


def _results(n):
    """Build n result dicts, as the search API returns them."""
    return [
        {"Identifier": f"eos{i:04d}", "Slug": f"slug-{i}", "Title": f"Model {i}"}
        for i in range(n)
    ]


@patch("ersilia_mcp.utils.search_api.requests.get")
def test_search_catalog_notes_when_more_matches_exist(mock_get):
    """Test the output says so when the catalog holds more matches than the limit.

    The API reports its own result count, capped by the limit, so a surplus
    result is the only sign that matches were left out.
    """
    mock_response = MagicMock()
    mock_response.json.return_value = {"count": 4, "results": _results(4)}
    mock_get.return_value = mock_response

    output = search_catalog("malaria", limit=3)
    lines = output.splitlines()

    assert len(lines) == 4
    assert lines[-1].startswith("Showing the first 3 matches")
    # The surplus result is not shown
    assert "eos0003" not in output


@patch("ersilia_mcp.utils.search_api.requests.get")
def test_search_catalog_no_note_when_nothing_was_left_out(mock_get):
    """Test no note is added when the matches fit within the limit."""
    mock_response = MagicMock()
    mock_response.json.return_value = {"count": 3, "results": _results(3)}
    mock_get.return_value = mock_response

    output = search_catalog("malaria", limit=3)

    assert len(output.splitlines()) == 3
    assert "Showing" not in output


@patch("ersilia_mcp.utils.search_api.requests.get")
def test_search_catalog_no_note_for_skipped_results(mock_get):
    """Test a result skipped for a missing field does not look like a truncation.

    Raising the limit would not bring such a result back, so the note would
    only mislead.
    """
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "count": 2,
        "results": [{"Identifier": "eos2gth"}] + _results(1),
    }
    mock_get.return_value = mock_response

    output = search_catalog("malaria", limit=5)

    assert len(output.splitlines()) == 1
    assert "Showing" not in output
