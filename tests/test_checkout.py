import logging

import allure
import pytest
from playwright.sync_api import expect
from pytest_check import check

from pages.admin_page import AdminPage
from pages.cart_drawer import CartDrawer
from pages.checkout_page import CheckoutPage
from pages.shop_page import ShopPage
from pages.thank_you_page import ThankYouPage
from tests.conftest import TEST_CASES, case_name, check_value

logger = logging.getLogger(__name__)


@pytest.mark.code_change
@pytest.mark.release
@pytest.mark.sale_day
@allure.parent_suite("Checkout")
@allure.suite("Purchase end to end")
@allure.severity(allure.severity_level.BLOCKER)
@pytest.mark.parametrize("purchase", TEST_CASES["purchase"], ids=case_name)
@allure.title("Buy: {purchase[case]}")
def test_purchase(page, test_data, purchase):
    customer = test_data["customer"]
    rules = test_data["store_rules"]
    admin = AdminPage(page)
    shop = ShopPage(page)
    cart = CartDrawer(page)
    checkout = CheckoutPage(page)
    thank_you = ThankYouPage(page)

    # Step 1: open the shop with the product to buy
    if "price" in purchase:
        # Price cases: create a plain product at that exact price in the admin screen
        product = test_data["admin_product_name"]
        admin.open()
        admin.add_product(product, purchase["price"])
        shop.open()
    else:
        shop.open()
        product = shop.find_product(purchase["product_type"])
    expect(shop.product_card(product), f"'{product}' is in the shop").to_be_visible()  # hard stop

    # Step 2: work out what the customer should pay
    price = shop.card_price(product)
    assert price > 0, f"'{product}' has no valid price: ₪{price:g}"  # hard stop
    if price >= rules["free_shipping_from"]:
        shipping = 0
    else:
        shipping = rules["shipping_fee"]
    total = price + shipping
    shipping_rule = f"delivery costs ₪{rules['shipping_fee']}, and is free from ₪{rules['free_shipping_from']}"
    total_rule = f"it should be the price ₪{price:g} + delivery ₪{shipping:g}"
    logger.info(f"Expected: ₪{price:g} + ₪{shipping:g} shipping = ₪{total:g}")

    # Step 3: the cart shows the card price, the shipping and the total
    with allure.step(f"Cart shows ₪{price:g} + ₪{shipping:g} shipping = ₪{total:g}"):
        shop.add_to_cart(product)
        cart.open()
        expect(cart.cart_line(product), f"'{product}' is in the cart").to_be_visible()  # hard stop
        check_value(cart.line_price(product), price, "Price in the cart", "the cart must charge the price shown on the product")
        check_value(cart.shipping(), shipping, "Delivery in the cart", shipping_rule)
        check_value(cart.total(), total, "Cart total", total_rule)

    # Step 4: checkout shows the same shipping and total as the cart
    with allure.step(f"Checkout shows ₪{shipping:g} shipping and ₪{total:g} total"):
        cart.go_to_checkout()
        expect(checkout.place_order_button, "the checkout page is open").to_be_visible()  # hard stop
        check_value(checkout.shipping(), shipping, "Delivery at checkout", shipping_rule)
        check_value(checkout.total(), total, "Checkout total", total_rule)

    # Step 5: place the order and check the confirmation page
    with allure.step(f"Confirmation shows the customer details and ₪{total:g} paid"):
        checkout.complete_order(customer)
        expect(thank_you.heading, "the order was placed").to_be_visible()  # hard stop
        order = thank_you.order_details()
        expected_address = f'{customer["street"]}, {customer["city"]}'
        check_value(order["name"], customer["name"], "Name on the confirmation", "it should be the name that was typed", unit="")
        check_value(order["phone"], customer["phone"], "Phone on the confirmation", "it should be the phone that was typed", unit="")
        check_value(order["email"], customer["email"], "Email on the confirmation", "it should be the email that was typed", unit="")
        check_value(order["address"], expected_address, "Address on the confirmation", "it should be the address that was typed", unit="")
        check_value(order["shipping_method"], test_data["courier_shipping"], "Delivery method on the confirmation", "the customer chose home delivery", unit="")
        check_value(order["amount"], total, "Amount paid", total_rule)


@pytest.mark.daily
@pytest.mark.release
@allure.parent_suite("Checkout")
@allure.suite("Split payments")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.parametrize("split_payment", TEST_CASES["split_payment"], ids=case_name)
@allure.title("Pay: {split_payment[case]}")
def test_split_payment(page, test_data, split_payment):
    rules = test_data["store_rules"]
    quantity = split_payment["quantity"]
    payments = split_payment["payments"]
    shop = ShopPage(page)
    cart = CartDrawer(page)
    checkout = CheckoutPage(page)
    thank_you = ThankYouPage(page)

    # A product from the shop, bought in a quantity that passes the large order line
    shop.open()
    product = shop.find_product(split_payment["product_type"])
    price = shop.card_price(product)
    goods = price * quantity
    if goods >= rules["free_shipping_from"]:
        shipping = 0
    else:
        shipping = rules["shipping_fee"]
    total = goods + shipping
    total_rule = f"it should be {quantity} x ₪{price:g} as on the product card + delivery ₪{shipping:g}"
    if total >= rules["large_order_from"]:
        max_payments = rules["max_payments_large_order"]
    else:
        max_payments = rules["max_payments"]
    logger.info(f"Expected: up to {max_payments} payments for a ₪{total:g} order, paying in {payments}")

    shop.add_to_cart(product)
    cart.open()
    expect(cart.cart_line(product), f"'{product}' is in the cart").to_be_visible()  # hard stop
    cart.set_quantity(product, quantity)
    cart.go_to_checkout()
    expect(checkout.place_order_button, "the checkout page is open").to_be_visible()  # hard stop
    check_value(checkout.total(), total, "Checkout total", total_rule)

    with allure.step(f"Up to {max_payments} payments are offered"):
        payments_rule = f"orders from ₪{rules['large_order_from']} can be split into up to {rules['max_payments_large_order']} payments, smaller ones into up to {rules['max_payments']}"
        check_value(checkout.payment_choices(), max_payments, "Payment options offered", payments_rule, unit="")

    with allure.step(f"Pay ₪{total:g} in {payments} payments"):
        checkout.choose_payments(payments)
        if payments > 1:
            payment = checkout.payment_amount()
            paid = round(payment * payments)  # each payment is rounded to agorot
            logger.info(f"{payments} x ₪{payment:g} = ₪{paid:g} paid in total")
            check_value(paid, total, f"{payments} payments add up to", f"together they must cover {quantity} x ₪{price:g} as on the product card")

    with allure.step(f"Confirmation: {payments} payments, ₪{total:g} paid"):
        checkout.complete_order(test_data["customer"])
        expect(thank_you.heading, "the order was placed").to_be_visible()  # hard stop
        order = thank_you.order_details()
        if payments > 1:
            if f"{payments} תשלומים" not in order["payment"]:
                check.fail(f"Payment on the confirmation: '{order['payment']}' – it should show the {payments} payments that were chosen")
        check_value(order["amount"], total, "Amount paid", total_rule)


@pytest.mark.code_change
@pytest.mark.release
@pytest.mark.sale_day
@allure.parent_suite("Checkout")
@allure.suite("Pickup point")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.parametrize("pickup", TEST_CASES["pickup"], ids=case_name)
@allure.title("Pickup: {pickup[case]}")
def test_pickup(page, test_data, pickup):
    rules = test_data["store_rules"]
    product = test_data["admin_product_name"]
    price = pickup["price"]
    if price >= rules["free_shipping_from"]:
        shipping = 0
    else:
        shipping = rules["pickup_fee"]
    total = price + shipping
    pickup_rule = f"pickup costs ₪{rules['pickup_fee']}, and is free from ₪{rules['free_shipping_from']}"
    total_rule = f"it should be the price ₪{price} + pickup ₪{shipping}"
    logger.info(f"Expected: ₪{price} + ₪{shipping} pickup = ₪{total}")
    admin = AdminPage(page)
    shop = ShopPage(page)
    checkout = CheckoutPage(page)
    thank_you = ThankYouPage(page)

    admin.open()
    admin.add_product(product, price)
    shop.open()
    expect(shop.product_card(product), f"'{product}' is in the shop").to_be_visible()  
    shop.checkout_with(product)
    expect(checkout.place_order_button, "the checkout page is open").to_be_visible() 

    with allure.step(f"Checkout with pickup: ₪{shipping} shipping, ₪{total} total"):
        checkout.choose_pickup()
        check_value(checkout.shipping(), shipping, "Pickup price", pickup_rule)
        check_value(checkout.total(), total, "Checkout total", total_rule)

    with allure.step(f"Confirmation: ₪{total} paid"):
        checkout.complete_order(test_data["customer"])
        expect(thank_you.heading, "the order was placed").to_be_visible()
        order = thank_you.order_details()
        check_value(order["amount"], total, "Amount paid", total_rule)
