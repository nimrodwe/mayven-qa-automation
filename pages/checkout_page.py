import allure

from pages.base_page import BasePage, parse_money


class CheckoutPage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        # Customer field name (as in test_data.json) -> its input on the form
        self.inputs = {
            "email": page.locator("#coEmail"),
            "name": page.locator("#coName"),
            "city": page.locator("#coCity"),
            "street": page.locator("#coStreet"),
            "phone": page.locator("#coPhone"),
        }
        # Customer field name -> the error message under its input
        self.field_errors = {
            "email": page.locator("#coEmail-e"),
            "name": page.locator("#coName-e"),
            "city": page.locator("#coCity-e"),
            "street": page.locator("#coStreet-e"),
            "phone": page.locator("#coPhone-e"),
        }
        self.terms_checkbox = page.locator("#coTerms")
        self.terms_error = page.locator("#coTerms-e")
        self.pickup_option = page.locator("input[name='method'][value='pickup']")
        self.place_order_button = page.get_by_role("button", name="ביצוע הזמנה (דמו)")
        self.discount_row = page.locator("#coDiscRow")
        self.discount_value = page.locator("#coDisc")
        self.shipping_value = page.locator("#coShip")
        self.total_value = page.locator("#coTotal")
        self.payments_select = page.locator("#coInst")
        self.payment_options = self.payments_select.locator("option")
        self.payments_message = page.locator("#instMsg")  # e.g. "3 תשלומים של ₪66"

    @allure.step("Fill customer details")
    def fill_details(self, customer):
        for field, value in customer.items():
            self.logger.info(f"Fill {field}: '{value}'")
            self.fill(self.inputs[field], value)

    @allure.step("Accept the terms")
    def accept_terms(self):
        self.logger.info("Accept the terms")
        self.check(self.terms_checkbox)

    @allure.step("Choose pickup from a pickup point")
    def choose_pickup(self):
        self.logger.info("Choose pickup from a pickup point")
        self.check(self.pickup_option)

    @allure.step("Place the order")
    def place_order(self):
        self.logger.info("Place the order")
        self.click(self.place_order_button)

    @allure.step("Complete the order with valid details")
    def complete_order(self, customer):
        self.fill_details(customer)
        self.accept_terms()
        self.place_order()

    def payment_choices(self):
        """How many payment options the customer can pick from."""
        choices = self.payment_options.count()
        self.logger.info(f"Payment options offered: up to {choices}")
        return choices

    @allure.step("Split the payment into {payments} payments")
    def choose_payments(self, payments):
        self.logger.info(f"Split the payment into {payments} payments")
        self.select(self.payments_select, str(payments))

    def payment_amount(self):
        """One payment's amount, from the message 'N תשלומים של ₪X'."""
        message = self.get_text(self.payments_message)
        amount_text = message.split("של")[-1]
        amount = parse_money(amount_text)
        self.logger.info(f"Split payment message: '{message}' -> ₪{amount:g} each")
        return amount

    def discount(self):
        if not self.is_visible(self.discount_row):
            self.logger.info("Checkout discount: none")
            return 0
        discount = self.get_price(self.discount_value)
        self.logger.info(f"Checkout discount: ₪{discount:g}")
        return discount

    def shipping(self):
        shipping = self.get_price(self.shipping_value)
        self.logger.info(f"Checkout shipping: ₪{shipping:g}")
        return shipping

    def total(self):
        total = self.get_price(self.total_value)
        self.logger.info(f"Checkout total: ₪{total:g}")
        return total
