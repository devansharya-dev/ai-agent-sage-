
import pytest

from sage.agents.evaluator import Evaluator


def make_test_results(
    total=10,
    passed=10,
    failed=0,
    skipped=0,
    errors=0,
    success=True,
):
    return {
        "success": success,
        "summary": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "errors": errors,
        },
    }


def make_quality_results(
    success=True,
    errors=0,
    warnings=0,
    info=0,
    issues=None,
):
    return {
        "success": success,
        "summary": {
            "errors": errors,
            "warnings": warnings,
            "info": info,
        },
        "issues": issues or [],
    }


def make_metrics():
    return {
        "overall_success": True,
        "test_pass_rate": 1.0,
        "quality_errors": 0,
        "quality_warnings": 0,
        "execution_time_seconds": 1.0,
    }


def test_accepts_successful_evaluation():
    evaluator = Evaluator()

    result = evaluator.evaluate(
        make_test_results(),
        make_quality_results(),
        make_metrics(),
    )

    assert result["decision"] == "ACCEPT"
    assert result["confidence"] == 1.0
    assert result["reasons"]


def test_rejects_syntax_errors():
    evaluator = Evaluator()

    quality_results = make_quality_results(
        errors=1,
        issues=[
            {
                "category": "syntax_error",
                "message": "Invalid Python syntax",
            }
        ],
    )

    result = evaluator.evaluate(
        make_test_results(),
        quality_results,
        make_metrics(),
    )

    assert result["decision"] == "REJECT"


def test_requests_improvement_when_tests_fail():
    evaluator = Evaluator()

    result = evaluator.evaluate(
        make_test_results(
            total=10,
            passed=8,
            failed=2,
            success=False,
        ),
        make_quality_results(),
        make_metrics(),
    )

    assert result["decision"] == "IMPROVE"


def test_requests_improvement_for_quality_errors():
    evaluator = Evaluator()

    result = evaluator.evaluate(
        make_test_results(),
        make_quality_results(errors=2),
        make_metrics(),
    )

    assert result["decision"] == "IMPROVE"


def test_requests_review_when_no_tests_collected():
    evaluator = Evaluator()

    result = evaluator.evaluate(
        make_test_results(
            total=0,
            passed=0,
            failed=0,
            skipped=0,
            errors=0,
            success=True,
        ),
        make_quality_results(),
        make_metrics(),
    )

    assert result["decision"] == "REVIEW"


def test_accepts_with_warnings():
    evaluator = Evaluator()

    quality_results = make_quality_results(
        warnings=2,
        issues=[
            {
                "category": "warning",
                "message": "TODO comment found",
            },
            {
                "category": "warning",
                "message": "FIXME comment found",
            },
        ],
    )

    result = evaluator.evaluate(
        make_test_results(),
        quality_results,
        make_metrics(),
    )

    assert result["decision"] == "ACCEPT"
    assert result["confidence"] == 0.9


def test_quality_failure_without_errors_requests_review():
    evaluator = Evaluator()

    result = evaluator.evaluate(
        make_test_results(),
        make_quality_results(success=False),
        make_metrics(),
    )

    assert result["decision"] == "REVIEW"


def test_test_failure_takes_priority_over_quality_errors():
    evaluator = Evaluator()

    result = evaluator.evaluate(
        make_test_results(
            total=10,
            passed=7,
            failed=3,
            success=False,
        ),
        make_quality_results(errors=2),
        make_metrics(),
    )

    assert result["decision"] == "IMPROVE"


@pytest.mark.parametrize("invalid_count", [-1, 1.5, True])
def test_rejects_invalid_test_counts(invalid_count):
    evaluator = Evaluator()

    test_results = make_test_results()
    test_results["summary"]["passed"] = invalid_count

    with pytest.raises(ValueError):
        evaluator.evaluate(
            test_results,
            make_quality_results(),
            make_metrics(),
        )


def test_rejects_counts_exceeding_total():
    evaluator = Evaluator()

    test_results = make_test_results(
        total=5,
        passed=5,
        failed=2,
    )

    with pytest.raises(ValueError):
        evaluator.evaluate(
            test_results,
            make_quality_results(),
            make_metrics(),
        )


def test_rejects_invalid_quality_results():
    evaluator = Evaluator()

    with pytest.raises(TypeError):
        evaluator.evaluate(
            make_test_results(),
            [],
            make_metrics(),
        )


def test_rejects_invalid_quality_issues():
    evaluator = Evaluator()

    quality_results = make_quality_results()
    quality_results["issues"] = "invalid"

    with pytest.raises(ValueError):
        evaluator.evaluate(
            make_test_results(),
            quality_results,
            make_metrics(),
        )


def test_returns_structured_evidence():
    evaluator = Evaluator()

    result = evaluator.evaluate(
        make_test_results(),
        make_quality_results(),
        make_metrics(),
    )

    assert "decision" in result
    assert "confidence" in result
    assert "reasons" in result
    assert "issues" in result
    assert "recommendations" in result
    assert "evidence" in result


def test_requests_review_when_all_tests_are_skipped():
    evaluator = Evaluator()

    test_results = make_test_results(
        total=5,
        passed=0,
        failed=0,
        skipped=5,
        errors=0,
        success=True,
    )

    result = evaluator.evaluate(
        test_results,
        make_quality_results(),
        make_metrics(),
    )

    assert result["decision"] == "REVIEW"
