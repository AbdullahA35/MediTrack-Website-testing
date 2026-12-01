"""Base page object with shared wait, locator, and table/card helpers."""

import os

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class BasePage:
    """Shared browser wait and element interaction helpers for all page objects."""

    FLASH = (By.CSS_SELECTOR, ".alert.alert-dismissible")
    BODY = (By.TAG_NAME, "body")
    CARD = (By.CSS_SELECTOR, ".card")
    CARD_TITLE = (By.CSS_SELECTOR, ".card-title")
    CARD_TEXT = (By.CSS_SELECTOR, ".card-text")

    def __init__(self, driver, base_url):
        self.driver = driver
        self.base_url = base_url.rstrip("/")
        timeout = float(os.environ.get("MEDITRACK_UI_WAIT_SECONDS", "8"))
        self.wait = WebDriverWait(driver, timeout)

    def open(self, path):
        self.driver.get(f"{self.base_url}{path}")
        return self

    def find(self, locator):
        return self.wait.until(EC.visibility_of_element_located(locator))

    def click(self, locator):
        self.wait.until(EC.element_to_be_clickable(locator)).click()

    def flash_text(self):
        return self.find(self.FLASH).text.strip()

    def visible_body_text(self):
        return self.find(self.BODY).text

    def wait_for_heading(self, locator, expected_text):
        """Wait until any matching heading element contains `expected_text`."""
        return self.wait.until(
            lambda driver: any(
                expected_text in heading.text.strip()
                for heading in driver.find_elements(*locator)
            )
        )

    def wait_for_table_or_empty(self, rows_locator, empty_locator, empty_text):
        """Wait until table rows appear or the page's empty-state text is shown."""
        self.wait.until(
            lambda driver: driver.find_elements(*rows_locator)
            or any(
                message.text.strip() == empty_text
                for message in driver.find_elements(*empty_locator)
            )
        )
        return self.driver.find_elements(*rows_locator)

    def wait_for_empty_message(self, empty_locator, empty_text):
        """Wait until the expected empty-state message is visible and return it."""
        return self.wait.until(
            lambda driver: next(
                (
                    message.text.strip()
                    for message in driver.find_elements(*empty_locator)
                    if message.text.strip() == empty_text
                ),
                False,
            )
        )

    def summary_card_value(self, title):
        """Return the `.card-text` string for the summary card matching `title`."""
        def _find_value(driver):
            for card in driver.find_elements(*self.CARD):
                titles = card.find_elements(*self.CARD_TITLE)
                if titles and titles[0].text.strip() == title:
                    return card.find_element(*self.CARD_TEXT).text.strip()
            return False

        return self.wait.until(_find_value)
