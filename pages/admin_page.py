import allure

from pages.base_page import BasePage


class AdminPage(BasePage):
    """The store's admin screen, used to create a product with an exact price."""

    def __init__(self, page):
        super().__init__(page)
        self.admin_menu_button = page.get_by_role("navigation").get_by_role("button", name="ניהול")
        self.product_name_input = page.get_by_label("שם המוצר")
        self.price_input = page.get_by_label("מחיר (₪)", exact=True)
        self.add_product_button = page.get_by_role("button", name="הוספה לחנות")

    @allure.step("Open the admin screen")
    def open(self):
        self.logger.info("Open the admin screen")
        self.click(self.admin_menu_button)

    @allure.step("Create product '{name}' priced ₪{price}")
    def add_product(self, name, price):
        self.logger.info(f"Create product '{name}' priced ₪{price}")
        self.fill(self.product_name_input, name)
        self.fill(self.price_input, str(price))
        self.click(self.add_product_button)
