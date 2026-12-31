
from collections.abc import Mapping


class Evaluator:
    VALID_DECISIONS = {"ACCEPT", "REJECT", "IMPROVE", "REVIEW"}

    def _validate_input(self, value, name):
        if not isinstance(value, Mapping):
            raise TypeError(f"{name} must be a dictionary.")

    def _get_count(self, summary, key):
        value = summary.get(key, 0)

        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value < 0
        ):
            raise ValueError(
                f"'{key}' must be a non-negative integer."
            )

        return value

    def evaluate(
        self,
        test_results: dict,
        quality_results: dict,
        metrics: dict,
    ) -> dict:

        self._validate_input(test_results, "test_results")
        self._validate_input(quality_results, "quality_results")
        self._validate_input(metrics, "metrics")

        test_summary = test_results.get("summary", {})
        quality_summary = quality_results.get("summary", {})

        self._validate_input(test_summary, "test summary")
        self._validate_input(quality_summary, "quality summary")

        reasons = []
        issues = []
        recommendations = []

        # 1. Validate test results

        total = self._get_count(test_summary, "total")
        passed = self._get_count(test_summary, "passed")
        failed = self._get_count(test_summary, "failed")
        skipped = self._get_count(test_summary, "skipped")
        test_errors = self._get_count(test_summary, "errors")

        if passed + failed + skipped + test_errors > total:
            raise ValueError(
                "Test counts exceed the total collected tests."
            )

        tests_collected = total > 0
        tests_executed = passed + failed + test_errors > 0
        tests_success = test_results.get("success")

        # 2. Validate quality results

        quality_errors = self._get_count(
            quality_summary, "errors"
        )
        warnings = self._get_count(
            quality_summary, "warnings"
        )
        info = self._get_count(
            quality_summary, "info"
        )

        quality_issues = quality_results.get("issues", [])

        if not isinstance(quality_issues, list):
            raise ValueError(
                "Quality issues must be provided as a list."
            )

        if not all(isinstance(issue, Mapping) for issue in quality_issues):
            raise ValueError(
                "Every quality issue must be a dictionary."
            )

        syntax_errors = [
            issue
            for issue in quality_issues
            if issue.get("category") == "syntax_error"
        ]

        # 3. Make evaluation decision

        if syntax_errors:
            decision = "REJECT"
            reasons.append(
                "Syntax errors were detected in the project."
            )
            issues.extend(syntax_errors)
            recommendations.append(
                "Fix all syntax errors before continuing."
            )
            confidence = 1.0

        elif not tests_collected:
            decision = "REVIEW"
            reasons.append(
                "No tests were collected. There is insufficient "
                "evidence to accept the changes."
            )
            recommendations.append(
                "Add or configure tests and run the test suite."
            )
            confidence = 0.5

        elif not tests_executed:
            decision = "REVIEW"
            reasons.append(
                "Tests were collected, but none were actually "
                "executed. All collected tests were skipped."
            )
            recommendations.append(
                "Investigate why all tests were skipped and "
                "execute meaningful tests."
            )
            confidence = 0.5

        elif (
            tests_success is not True
            or failed > 0
            or test_errors > 0
        ):
            decision = "IMPROVE"
            reasons.append(
                "The test suite did not complete successfully."
            )
            recommendations.append(
                "Fix failing tests and resolve test execution errors."
            )
            confidence = 0.95

        elif quality_errors > 0:
            decision = "IMPROVE"
            reasons.append(
                f"Quality inspection detected {quality_errors} error(s)."
            )
            issues.extend(quality_issues)
            recommendations.append(
                "Resolve all quality errors and run evaluation again."
            )
            confidence = 0.95

        elif quality_results.get("success") is not True:
            decision = "REVIEW"
            reasons.append(
                "Quality inspection did not complete successfully."
            )
            recommendations.append(
                "Investigate the quality inspection failure."
            )
            confidence = 0.5

        else:
            decision = "ACCEPT"

            if warnings > 0:
                reasons.append(
                    f"Tests passed and no quality errors were found, "
                    f"but {warnings} warning(s) remain."
                )
                issues.extend(quality_issues)
                recommendations.append(
                    "Review the quality warnings when practical."
                )
                confidence = 0.9
            else:
                reasons.append(
                    "Tests passed and quality inspection found "
                    "no errors or warnings."
                )
                confidence = 1.0

        # 4. Return structured evaluation

        return {
            "decision": decision,
            "confidence": confidence,
            "reasons": reasons,
            "issues": issues,
            "recommendations": recommendations,
            "evidence": {
                "tests_collected": tests_collected,
                "tests_executed": tests_executed,
                "tests_total": total,
                "tests_passed": passed,
                "tests_failed": failed,
                "tests_skipped": skipped,
                "test_errors": test_errors,
                "tests_success": tests_success,
                "quality_errors": quality_errors,
                "quality_warnings": warnings,
                "quality_info": info,
                "quality_success": quality_results.get("success"),
                "metrics_available": bool(metrics),
            },
        }
