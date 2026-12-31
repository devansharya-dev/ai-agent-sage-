
from collections.abc import Mapping
from numbers import Real


class Metrics:
    """
    Aggregates measurable test and code-quality results.

    Does not generate arbitrary quality scores.
    """

    def _validate_mapping(self, value, name):
        if value is not None and not isinstance(value, Mapping):
            raise TypeError(f"{name} must be a dictionary or None.")

    def _validate_non_negative_number(self, value, name):
        if (
            isinstance(value, bool)
            or not isinstance(value, Real)
            or value < 0
        ):
            raise ValueError(
                f"{name} must be a non-negative number."
            )

    def _count(self, summary, key):
        value = summary.get(key, 0)

        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value < 0
        ):
            raise ValueError(
                f"Metric '{key}' must be a non-negative integer."
            )

        return value

    def calculate(
        self,
        test_result: dict = None,
        quality_result: dict = None,
        execution_time: float = 0.0,
    ) -> dict:
        self._validate_mapping(test_result, "test_result")
        self._validate_mapping(quality_result, "quality_result")
        self._validate_non_negative_number(
            execution_time,
            "execution_time",
        )

        test_metrics = None
        quality_metrics = None

        if test_result is not None:
            summary = test_result.get("summary", {})

            if not isinstance(summary, Mapping):
                raise TypeError(
                    "Test summary must be a dictionary."
                )

            total = self._count(summary, "total")
            passed = self._count(summary, "passed")
            failed = self._count(summary, "failed")
            skipped = self._count(summary, "skipped")
            errors = self._count(summary, "error")

            if passed + failed + skipped + errors > total:
                raise ValueError(
                    "Test result counts exceed total collected tests."
                )

            pass_rate = (
                round((passed / total) * 100, 2)
                if total > 0
                else None
            )

            test_metrics = {
                "total": total,
                "passed": passed,
                "failed": failed,
                "skipped": skipped,
                "errors": errors,
                "pass_rate": pass_rate,
                "collected": total > 0,
                "success": bool(test_result.get("success", False)),
            }

        if quality_result is not None:
            summary = quality_result.get("summary", {})

            if not isinstance(summary, Mapping):
                raise TypeError(
                    "Quality summary must be a dictionary."
                )

            quality_metrics = {
                "files_checked": self._count(
                    summary,
                    "files_checked",
                ),
                "files_failed": self._count(
                    summary,
                    "files_failed",
                ),
                "errors": self._count(summary, "errors"),
                "warnings": self._count(summary, "warnings"),
                "info": self._count(summary, "info"),
                "success": bool(
                    quality_result.get("success", False)
                ),
            }

        test_success = (
            test_metrics["success"]
            if test_metrics is not None
            else True
        )

        quality_success = (
            quality_metrics["success"]
            if quality_metrics is not None
            else True
        )

        return {
            "tests": test_metrics,
            "quality": quality_metrics,
            "execution_time_seconds": round(
                float(execution_time),
                3,
            ),
            "overall_success": (
                test_success and quality_success
            ),
        }
