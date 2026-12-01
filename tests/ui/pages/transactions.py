"""Transactions history page object."""

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from tests.ui.pages.base import BasePage
from tests.ui.pages.medicines import MedicineListPage


class TransactionsPage(BasePage):
    """Page object for `/transactions`."""

    HEADING = (By.TAG_NAME, "h2")
    BACK_TO_MEDICINES = (By.LINK_TEXT, "Back to Medicines")
    ROWS = (By.CSS_SELECTOR, "table tbody tr")
    CELLS = (By.TAG_NAME, "td")
    EMPTY_MESSAGE = (By.CSS_SELECTOR, ".card-body .text-muted")
    EMPTY_TEXT = "No transactions found."

    def open(self):
        return super().open("/transactions")

    def is_loaded(self):
        return self.wait_for_heading(self.HEADING, "Transactions")

    def rows(self):
        return self.wait_for_table_or_empty(self.ROWS, self.EMPTY_MESSAGE, self.EMPTY_TEXT)

    def entries(self):
        """Return parsed transaction rows as dicts."""
        result = []
        for row in self.rows():
            cells = row.find_elements(*self.CELLS)
            result.append(
                {
                    "date": cells[0].text.strip(),
                    "medicine": cells[1].text.strip(),
                    "batch_number": cells[2].text.strip(),
                    "type": cells[3].text.strip(),
                    "quantity": int(cells[4].text.strip()),
                    "notes": cells[5].text.strip(),
                }
            )
        return result

    def has_transaction(self, medicine, transaction_type=None, quantity=None):
        """Check whether a matching transaction row is rendered."""
        for entry in self.entries():
            if entry["medicine"] != medicine:
                continue
            if transaction_type is not None and entry["type"] != transaction_type:
                continue
            if quantity is not None and entry["quantity"] != quantity:
                continue
            return True
        return False

    def empty_message(self):
        return self.wait_for_empty_message(self.EMPTY_MESSAGE, self.EMPTY_TEXT)

    def back_to_medicines(self):
        self.click(self.BACK_TO_MEDICINES)
        self.wait.until(EC.url_contains("/medicines"))
        return MedicineListPage(self.driver, self.base_url)
