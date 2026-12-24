import csv
import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest

from postech_lab import analysis
from postech_lab.contracts import DataValidationError, RunExpectation, ThermoSample

FIXTURES = Path(__file__).parent / "fixtures" / "thermo"


@pytest.fixture
def expectation() -> RunExpectation:
    return RunExpectation(400, Decimal("2.0"), 256, 1.0, "a" * 64, Decimal(".005"))


def test_total_energy_normalization(expectation: RunExpectation) -> None:
    samples = analysis.parse_thermo(FIXTURES / "valid.log", expectation)
    result = analysis.analyze_samples(samples, expectation)
    assert result.metrics["max_abs_normalized_energy_change"] == pytest.approx(0.001)
    assert result.metrics["energy_change_slope"] == pytest.approx(0.0005)
    assert result.issues == []


def test_discovery_log_is_compatible_but_mixed_provenance_is_rejected(
    expectation: RunExpectation, tmp_path: Path
) -> None:
    legacy = FIXTURES / "valid.log"
    current = tmp_path / "current.log"
    current.write_text(legacy.read_text().replace("POSTECH_", "DISCOVERY_"))
    assert analysis.parse_thermo(current, expectation) == analysis.parse_thermo(legacy, expectation)
    current.write_text("DISCOVERY_UNITS real\n" + legacy.read_text())
    with pytest.raises(DataValidationError):
        analysis.parse_thermo(current, expectation)


def test_per_atom_energy_is_rejected(expectation: RunExpectation) -> None:
    with pytest.raises(DataValidationError) as error:
        analysis.parse_thermo(FIXTURES / "per_atom.log", expectation)
    assert any(issue.code == "energy_basis" for issue in error.value.issues)


@pytest.mark.parametrize("filename", ["empty.log", "truncated.log", "nonfinite.log"])
def test_empty_truncated_nan_outputs_are_not_success(
    expectation: RunExpectation, filename: str
) -> None:
    with pytest.raises(DataValidationError):
        analysis.parse_thermo(FIXTURES / filename, expectation)


@pytest.mark.parametrize("difference", ["initial_state_hash", "duration"])
def test_mismatched_initial_state_or_duration_blocks_comparison(
    expectation: RunExpectation, difference: str
) -> None:
    first = analysis.analyze_samples(
        [ThermoSample(0, 0, 1, -1000), ThermoSample(400, 2, 1, -999.744)], expectation
    )
    other = (
        replace(expectation, initial_state_hash="b" * 64)
        if difference == "initial_state_hash"
        else replace(expectation, duration=Decimal("4"), steps=800)
    )
    second = analysis.analyze_samples(
        [ThermoSample(0, 0, 1, -1000), ThermoSample(other.steps, float(other.duration), 1, -999)],
        other,
    )
    result = analysis.compare_results([first, second], [expectation, other])
    assert result.issues
    assert result.scientific_verdict == "insufficient_evidence"


def test_identical_energies_allow_zero_drift_without_claiming_superiority(
    expectation: RunExpectation,
) -> None:
    other = replace(expectation, timestep=Decimal(".0025"), steps=800)
    results = [
        analysis.analyze_samples(
            [ThermoSample(0, 0, 1, -1000), ThermoSample(item.steps, 2, 1, -1000)], item
        )
        for item in (expectation, other)
    ]
    assert results[0].metrics["max_abs_normalized_energy_change"] == 0
    compared = analysis.compare_results(results, [expectation, other])
    assert compared.issues == []
    assert compared.scientific_verdict == "insufficient_evidence"


def test_time_step_inconsistency_is_invalid(expectation: RunExpectation) -> None:
    result = analysis.analyze_samples(
        [ThermoSample(0, 0, 1, -1000), ThermoSample(400, 1, 1, -999)], expectation
    )
    assert result.issues
    assert result.metrics == {}


@pytest.mark.parametrize(
    ("large_step_end_energy", "verdict"),
    [
        (-998.976, "supported"),
        (-1000, "not_supported"),
    ],
)
def test_observed_trend_can_support_or_reject_hypothesis(
    expectation: RunExpectation, large_step_end_energy: float, verdict: str
) -> None:
    small = replace(expectation, timestep=Decimal(".0025"), steps=800)
    first = analysis.analyze_samples(
        [ThermoSample(0, 0, 1, -1000), ThermoSample(800, 2, 1, -999.744)], small
    )
    second = analysis.analyze_samples(
        [ThermoSample(0, 0, 1, -1000), ThermoSample(400, 2, 1, large_step_end_energy)], expectation
    )
    result = analysis.compare_results([first, second], [small, expectation])
    assert result.issues == []
    assert result.scientific_verdict == verdict


def test_positive_verdict_cannot_publish_invalid_science(
    expectation: RunExpectation, tmp_path: Path
) -> None:
    result = analysis.analyze_samples(
        [ThermoSample(0, 0, 1, -1000), ThermoSample(400, 1, 1, -999)], expectation
    )
    result.scientific_verdict = "supported"
    with pytest.raises(DataValidationError):
        analysis.write_report(result, tmp_path / "report")
    assert not (tmp_path / "report").exists()


def test_report_preserves_numeric_evidence_and_limits(
    expectation: RunExpectation, tmp_path: Path
) -> None:
    result = analysis.analyze_samples(
        analysis.parse_thermo(FIXTURES / "valid.log", expectation), expectation
    )
    result.evidence_paths = (str(FIXTURES / "valid.log"),)
    files = analysis.write_report(result, tmp_path / "report")
    assert {"metrics.csv", "validation.json", "report.md", "energy.png", "temperature.png"} <= {
        path.name for path in files
    }
    with (tmp_path / "report" / "metrics.csv").open() as stream:
        metrics = {row["metric"]: float(row["value"]) for row in csv.DictReader(stream)}
    assert metrics["max_abs_normalized_energy_change"] == pytest.approx(0.001)
    verdict = json.loads((tmp_path / "report" / "validation.json").read_text())
    assert verdict["scientific_verdict"] == "insufficient_evidence"
    assert verdict["issues"] == []
