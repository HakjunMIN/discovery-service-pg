import csv
import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import asdict, replace
from decimal import Decimal
from pathlib import Path
from typing import Any

from .contracts import (
    AnalysisResult,
    DataValidationError,
    ResultSeries,
    RunExpectation,
    ThermoSample,
    ValidationIssue,
)


def _sample_issues(
    samples: Sequence[ThermoSample], expected: RunExpectation
) -> list[ValidationIssue]:
    if (
        expected.energy_basis != "total"
        or expected.atoms <= 0
        or not math.isfinite(expected.epsilon)
        or expected.epsilon <= 0
        or not expected.duration.is_finite()
        or expected.duration <= 0
        or not expected.timestep.is_finite()
        or expected.timestep <= 0
        or expected.steps <= 0
    ):
        return [ValidationIssue("expectation", "전체 에너지·단위·양의 실행 조건이 필요합니다.")]
    if len(samples) < 2:
        return [ValidationIssue("missing_samples", "시작과 종료를 포함한 수치 자료가 없습니다.")]
    if any(
        not all(math.isfinite(value) for value in (item.time, item.temperature, item.total_energy))
        for item in samples
    ):
        return [ValidationIssue("nonfinite", "NaN 또는 Inf가 포함되어 있습니다.")]
    issues = []
    tolerance = max(1e-10, float(expected.duration) * 1e-9)
    if (
        samples[0].step != 0
        or abs(samples[0].time) > tolerance
        or samples[-1].step != expected.steps
        or not math.isclose(
            samples[-1].time, float(expected.duration), abs_tol=tolerance, rel_tol=0
        )
    ):
        issues.append(ValidationIssue("incomplete", "시작·종료 step 또는 물리 시간이 다릅니다."))
    if any(
        right.step <= left.step or right.time <= left.time
        for left, right in zip(samples, samples[1:], strict=False)
    ):
        issues.append(ValidationIssue("ordering", "step과 시간이 단조 증가해야 합니다."))
    if any(
        item.temperature < 0
        or item.step < 0
        or not math.isclose(
            item.time, item.step * float(expected.timestep), abs_tol=tolerance, rel_tol=0
        )
        for item in samples
    ):
        issues.append(ValidationIssue("time_step", "온도 또는 step×dt와 시간이 일치하지 않습니다."))
    return issues


def parse_thermo(path: Path, expectation: RunExpectation) -> list[ThermoSample]:
    lines = [line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines()]
    evidence = str(path)
    issues: list[ValidationIssue] = []
    legacy = any(line.startswith("POSTECH_") for line in lines)
    if legacy and any(line.startswith("DISCOVERY_") for line in lines):
        raise DataValidationError(
            [ValidationIssue("mixed_markers", "서로 다른 버전의 로그 표식이 섞였습니다.", evidence)]
        )
    prefix = "POSTECH" if legacy else "DISCOVERY"
    markers = {
        f"{prefix}_ENERGY_BASIS": ("total", "energy_basis"),
        f"{prefix}_UNITS": ("lj", "units"),
        f"{prefix}_INITIAL_STATE_SHA256": (expectation.initial_state_hash, "initial_state_hash"),
    }
    for marker, (expected, code) in markers.items():
        values = [line[len(marker) + 1 :] for line in lines if line.startswith(marker + " ")]
        if values != [expected]:
            issues.append(ValidationIssue(code, f"{marker}가 없거나 일치하지 않습니다.", evidence))
    if issues:
        raise DataValidationError(issues)
    samples: list[ThermoSample] = []
    columns: dict[str, int] = {}
    inside = False
    completed = False
    for line in lines:
        tokens = line.split()
        if tokens and tokens[0] == "Step":
            if columns or not {"Step", "Time", "Atoms", "Temp", "TotEng"} <= set(tokens):
                raise DataValidationError(
                    [
                        ValidationIssue(
                            "thermo_header", "단일 표준 thermo 구간이 필요합니다.", evidence
                        )
                    ]
                )
            columns = {name: index for index, name in enumerate(tokens)}
            inside = True
        elif line.startswith("Loop time of "):
            completed = True
            inside = False
        elif line.startswith("ERROR:"):
            issues.append(ValidationIssue("lammps_error", line, evidence))
        elif inside and tokens and not line.startswith("WARNING:"):
            try:
                if len(tokens) != len(columns):
                    raise ValueError("thermo column count mismatch")
                if int(tokens[columns["Atoms"]]) != expectation.atoms:
                    issues.append(ValidationIssue("atoms", "입자 수가 다릅니다.", evidence))
                samples.append(
                    ThermoSample(
                        int(tokens[columns["Step"]]),
                        float(tokens[columns["Time"]]),
                        float(tokens[columns["Temp"]]),
                        float(tokens[columns["TotEng"]]),
                    )
                )
            except ValueError:
                issues.append(ValidationIssue("malformed_row", "thermo 행 해석 실패", evidence))
    if not completed:
        issues.append(ValidationIssue("incomplete_log", "완료된 LAMMPS 구간이 없습니다.", evidence))
    issues.extend(
        replace(issue, evidence_path=evidence) for issue in _sample_issues(samples, expectation)
    )
    if issues:
        raise DataValidationError(issues)
    return samples


def analyze_samples(samples: Sequence[ThermoSample], expectation: RunExpectation) -> AnalysisResult:
    issues = _sample_issues(samples, expectation)
    if issues:
        return AnalysisResult({}, issues, "insufficient_evidence", expectations=(expectation,))
    initial = samples[0].total_energy
    scale = expectation.atoms * expectation.epsilon
    changes = tuple((item.total_energy - initial) / scale for item in samples)
    if not all(math.isfinite(value) for value in changes):
        return AnalysisResult(
            {},
            [ValidationIssue("nonfinite_metric", "정규화 값이 유한하지 않습니다.")],
            "insufficient_evidence",
            expectations=(expectation,),
        )
    times = tuple(item.time for item in samples)
    mean_time = math.fsum(times) / len(times)
    mean_change = math.fsum(changes) / len(changes)
    variance = math.fsum((value - mean_time) ** 2 for value in times)
    slope = (
        math.fsum(
            (time_value - mean_time) * (change - mean_change)
            for time_value, change in zip(times, changes, strict=True)
        )
        / variance
    )
    metrics = {
        "max_abs_normalized_energy_change": max(abs(value) for value in changes),
        "energy_change_slope": slope,
        "completed_steps": float(samples[-1].step),
        "completed_time": samples[-1].time,
    }
    series = ResultSeries(
        f"dt={expectation.timestep}",
        times,
        changes,
        tuple(item.temperature for item in samples),
    )
    return AnalysisResult(metrics, [], "insufficient_evidence", [series], (expectation,))


def compare_results(
    results: Sequence[AnalysisResult], expectations: Sequence[RunExpectation]
) -> AnalysisResult:
    issues = [issue for result in results for issue in result.issues]
    if len(results) != len(expectations) or len(results) < 2:
        issues.append(
            ValidationIssue("comparison_conditions", "서로 다른 두 조건 이상이 필요합니다.")
        )
    elif any(
        result.expectations != (expected,)
        for result, expected in zip(results, expectations, strict=True)
    ):
        issues.append(ValidationIssue("result_binding", "결과와 입력 조건의 연결이 다릅니다."))
    if expectations:
        first = expectations[0]
        for item in expectations[1:]:
            if any(
                getattr(item, name) != getattr(first, name)
                for name in ("initial_state_hash", "duration", "atoms", "epsilon", "energy_basis")
            ):
                issues.append(
                    ValidationIssue("comparison_mismatch", "통제 조건이 일치하지 않습니다.")
                )
        if len({item.timestep for item in expectations}) != len(expectations):
            issues.append(
                ValidationIssue("duplicate_timestep", "같은 timestep을 반복 비교했습니다.")
            )
    if issues:
        return AnalysisResult({}, issues, "insufficient_evidence", expectations=tuple(expectations))
    ordered = sorted(zip(expectations, results, strict=True), key=lambda pair: pair[0].timestep)
    drifts = [result.metrics["max_abs_normalized_energy_change"] for _, result in ordered]
    differences = [
        0 if math.isclose(left, right, rel_tol=1e-6, abs_tol=1e-12) else (1 if right > left else -1)
        for left, right in zip(drifts, drifts[1:], strict=False)
    ]
    verdict = (
        "supported"
        if all(value == 1 for value in differences)
        else ("not_supported" if -1 in differences else "insufficient_evidence")
    )
    metrics = {
        f"dt={expected.timestep}:{name}": value
        for expected, result in ordered
        for name, value in result.metrics.items()
    }
    return AnalysisResult(
        metrics,
        [],
        verdict,
        [series for result in results for series in result.series],
        tuple(expectations),
        tuple(path for result in results for path in result.evidence_paths),
    )


def analyze_output(
    metadata: Mapping[str, Any],
    raw: Path,
    issues: Sequence[ValidationIssue] = (),
) -> AnalysisResult:
    failures = list(issues)
    expected = [
        RunExpectation(
            item["steps"],
            Decimal(item["duration"]),
            metadata["initial_state"]["atoms"],
            metadata["epsilon"],
            metadata["initial_state"]["sha256"],
            Decimal(item["timestep"]),
        )
        for item in metadata["conditions"]
    ]
    execution: dict[str, Any] = {}
    try:
        execution = json.loads((raw / "execution.json").read_text(encoding="utf-8"))
        records = execution["conditions"]
        if (
            execution["status"] != "succeeded"
            or execution["initial_state_sha256"] != metadata["initial_state"]["sha256"]
            or execution["image_digest"] != metadata["initial_state"]["image_digest"]
            or execution["energy_basis"] != "total"
            or len(records) != len(expected)
        ):
            raise ValueError("execution identity/completion mismatch")
        for index, (record, expectation) in enumerate(zip(records, expected, strict=True)):
            seconds = record["wall_seconds"]
            if (
                record["condition"] != index
                or record["exit_code"] != 0
                or Decimal(record["timestep"]) != expectation.timestep
                or not isinstance(seconds, (float, int))
                or not math.isfinite(seconds)
                or seconds < 0
            ):
                raise ValueError("execution condition mismatch")
    except (OSError, ValueError, KeyError, TypeError) as error:
        failures.append(
            ValidationIssue("execution_record", str(error), str(raw / "execution.json"))
        )
    results = []
    for index, expectation in enumerate(expected):
        path = raw / f"condition-{index}.log"
        try:
            result = analyze_samples(parse_thermo(path, expectation), expectation)
            result.evidence_paths = (str(path),)
            if not failures:
                result.metrics["wall_seconds"] = execution["conditions"][index]["wall_seconds"]
            results.append(result)
        except DataValidationError as error:
            failures.extend(error.issues)
        except OSError as error:
            failures.append(ValidationIssue("missing_log", str(error), str(path)))
    combined = (
        AnalysisResult({}, failures, "insufficient_evidence", expectations=tuple(expected))
        if failures
        else compare_results(results, expected)
    )
    combined.evidence_paths = tuple(str(path) for path in sorted(raw.glob("*")) if path.is_file())
    return combined


def write_report(result: AnalysisResult, destination: Path, *, plots: bool = True) -> list[Path]:
    if result.issues and result.scientific_verdict != "insufficient_evidence":
        raise DataValidationError(result.issues)
    if destination.exists() and any(destination.iterdir()):
        raise FileExistsError(f"Refusing to overwrite an existing report: {destination}")
    destination.mkdir(parents=True, exist_ok=True)
    metrics = destination / "metrics.csv"
    with metrics.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["metric", "value"])
        writer.writerows(result.metrics.items())
    validation = destination / "validation.json"
    validation.write_text(
        json.dumps(
            {
                "scientific_verdict": result.scientific_verdict,
                "numeric_valid": not result.issues,
                "issues": [asdict(issue) for issue in result.issues],
                "evidence_paths": result.evidence_paths,
            },
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )
    files = [metrics, validation]
    if result.series and plots:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        for filename, field_name, label in [
            ("energy.png", "normalized_energy", "(E(t) - E(0)) / (N epsilon)"),
            ("temperature.png", "temperature", "Temperature (LJ units)"),
        ]:
            figure, axis = plt.subplots(figsize=(7, 4))
            for series in result.series:
                axis.plot(series.time, getattr(series, field_name), label=series.label)
            axis.set_xlabel("Physical time (LJ units)")
            axis.set_ylabel(label)
            axis.legend()
            axis.grid(alpha=0.25)
            figure.tight_layout()
            path = destination / filename
            figure.savefig(path, dpi=140)
            plt.close(figure)
            files.append(path)
    report = destination / "report.md"
    hashes = sorted({item.initial_state_hash for item in result.expectations})
    report.write_text(
        "# MD 수치 결과\n\n"
        f"과학적 판정: `{result.scientific_verdict}`. 수치 검증: "
        f"{'실패' if result.issues else '통과'}.\n\n"
        "이 판정은 플랫폼 작업 성공 여부와 별개입니다. "
        "지표는 원시 로그에서 계산하며 모델이 생성한 수치가 아닙니다.\n\n"
        "## 근거\n\n"
        + "\n".join(f"- 원시 자료: `{path}`" for path in result.evidence_paths)
        + "\n"
        + "\n".join(f"- 초기 상태 SHA-256: `{value}`" for value in hashes)
        + "\n\n전체 에너지 기준: `(E(t)-E(0))/(N*epsilon)`.\n"
        "[지표](metrics.csv) · [항목별 판정](validation.json)\n\n"
        "## 해석 범위\n\n동일 초기 상태·동일 물리 시간에서 timestep만 비교합니다. "
        "조건 차이가 작으면 우열을 주장하지 않습니다. "
        "단일 seed의 짧은 교육용 LJ 계산이며 실제 소재 정확도·통계적 유의성·"
        "일반적인 실행 성능 우위를 보장하지 않습니다.\n",
        encoding="utf-8",
    )
    files.append(report)
    return files
