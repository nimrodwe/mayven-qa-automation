from pages.base_page import BasePage


class ThankYouPage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.heading = page.get_by_role("heading", name="תודה, ההזמנה התקבלה")
        # Each order detail is a <dt>label</dt><dd>value</dd> pair: take the <dd> right after its label
        self.name_value = page.locator("#thanksList dt:text-is('שם') + dd")
        self.phone_value = page.locator("#thanksList dt:text-is('טלפון') + dd")
        self.email_value = page.locator("#thanksList dt:text-is('אימייל') + dd")
        self.address_value = page.locator("#thanksList dt:text-is('כתובת') + dd")
        self.shipping_method_value = page.locator("#thanksList dt:text-is('שיטת משלוח') + dd")
        self.payment_value = page.locator("#thanksList dt:text-is('תשלום') + dd")
        self.amount_value = page.locator("#thanksList dt:text-is('סכום לתשלום') + dd")

    def order_details(self):
        """Everything the confirmation page shows about the order."""
        order = {
            "name": self.get_text(self.name_value),
            "phone": self.get_text(self.phone_value),
            "email": self.get_text(self.email_value),
            "address": self.get_text(self.address_value),
            "shipping_method": self.get_text(self.shipping_method_value),
            "payment": self.get_text(self.payment_value),
            "amount": self.get_price(self.amount_value),
        }
        self.logger.info(f"Order confirmation: {order}")
        return order
