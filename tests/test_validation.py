import logging

import allure
import pytest
from pytest_check import check
from playwright.sync_api import expect

from pages.checkout_page import CheckoutPage
from pages.shop_page import ShopPage
from pages.thank_you_page import ThankYouPage
from tests.conftest import TEST_CASES, case_name

logger = logging.getLogger(__name__)


@pytest.mark.code_change
@allure.parent_suite("Checkout form")
@allure.suite("Terms")
@allure.severity(allure.severity_level.CRITICAL)
@allure.title("Order without accepting the terms")
def test_no_terms(page, test_data):
    product = test_data["validation_product"]
    shop = ShopPage(page)
    checkout = CheckoutPage(page)

    shop.open()
    shop.checkout_with(product)
    expect(checkout.place_order_button, "the checkout page is open").to_be_visible()  # hard stop
    checkout.fill_details(test_data["customer"])  # valid details
    expect(checkout.terms_checkbox, "the terms box is not checked").not_to_be_checked()  # hard stop
    logger.info("Expected: an error under the terms box")
    checkout.place_order()

    expect(checkout.terms_error, "an error is shown under the terms box").to_be_visible()  # hard stop


@pytest.mark.daily
@allure.parent_suite("Checkout form")
@allure.suite("Customer details")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.parametrize("bad_input", TEST_CASES["bad_input"], ids=case_name)
@allure.title("Details: {bad_input[case]}")
def test_invalid_details(page, test_data, bad_input):
    product = test_data["validation_product"]
    shop = ShopPage(page)
    checkout = CheckoutPage(page)
    thank_you = ThankYouPage(page)

    shop.open()
    shop.checkout_with(product)
    expect(checkout.place_order_button, "the checkout page is open").to_be_visible()  # hard stop
    field = bad_input["field"]
    customer = {**test_data["customer"], field: bad_input["value"]}  # valid details with one field broken
    logger.info(f"Expected: the order is blocked with an error on '{field}' ({bad_input['case']})")

    checkout.fill_details(customer)
    checkout.accept_terms()
    checkout.place_order()

    if not checkout.is_visible(checkout.field_errors[field]):
        check.fail(f"No error next to the {field} – an invalid {field} must show an error")
    if thank_you.is_visible(thank_you.heading):
        check.fail(f"The order went through – an order with an invalid {field} must be blocked")
