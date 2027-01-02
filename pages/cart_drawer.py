import allure

from pages.base_page import BasePage


class CartDrawer(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.drawer = page.locator("#drawer")
        self.cart_button = page.get_by_role("button", name="עגלה", exact=True)
        self.close_button = self.drawer.get_by_role("button", name="סגירה")
        self.cart_lines = page.locator("#lines .line")
        self.line_price_value = page.locator(".lp")  # inside a cart line
        self.plus_button = page.locator("button[data-d='1']")  # inside a cart line
        self.coupon_input = page.get_by_placeholder("קוד קופון")
        self.apply_coupon_button = page.get_by_role("button", name="החלה")
        self.discount_row = page.locator("#discRow")
        self.discount_value = page.locator("#disc")
        self.shipping_value = page.locator("#ship")
        self.total_value = page.locator("#total")
        self.checkout_button = page.get_by_role("button", name="לקופה")

    def cart_line(self, name):
        """The cart line of the product with this name."""
        return self.cart_lines.filter(has=self.page.get_by_text(name, exact=True))

    @allure.step("Open the cart")
    def open(self):
        self.logger.info("Open the cart")
        self.click(self.cart_button)

    @allure.step("Close the cart")
    def close(self):
        self.logger.info("Close the cart")
        self.click(self.close_button)

    @allure.step("Apply coupon '{code}'")
    def apply_coupon(self, code):
        self.logger.info(f"Apply coupon '{code}'")
        self.fill(self.coupon_input, code)
        self.click(self.apply_coupon_button)

    @allure.step("Set '{name}' to {quantity} in the cart")
    def set_quantity(self, name, quantity):
        """Raise a product from 1 to this quantity with its + button."""
        self.logger.info(f"Set '{name}' to {quantity} in the cart")
        for _ in range(quantity - 1):
            self.click(self.cart_line(name).locator(self.plus_button))

    def line_price(self, name):
        price = self.get_price(self.cart_line(name).locator(self.line_price_value))
        self.logger.info(f"Cart line price of '{name}': ₪{price:g}")
        return price

    def discount(self):
        if not self.is_visible(self.discount_row):
            self.logger.info("Cart discount: none")
            return 0
        discount = self.get_price(self.discount_value)
        self.logger.info(f"Cart discount: ₪{discount:g}")
        return discount

    def shipping(self):
        shipping = self.get_price(self.shipping_value)
        self.logger.info(f"Cart shipping: ₪{shipping:g}")
        return shipping

    def total(self):
        total = self.get_price(self.total_value)
        self.logger.info(f"Cart total: ₪{total:g}")
        return total

    @allure.step("Go to checkout")
    def go_to_checkout(self):
        self.logger.info("Go to checkout")
        self.click(self.checkout_button)
