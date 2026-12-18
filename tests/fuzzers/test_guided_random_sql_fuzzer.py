import sys
from unittest.mock import MagicMock, patch

from pirebok.fuzzers import FuzzerBuilder


def _make_mock_metamaska(side_effect):
    mock_module = MagicMock()
    mock_inner = MagicMock()
    mock_class = MagicMock()
    mock_instance = MagicMock()
    mock_instance.form.side_effect = side_effect
    mock_class.return_value = mock_instance
    mock_inner.Metamaska = mock_class
    mock_module.metamaska = mock_inner
    return {
        "metamaska": mock_module,
        "metamaska.metamaska": mock_inner,
    }


def test_finds_better_payload() -> None:
    call_count = 0

    def form_side_effect(payload: str, flag: bool) -> tuple[str, float]:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return ("sqli", 0.9)
        return ("sqli", 0.3)

    mocks = _make_mock_metamaska(form_side_effect)
    with patch.dict(sys.modules, mocks):
        fuzzer = (
            FuzzerBuilder()
            .choice("GuidedRandomSqlFuzzer")
            .threshold(0.5)
            .max_rounds(1)
            .round_size(5)
            .build()
        )
        with patch.object(
            type(fuzzer),
            "_mutation_round",
            return_value={"aDmIn'/**/OR/**/1=1#"},
        ):
            result = fuzzer.fuzz("admin' OR 1=1#")

    assert result == "aDmIn'/**/OR/**/1=1#"


def test_returns_original_when_no_improvement() -> None:
    def form_side_effect(payload: str, flag: bool) -> tuple[str, float]:
        return ("sqli", 0.9)

    mocks = _make_mock_metamaska(form_side_effect)
    with patch.dict(sys.modules, mocks):
        fuzzer = (
            FuzzerBuilder()
            .choice("GuidedRandomSqlFuzzer")
            .threshold(0.5)
            .max_rounds(2)
            .round_size(5)
            .build()
        )
        result = fuzzer.fuzz("admin' OR 1=1#")

    assert result == "admin' OR 1=1#"


def test_stops_at_threshold() -> None:
    call_count = 0

    def form_side_effect(payload: str, flag: bool) -> tuple[str, float]:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return ("sqli", 0.9)
        return ("sqli", 0.1)

    mocks = _make_mock_metamaska(form_side_effect)
    with patch.dict(sys.modules, mocks):
        fuzzer = (
            FuzzerBuilder()
            .choice("GuidedRandomSqlFuzzer")
            .threshold(0.5)
            .max_rounds(100)
            .round_size(5)
            .build()
        )
        result = fuzzer.fuzz("admin' OR 1=1#")

    assert isinstance(result, str)
    assert call_count < 100 * 5 + 1
