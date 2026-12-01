"""Dashboard and dashboard-alerts page objects."""

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from tests.ui.pages.base import BasePage


class DashboardPage(BasePage):
    """Page object for `/dashboard` summary cards and navigation."""

    HEADING = (By.TAG_NAME, "h2")
    LOGOUT = (By.PARTIAL_LINK_TEXT, "Logout")
    ADD_MEDICINE_LINK = (By.LINK_TEXT, "Add Medicine")
    VIEW_MEDICINES_LINK = (By.LINK_TEXT, "View All Medicines")

    def open(self):
        return super().open("/dashboard")

    def is_loaded(self):
        return self.wait_for_heading(self.HEADING, "Dashboard")

    def logout(self):
        from tests.ui.pages.auth import LoginPage

        self.click(self.LOGOUT)
        self.wait.until(EC.url_contains("/login"))
        return LoginPage(self.driver, self.base_url)

    def go_to_add_medicine(self):
        from tests.ui.pages.medicines import AddMedicinePage

        self.click(self.ADD_MEDICINE_LINK)
        self.wait.until(EC.url_contains("/add_medicine"))
        return AddMedicinePage(self.driver, self.base_url)

    def go_to_medicines(self):
        from tests.ui.pages.medicines import MedicineListPage

        self.click(self.VIEW_MEDICINES_LINK)
        self.wait.until(EC.url_contains("/medicines"))
        return MedicineListPage(self.driver, self.base_url)


class DashboardAlertsPage(DashboardPage):
    """Page object for the Expiring Soon and Low Stock alert panels on `/dashboard`."""

    CARD_HEADER = (By.CSS_SELECTOR, ".card-header")
    ALERT_ITEM = (By.CSS_SELECTOR, ".list-group-item")
    ALERT_ITEM_TITLE = (By.TAG_NAME, "h6")
    EMPTY_TEXT = (By.CSS_SELECTOR, ".card-body .text-muted")

    EXPIRING_SOON_HEADER = "Expiring Soon"
    LOW_STOCK_HEADER = "Low Stock Alerts"
    EMPTY_EXPIRING_TEXT = "No medicines expiring soon."
    EMPTY_LOW_STOCK_TEXT = "No low stock alerts."

    def _alert_card(self, header_text):
        def _find_card(driver):
            for card in driver.find_elements(*self.CARD):
                headers = card.find_elements(*self.CARD_HEADER)
                if headers and header_text in headers[0].text:
                    return card
            return False

        return self.wait.until(_find_card)

    def _alert_names(self, header_text):
        card = self._alert_card(header_text)
        return [
            item.find_element(*self.ALERT_ITEM_TITLE).text.strip()
            for item in card.find_elements(*self.ALERT_ITEM)
        ]

    def _alert_empty_message(self, header_text, expected_text):
        def _find_empty(driver):
            card = self._alert_card(header_text)
            for msg in card.find_elements(*self.EMPTY_TEXT):
                if msg.text.strip() == expected_text:
                    return msg.text.strip()
            return False

        return self.wait.until(_find_empty)

    def expiring_soon_names(self):
        return self._alert_names(self.EXPIRING_SOON_HEADER)

    def has_expiring_soon(self, name):
        return name in self.expiring_soon_names()

    def expiring_soon_empty_message(self):
        return self._alert_empty_message(self.EXPIRING_SOON_HEADER, self.EMPTY_EXPIRING_TEXT)

    def low_stock_names(self):
        return self._alert_names(self.LOW_STOCK_HEADER)

    def has_low_stock(self, name):
        return name in self.low_stock_names()

    def low_stock_empty_message(self):
        return self._alert_empty_message(self.LOW_STOCK_HEADER, self.EMPTY_LOW_STOCK_TEXT)
