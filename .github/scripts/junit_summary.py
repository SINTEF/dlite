#!/usr/bin/env python3
"""Summarise JUnit XML test reports written by `ctest --output-junit`.

Usage:

    junit_summary.py [--title TITLE] FILE_OR_DIR...

Directories are searched for *.xml files, which are reported in the
order they were written.  Each file is reported as one test run, named
after the file (without the .xml extension).

The summary is written in Markdown to the file given by the environment
variable GITHUB_STEP_SUMMARY (shown on the summary page of a GitHub
workflow run), or to stdout if it is not set.  It contains:

  - a table with the number of passed, failed and skipped tests for
    each test run,
  - the output of the failed tests,
  - the skipped tests and the reason for skipping them.

On GitHub (GITHUB_ACTIONS is set), an error annotation is also written
for each failed test, such that the failures are shown directly on the
pull request.

The exit status is always zero.  Whether the tests passed is decided by
the step running the tests.  If no reports are found (e.g. because the
build failed), a warning is printed.

Only the standard library is used, such that the script can be run with
the system Python on any CI runner.
"""

import argparse
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Maximum number of characters of test output to include in the summary
# for each failed test.  The total size of a GitHub job summary is
# limited to 1 MiB.
MAX_OUTPUT = 20000


def find_reports(paths):
    """Return a sorted list of report files from `paths`."""
    reports = []
    for path in map(Path, paths):
        if path.is_dir():
            reports.extend(
                sorted(path.glob("*.xml"), key=lambda p: p.stat().st_mtime)
            )
        elif path.exists():
            reports.append(path)
    return reports


def read_report(path):
    """Return a list of `(name, status, time, message, output)` tuples,
    one for each test case in report `path`.  `status` is one of
    "passed", "failed" or "skipped"."""
    cases = []
    for case in ET.parse(path).getroot().iter("testcase"):
        output = case.findtext("system-out") or ""
        failure = case.find("failure")
        if failure is None:
            failure = case.find("error")
        skipped = case.find("skipped")
        if failure is not None or case.get("status") == "fail":
            status = "failed"
            message = failure.get("message", "") if failure is not None else ""
        elif skipped is not None or case.get("status") in (
            "notrun", "disabled"
        ):
            status = "skipped"
            message = skipped.get("message", "") if skipped is not None else ""
        else:
            status = "passed"
            message = ""
        cases.append(
            (case.get("name"), status, float(case.get("time") or 0),
             message, output)
        )
    return cases


def skip_reason(message, output):
    """Return a short reason for why a test was skipped."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    reason = lines[-1] if lines else message
    return reason.replace("|", "\\|")


def escape_annotation(text):
    """Escape `text` for use in a GitHub workflow command."""
    return (
        text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "paths", nargs="+", metavar="FILE_OR_DIR",
        help="JUnit XML files or directories with such files.",
    )
    parser.add_argument(
        "--title", default="Test results", help="Title of the summary.",
    )
    args = parser.parse_args(argv)

    reports = find_reports(args.paths)
    if not reports:
        print(f"No test reports found in {args.paths}", file=sys.stderr)
        return 0

    rows = []
    failed = []
    skipped = []
    for report in reports:
        run = report.stem
        cases = read_report(report)
        counts = {"passed": 0, "failed": 0, "skipped": 0}
        for name, status, time, message, output in cases:
            counts[status] += 1
            if status == "failed":
                failed.append((run, name, message, output))
            elif status == "skipped":
                skipped.append((run, name, skip_reason(message, output)))
        total_time = sum(case[2] for case in cases)
        icon = ":x:" if counts["failed"] else ":white_check_mark:"
        rows.append(
            f"| {icon} {run} | {counts['passed']} | {counts['failed']} "
            f"| {counts['skipped']} | {total_time:.0f} s |"
        )

    md = [f"## {args.title}", ""]
    md.append("| Test run | Passed | Failed | Skipped | Sum of test times |")
    md.append("|---|---:|---:|---:|---:|")
    md.extend(rows)
    md.append("")

    if failed:
        md.append("### Failed tests")
        md.append("")
        for run, name, message, output in failed:
            if len(output) > MAX_OUTPUT:
                output = "...\n" + output[-MAX_OUTPUT:]
            md.append(f"<details><summary><b>{name}</b> ({run})</summary>")
            md.append("")
            md.append("```")
            md.append(output.rstrip().replace("```", "` ` `"))
            md.append("```")
            md.append("</details>")
            md.append("")

    if skipped:
        md.append("<details><summary>Skipped tests</summary>")
        md.append("")
        md.append("| Test | Test run | Reason |")
        md.append("|---|---|---|")
        for run, name, reason in skipped:
            md.append(f"| {name} | {run} | {reason} |")
        md.append("")
        md.append("</details>")
        md.append("")

    text = "\n".join(md) + "\n"
    summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_file:
        with open(summary_file, "a", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)

    if os.environ.get("GITHUB_ACTIONS"):
        for run, name, message, output in failed:
            tail = "\n".join(output.rstrip().splitlines()[-20:])
            print(
                f"::error title=Test {name} failed ({run})::"
                f"{escape_annotation(tail or message)}"
            )

    return 0


if __name__ == "__main__":
    sys.exit(main())
