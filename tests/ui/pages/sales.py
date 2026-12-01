"""Sales history page object."""

from selenium.webdriver.common.by import By

from tests.ui.pages.base import BasePage


class SalesPage(BasePage):
    """Page object for `/sales`."""

    HEADING = (By.TAG_NAME, "h2")
    ROWS = (By.CSS_SELECTOR, "table tbody tr")
    EMPTY_MESSAGE = (By.CSS_SELECTOR, ".card-body .text-muted")
    EMPTY_TEXT = "No sales records found."

    def open(self):
        return super().open("/sales")

    def is_loaded(self):
        return self.wait_for_heading(self.HEADING, "Sales History")

    def rows(self):
        return self.wait_for_table_or_empty(self.ROWS, self.EMPTY_MESSAGE, self.EMPTY_TEXT)

    def contains_text(self, text):
        return text in self.visible_body_text()
