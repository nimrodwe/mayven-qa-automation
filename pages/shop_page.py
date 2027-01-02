import allure

from pages.base_page import BasePage
from pages.cart_drawer import CartDrawer


class ShopPage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.shop_menu_button = page.get_by_role("navigation").get_by_role("button", name="חנות", exact=True)
        self.product_cards = page.locator("#grid .p")
        # A sale card has a "-25%" tag, a set card has a "חוסכים ₪49" (you save) tag, a plain card has no tag
        self.plain_cards = self.product_cards.filter(has_not=page.locator(".tag"))
        self.sale_cards = self.product_cards.filter(has=page.locator(".tag", has_text="%"))
        self.set_cards = self.product_cards.filter(has=page.locator(".tag", has_text="חוסכים"))
        # Parts inside a product card
        self.card_name = page.get_by_role("heading")
        self.card_price_value = page.locator(".price b")
        self.card_add_button = page.get_by_role("button", name="הוספה לעגלה")
        self.cart = CartDrawer(page)

    def product_card(self, name):
        """The product card with this name (if two products share the name, the first one)."""
        return self.product_cards.filter(has=self.card_name.get_by_text(name, exact=True)).first

    @allure.step("Open the shop")
    def open(self):
        self.logger.info("Open the shop")
        self.click(self.shop_menu_button)

    @allure.step("Find a '{product_type}' product in the shop")
    def find_product(self, product_type):
        """Read the name of the first 'plain', 'sale' or 'set' product on the page."""
        total_products = self.product_cards.count()
        self.logger.info(f"The shop shows {total_products} products")

        # Case 1: the shop is empty - nothing to buy, stop the test
        if total_products == 0:
            self.logger.error("The shop has no products, there is nothing to buy")
            raise AssertionError("The shop has no products, there is nothing to buy")

        if product_type == "plain":
            cards = self.plain_cards
        elif product_type == "sale":
            cards = self.sale_cards
        else:
            cards = self.set_cards
        matching_products = cards.count()
        self.logger.info(f"Found {matching_products} '{product_type}' products")

        # Case 2: no product of this kind - buy the first product instead
        if matching_products == 0:
            name = self.get_text(self.product_cards.first.locator(self.card_name))
            self.logger.warning(f"No '{product_type}' product in the shop, buying the first product instead: '{name}'")
            return name

        # Case 3: found one - buy the first product of this kind
        name = self.get_text(cards.first.locator(self.card_name))
        self.logger.info(f"Buying the first '{product_type}' product: '{name}'")
        return name

    @allure.step("Read the price of '{name}'")
    def card_price(self, name):
        price = self.get_price(self.product_card(name).locator(self.card_price_value))
        self.logger.info(f"Price on the '{name}' card: ₪{price:g}")
        return price

    @allure.step("Add '{name}' to the cart")
    def add_to_cart(self, name):
        self.logger.info(f"Add '{name}' to the cart")
        self.click(self.product_card(name).locator(self.card_add_button))
        self.cart.close()  # the cart opens after adding; close it to keep shopping

    def checkout_with(self, name):
        """Add one product and go straight to checkout."""
        self.add_to_cart(name)
        self.cart.open()
        self.cart.go_to_checkout()
