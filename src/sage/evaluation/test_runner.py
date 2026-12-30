
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


class TestRunner:
    __test__ = False

    def __init__(self, default_timeout: int = 120):
        if default_timeout <= 0:
            raise ValueError("Timeout must be greater than zero.")

        self.default_timeout = default_timeout

    def _validate_workspace(self, workspace_path: str) -> Path:
        workspace = Path(workspace_path).resolve(strict=True)

        if not workspace.is_dir():
            raise NotADirectoryError(workspace)

        return workspace

    def _validate_test_path(
        self,
        workspace: Path,
        test_path: str,
    ) -> Path:
        relative = Path(test_path)

        if relative.is_absolute() or ".." in relative.parts:
            raise PermissionError(
                "Test path must stay inside the workspace."
            )

        current = workspace

        for part in relative.parts:
            current = current / part

            if current.is_symlink():
                raise PermissionError(
                    "Symbolic links are not allowed in test paths."
                )

        resolved = current.resolve(strict=True)

        if not resolved.is_relative_to(workspace):
            raise PermissionError(
                "Test path is outside the workspace."
            )

        if not resolved.is_dir() and not resolved.is_file():
            raise ValueError("Invalid test target.")

        if resolved.is_file() and resolved.suffix.lower() != ".py":
            raise ValueError("Test file must be a Python file.")

        return resolved

    def _parse_report(self, report_path: Path) -> dict:
        if not report_path.is_file():
            return {}

        try:
            root = ET.parse(report_path).getroot()

            suites = (
                list(root)
                if root.tag == "testsuites"
                else [root]
            )

            summary = {
                "total": 0,
                "passed": 0,
                "failed": 0,
                "skipped": 0,
                "error": 0,
            }

            tests = []

            for suite in suites:
                summary["total"] += int(suite.get("tests", 0))
                summary["failed"] += int(suite.get("failures", 0))
                summary["error"] += int(suite.get("errors", 0))
                summary["skipped"] += int(suite.get("skipped", 0))

                for case in suite.findall("testcase"):
                    failure = case.find("failure")
                    error = case.find("error")
                    skipped = case.find("skipped")

                    if failure is not None:
                        status = "failed"
                        details = failure.get("message", "")
                    elif error is not None:
                        status = "error"
                        details = error.get("message", "")
                    elif skipped is not None:
                        status = "skipped"
                        details = skipped.get("message", "")
                    else:
                        status = "passed"
                        details = ""

                    tests.append({
                        "name": case.get("name", ""),
                        "classname": case.get("classname", ""),
                        "status": status,
                        "details": details,
                    })

            summary["passed"] = (
                summary["total"]
                - summary["failed"]
                - summary["error"]
                - summary["skipped"]
            )

            return {
                "summary": summary,
                "tests": tests,
            }

        except (ET.ParseError, OSError, ValueError):
            return {}

    def run_tests(
        self,
        workspace_path: str,
        test_path: str = "tests",
        timeout: int = None,
    ) -> dict:

        workspace = self._validate_workspace(workspace_path)

        target = self._validate_test_path(
            workspace,
            test_path,
        )

        execution_timeout = (
            timeout if timeout is not None else self.default_timeout
        )

        if execution_timeout <= 0:
            raise ValueError("Timeout must be greater than zero.")

        report_path = workspace / ".sage_pytest_report.xml"

        if report_path.exists() or report_path.is_symlink():
            raise FileExistsError(
                "Reserved pytest report path already exists."
            )

        command = [
            sys.executable,
            "-m",
            "pytest",
            str(target),
            "-q",
            "--tb=short",
            "-p",
            "no:cacheprovider",
            f"--junitxml={report_path}",
        ]

        try:
            process = subprocess.run(
                command,
                cwd=str(workspace),
                capture_output=True,
                text=True,
                timeout=execution_timeout,
                shell=False,
            )

            report = self._parse_report(report_path)

            summary = report.get("summary", {
                "total": 0,
                "passed": 0,
                "failed": 0,
                "skipped": 0,
                "error": 0,
            })

            no_tests_collected = (
                process.returncode == 5
                and summary["total"] == 0
                and "no tests ran" in (
                    process.stdout + process.stderr
                ).lower()
            )

            if no_tests_collected:
                return {
                    "success": True,
                    "skipped": True,
                    "skip_reason": "No tests were collected.",
                    "returncode": process.returncode,
                    "stdout": process.stdout,
                    "stderr": process.stderr,
                    "timed_out": False,
                    "summary": summary,
                    "tests": [],
                }

            return {
                "success": process.returncode == 0,
                "skipped": False,
                "returncode": process.returncode,
                "stdout": process.stdout,
                "stderr": process.stderr,
                "timed_out": False,
                "summary": summary,
                "tests": report.get("tests", []),
            }

        except subprocess.TimeoutExpired as error:
            stdout = error.stdout or ""
            stderr = error.stderr or ""

            if isinstance(stdout, bytes):
                stdout = stdout.decode(errors="replace")

            if isinstance(stderr, bytes):
                stderr = stderr.decode(errors="replace")

            return {
                "success": False,
                "skipped": False,
                "returncode": None,
                "stdout": stdout,
                "stderr": stderr,
                "timed_out": True,
                "error": (
                    f"Tests exceeded {execution_timeout} seconds."
                ),
                "summary": {
                    "total": 0,
                    "passed": 0,
                    "failed": 0,
                    "skipped": 0,
                    "error": 0,
                },
                "tests": [],
            }

        finally:
            if report_path.is_file() and not report_path.is_symlink():
                report_path.unlink()
