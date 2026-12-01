"""Expired medicines report page object."""

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from tests.ui.pages.base import BasePage
from tests.ui.pages.medicines import MedicineListPage


class ExpiredMedicinesPage(BasePage):
    """Page object for `/expired_medicines`."""

    HEADING = (By.TAG_NAME, "h2")
    BACK_TO_MEDICINES = (By.LINK_TEXT, "Back to Medicines")
    ROWS = (By.CSS_SELECTOR, "table tbody tr")
    CELLS = (By.TAG_NAME, "td")
    EMPTY_MESSAGE = (By.CSS_SELECTOR, ".card-body .text-muted")
    EMPTY_TEXT = "No expired medicines found. Great job!"

    def open(self):
        return super().open("/expired_medicines")

    def is_loaded(self):
        return self.wait_for_heading(self.HEADING, "Expired Medicines")

    def total_expired_items(self):
        return int(self.summary_card_value("Total Expired Items"))

    def total_expired_value(self):
        return self.summary_card_value("Total Expired Value")

    def rows(self):
        return self.wait_for_table_or_empty(self.ROWS, self.EMPTY_MESSAGE, self.EMPTY_TEXT)

    def medicine_names(self):
        return [row.find_elements(*self.CELLS)[0].text.strip() for row in self.rows()]

    def has_medicine(self, name):
        return name in self.medicine_names()

    def empty_message(self):
        return self.wait_for_empty_message(self.EMPTY_MESSAGE, self.EMPTY_TEXT)

    def back_to_medicines(self):
        self.click(self.BACK_TO_MEDICINES)
        self.wait.until(EC.url_contains("/medicines"))
        return MedicineListPage(self.driver, self.base_url)
