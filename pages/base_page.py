import logging
import re

from playwright.sync_api import Locator, Page
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError


def parse_money(text: str) -> float:
    """Turn a price like '₪178', '-₪9.90' or 'חינם' (free) into a number."""
    number = re.search(r"\d+(?:\.\d+)?", text.replace(",", ""))
    return float(number.group()) if number else 0.0


class BasePage:
    """Common actions for all pages. Playwright waits for each element by itself;
    each action writes a DEBUG log line, and logs the error if it fails.
    The pages log each business step (INFO) on top of these."""

    def __init__(self, page: Page):
        self.page = page
        self.logger = logging.getLogger(self.__class__.__name__)

    def click(self, element: Locator):
        try:
            self.logger.debug(f"Click element: {element}")
            element.click()
        except PlaywrightTimeoutError:
            self.logger.exception(f"Failed to click element: {element}")
            raise

    def fill(self, element: Locator, text: str):
        try:
            self.logger.debug(f"Fill '{text}' in element: {element}")
            element.fill(text)
        except PlaywrightTimeoutError:
            self.logger.exception(f"Failed to fill element: {element}")
            raise

    def check(self, element: Locator):
        try:
            self.logger.debug(f"Check element: {element}")
            element.check()
        except PlaywrightTimeoutError:
            self.logger.exception(f"Failed to check element: {element}")
            raise

    def select(self, element: Locator, value: str):
        try:
            self.logger.debug(f"Select '{value}' in element: {element}")
            element.select_option(value)
        except PlaywrightTimeoutError:
            self.logger.exception(f"Failed to select '{value}' in element: {element}")
            raise

    def get_text(self, element: Locator) -> str:
        try:
            text = element.inner_text().strip()
            self.logger.debug(f"Element text: {text}")
            return text
        except PlaywrightTimeoutError:
            self.logger.exception(f"Failed to get text from element: {element}")
            raise

    def get_price(self, element: Locator) -> float:
        return parse_money(self.get_text(element))

    def is_visible(self, element: Locator) -> bool:
        return element.is_visible()
