import logging

import allure
import pytest
from playwright.sync_api import expect

from pages.cart_drawer import CartDrawer
from pages.checkout_page import CheckoutPage
from pages.shop_page import ShopPage
from tests.conftest import TEST_CASES, case_name, check_value

logger = logging.getLogger(__name__)


@pytest.mark.code_change
@pytest.mark.release
@pytest.mark.sale_day
@allure.parent_suite("Promotions")
@allure.suite("WELCOME10 coupon")
@allure.severity(allure.severity_level.CRITICAL)
@allure.title("Coupon: {coupon[case]}")
@pytest.mark.parametrize("coupon", TEST_CASES["coupon"], ids=case_name)
def test_coupon(page, test_data, coupon):
    shop = ShopPage(page)
    cart = CartDrawer(page)
    checkout = CheckoutPage(page)

    shop.open()
    product = shop.find_product(coupon["product_type"])
    price = shop.card_price(product)
    percent = test_data["store_rules"]["coupon_percent"]
    if coupon["product_type"] == "plain":
        discount = price * percent / 100
        coupon_rule = f"WELCOME10 takes {percent}% off regular products, in any letter case"
    else:
        discount = 0
        coupon_rule = "WELCOME10 does not apply to products on sale or sets"
    logger.info(f"Expected: ₪{discount:g} coupon discount on '{product}' (₪{price:g})")

    shop.add_to_cart(product)
    cart.open()
    expect(cart.cart_line(product), f"'{product}' is in the cart").to_be_visible()  # hard stop
    cart.apply_coupon(coupon["code"])
    check_value(cart.discount(), discount, "Coupon discount in the cart", coupon_rule)

    cart.go_to_checkout()
    expect(checkout.place_order_button, "the checkout page is open").to_be_visible()  # hard stop
    check_value(checkout.discount(), discount, "Coupon discount at checkout", coupon_rule)
