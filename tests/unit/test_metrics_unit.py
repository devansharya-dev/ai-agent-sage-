
import pytest

from sage.evaluation.metrics import Metrics


@pytest.fixture
def metrics():
    return Metrics()


def test_calculates_test_metrics(metrics):
    result = metrics.calculate(
        test_result={
            "success": True,
            "summary": {
                "total": 10,
                "passed": 8,
                "failed": 1,
                "skipped": 1,
                "error": 0,
            },
        }
    )

    assert result["tests"]["total"] == 10
    assert result["tests"]["passed"] == 8
    assert result["tests"]["failed"] == 1
    assert result["tests"]["skipped"] == 1
    assert result["tests"]["pass_rate"] == 80.0
    assert result["overall_success"] is True


def test_calculates_quality_metrics(metrics):
    result = metrics.calculate(
        quality_result={
            "success": False,
            "summary": {
                "files_checked": 20,
                "files_failed": 2,
                "errors": 2,
                "warnings": 5,
                "info": 3,
            },
        }
    )

    assert result["quality"]["files_checked"] == 20
    assert result["quality"]["files_failed"] == 2
    assert result["quality"]["errors"] == 2
    assert result["quality"]["warnings"] == 5
    assert result["overall_success"] is False


def test_calculates_execution_time(metrics):
    result = metrics.calculate(execution_time=12.45678)

    assert result["execution_time_seconds"] == 12.457


def test_combines_test_and_quality_results(metrics):
    result = metrics.calculate(
        test_result={
            "success": True,
            "summary": {
                "total": 5,
                "passed": 5,
                "failed": 0,
                "skipped": 0,
                "error": 0,
            },
        },
        quality_result={
            "success": True,
            "summary": {
                "files_checked": 10,
                "files_failed": 0,
                "errors": 0,
                "warnings": 2,
                "info": 1,
            },
        },
        execution_time=4.5,
    )

    assert result["overall_success"] is True
    assert result["tests"]["pass_rate"] == 100.0
    assert result["quality"]["warnings"] == 2
    assert result["execution_time_seconds"] == 4.5


def test_zero_collected_tests_have_no_pass_rate(metrics):
    result = metrics.calculate(
        test_result={
            "success": True,
            "skipped": True,
            "summary": {
                "total": 0,
                "passed": 0,
                "failed": 0,
                "skipped": 0,
                "error": 0,
            },
        }
    )

    assert result["tests"]["collected"] is False
    assert result["tests"]["pass_rate"] is None


def test_failed_tests_make_overall_result_fail(metrics):
    result = metrics.calculate(
        test_result={
            "success": False,
            "summary": {
                "total": 2,
                "passed": 1,
                "failed": 1,
                "skipped": 0,
                "error": 0,
            },
        }
    )

    assert result["overall_success"] is False


@pytest.mark.parametrize("execution_time", [-1, -0.5])
def test_rejects_negative_execution_time(metrics, execution_time):
    with pytest.raises(ValueError):
        metrics.calculate(execution_time=execution_time)


@pytest.mark.parametrize("total", [-1, 1.5, True])
def test_rejects_invalid_test_counts(metrics, total):
    with pytest.raises(ValueError):
        metrics.calculate(
            test_result={
                "summary": {
                    "total": total,
                }
            }
        )


def test_rejects_counts_exceeding_total(metrics):
    with pytest.raises(ValueError):
        metrics.calculate(
            test_result={
                "summary": {
                    "total": 2,
                    "passed": 2,
                    "failed": 1,
                }
            }
        )


def test_rejects_invalid_test_summary(metrics):
    with pytest.raises(TypeError):
        metrics.calculate(
            test_result={"summary": "invalid"}
        )


def test_rejects_invalid_result_type(metrics):
    with pytest.raises(TypeError):
        metrics.calculate(test_result="invalid")
