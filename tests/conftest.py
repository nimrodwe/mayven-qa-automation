"""Setup, teardown, test data and Allure reporting. No test logic lives here."""
import inspect
import json
import logging
import os
from pathlib import Path

import allure
import pytest
from pytest_check import check

logger = logging.getLogger(__name__)  # output format and level are set in pytest.ini
check_logger = logging.getLogger("soft_check")  # failed soft checks, logged with the test line that failed

ROOT = Path(__file__).parent.parent  # project root (this file lives in tests/)
STORE_FILE = ROOT / "site" / "practice-store.html"
TEST_DATA_FILE = ROOT / "data" / "test_data.json"

# All test input lives in one JSON file, read once when the run starts.
TEST_DATA = json.loads(TEST_DATA_FILE.read_text(encoding="utf-8"))
TEST_CASES = TEST_DATA["test_cases"]  # the rows of the data-driven tests (used by @pytest.mark.parametrize)


def case_name(case):
    """Name each parametrized run by its "case" text, e.g. test_purchase[product set]."""
    return case["case"]


def show(value):
    """A value as people read it: 15.0 -> 15, text as is."""
    if isinstance(value, (int, float)):
        return f"{value:g}"
    return value


def check_value(actual, expected, what, why, unit="₪"):
    """Soft check in plain words, e.g. "Pickup price: ₪15 instead of ₪0 – pickup is free from ₪199"."""
    if actual != expected:
        check.fail(f"{what}: {unit}{show(actual)} instead of {unit}{show(expected)} – {why}")


def report_failed_check(message, page):
    """Log a failed soft check and show it as a red step in Allure, with a screenshot of the screen at that moment."""
    # e.g. "Pickup price: ₪15 instead of ₪0 – pickup costs ₪15, and is free from ₪199"
    summary = message.splitlines()[0].removeprefix("FAILURE: ")
    # The test line that failed, e.g. "test_promotions.py:45"
    test_frame = next(frame for frame in inspect.stack() if Path(frame.filename).name.startswith("test_"))
    check_logger.error(f"{Path(test_frame.filename).name}:{test_frame.lineno} {summary}")
    try:
        with allure.step(summary):
            allure.attach(page.screenshot(full_page=True), name="screen at the failure", attachment_type=allure.attachment_type.PNG)
            raise AssertionError(message)  # marks this Allure step as failed
    except AssertionError:
        pass  # the test keeps running; pytest-check fails it at the end with the full list


@pytest.fixture(autouse=True)
def soft_check_reporting(page):
    """Every test: report each failed soft check the moment it happens, with a screenshot of the page."""
    check.call_on_fail(lambda message: report_failed_check(message, page))


@pytest.fixture(autouse=True)
def hide_allure_parameters(request):
    """Every test: hide the raw parameters in Allure (the browser and the data row), the title already names the case."""
    params = request.node.callspec.params if hasattr(request.node, "callspec") else {}
    for name, value in params.items():
        allure.dynamic.parameter(name, value, mode=allure.parameter_mode.HIDDEN)


@pytest.fixture(scope="session")
def test_data() -> dict:
    """All test input from data/test_data.json."""
    return TEST_DATA


@pytest.fixture(scope="session")
def store_url() -> str:
    """The store's address: BASE_URL if set (e.g. staging), otherwise the local file in site/."""
    url = os.getenv("BASE_URL") or STORE_FILE.as_uri()
    logger.info("Testing the store at %s", url)
    return url


@pytest.fixture
def page(browser, browser_context_args, store_url, request, tmp_path):
    """A fresh browser context per test = clean cart, clean localStorage."""
    context = browser.new_context(**browser_context_args)
    context.tracing.start(screenshots=True, snapshots=True)
    page = context.new_page()
    page.goto(store_url)

    yield page

    allure.attach(
        page.screenshot(full_page=True),
        name="final screen",
        attachment_type=allure.attachment_type.PNG,
    )
    report = getattr(request.node, "rep_call", None)
    if report is not None and report.failed:
        trace = tmp_path / "trace.zip"
        context.tracing.stop(path=trace)
        allure.attach.file(trace, name="playwright trace", extension="zip")
    else:
        context.tracing.stop()
    context.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Expose each phase's result to fixtures (used to attach the trace on failure)."""
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)
