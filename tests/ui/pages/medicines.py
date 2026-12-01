"""Medicine inventory, form, sale, and stock-modal page objects."""

from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select

from tests.ui.pages.base import BasePage


class MedicineListPage(BasePage):
    """Page object for `/medicines` inventory table, search, and row actions."""

    ROWS = (By.CSS_SELECTOR, "table tbody tr")
    CELLS = (By.TAG_NAME, "td")
    EDIT_ACTION = (By.LINK_TEXT, "Edit")
    SELL_ACTION = (By.LINK_TEXT, "Sell")
    DELETE_ACTION = (By.LINK_TEXT, "Delete")
    STOCK_BUTTONS = (By.CSS_SELECTOR, "button[data-bs-target]")
    SEARCH = (By.NAME, "search")
    SEARCH_SUBMIT = (By.CSS_SELECTOR, "form button[type='submit']")
    EMPTY_MESSAGE = (By.CSS_SELECTOR, ".card-body .text-muted")
    EMPTY_TEXT = "No medicines found."
    QUANTITY_COLUMN = 3

    def open(self):
        return super().open("/medicines")

    def search(self, text):
        field = self.find(self.SEARCH)
        field.clear()
        field.send_keys(text)
        field.send_keys(Keys.RETURN)
        self.wait.until(
            lambda driver: parse_qs(urlparse(driver.current_url).query).get("search") == [text]
        )
        self.wait_for_table_or_empty(self.ROWS, self.EMPTY_MESSAGE, self.EMPTY_TEXT)
        return self

    def rows(self):
        return self.wait_for_table_or_empty(self.ROWS, self.EMPTY_MESSAGE, self.EMPTY_TEXT)

    def row_names(self):
        return [row.find_elements(*self.CELLS)[0].text.strip() for row in self.rows()]

    def has_row(self, name):
        return name in self.row_names()

    def row(self, name):
        return self.wait.until(
            lambda driver: next(
                (
                    row
                    for row in driver.find_elements(*self.ROWS)
                    if row.find_elements(*self.CELLS)
                    and row.find_elements(*self.CELLS)[0].text.strip() == name
                ),
                False,
            )
        )

    def quantity(self, name):
        cells = self.row(name).find_elements(*self.CELLS)
        return int(cells[self.QUANTITY_COLUMN].text.strip())

    def empty_message(self):
        return self.wait_for_empty_message(self.EMPTY_MESSAGE, self.EMPTY_TEXT)

    def edit(self, name):
        self.row(name).find_element(*self.EDIT_ACTION).click()
        return EditMedicinePage(self.driver, self.base_url)

    def sell(self, name):
        self.row(name).find_element(*self.SELL_ACTION).click()
        return SellMedicinePage(self.driver, self.base_url)

    def open_stock_modal(self, name):
        row = self.row(name)
        stock_button = next(
            button
            for button in row.find_elements(*self.STOCK_BUTTONS)
            if "Stock" in button.text
        )
        modal_id = stock_button.get_attribute("data-bs-target").lstrip("#")
        stock_button.click()
        modal = StockModalPage(self.driver, self.base_url, modal_id)
        modal.wait_until_open()
        return modal

    def delete(self, name):
        self.row(name).find_element(*self.DELETE_ACTION).click()
        self.wait.until(EC.alert_is_present()).accept()
        self.wait.until(
            lambda driver: all(
                row.find_elements(*self.CELLS)[0].text.strip() != name
                for row in driver.find_elements(*self.ROWS)
            )
        )


class AddMedicinePage(BasePage):
    """Page object for `/add_medicine`."""

    FORM = (By.CSS_SELECTOR, "form")
    NAME = (By.ID, "name")
    BATCH = (By.ID, "batch_number")
    CATEGORY = (By.ID, "category")
    QUANTITY = (By.ID, "quantity")
    PRICE = (By.ID, "price")
    LOW_STOCK = (By.ID, "low_stock_alert")
    EXPIRY = (By.ID, "expiry_date")
    SUBMIT = (By.CSS_SELECTOR, "form button[type='submit']")

    def open(self):
        return super().open("/add_medicine")

    def fill(self, name, batch, quantity=9, price="7.50", expiry=None, low_stock_alert=5):
        self.find(self.NAME).send_keys(name)
        self.find(self.BATCH).send_keys(batch)
        Select(self.find(self.CATEGORY)).select_by_value("tablet")
        self.find(self.QUANTITY).send_keys(str(quantity))
        self.find(self.PRICE).send_keys(price)
        low_stock = self.find(self.LOW_STOCK)
        low_stock.clear()
        low_stock.send_keys(str(low_stock_alert))
        expiry_value = expiry or (date.today() + timedelta(days=150)).isoformat()
        self.driver.execute_script(
            "arguments[0].value = arguments[1];"
            "arguments[0].dispatchEvent(new Event('input', {bubbles: true}));"
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
            self.find(self.EXPIRY),
            expiry_value,
        )
        return self

    def add(self, name, batch, quantity=9, price="7.50", expiry=None, low_stock_alert=5):
        self.fill(name, batch, quantity, price, expiry=expiry, low_stock_alert=low_stock_alert)
        self.click(self.SUBMIT)
        self.wait.until(EC.url_contains("/medicines"))
        return MedicineListPage(self.driver, self.base_url)

    def submit_expired_date(self, name, batch, expiry):
        self.fill(name, batch, expiry=expiry)
        # Submit through the DOM to exercise the server-side validation despite
        # the browser's min-date constraint on this input.
        self.driver.execute_script("arguments[0].submit();", self.find(self.FORM))
        self.wait.until(EC.visibility_of_element_located(self.FLASH))
        return self


class EditMedicinePage(BasePage):
    """Page object for `/edit_medicine/<id>`."""

    NAME = (By.ID, "name")
    SUBMIT = (By.CSS_SELECTOR, "form button[type='submit']")

    def update_name(self, name):
        field = self.find(self.NAME)
        field.clear()
        field.send_keys(name)
        self.click(self.SUBMIT)
        self.wait.until(EC.url_contains("/medicines"))
        return MedicineListPage(self.driver, self.base_url)


class SellMedicinePage(BasePage):
    """Page object for `/sell_medicine/<id>`."""

    FORM = (By.CSS_SELECTOR, "form")
    QUANTITY = (By.ID, "quantity")
    CUSTOMER = (By.ID, "customer_name")
    SUBMIT = (By.CSS_SELECTOR, "form button[type='submit']")

    def submit_sale(self, quantity, customer, bypass_client_limit=False):
        quantity_field = self.find(self.QUANTITY)
        quantity_field.clear()
        quantity_field.send_keys(str(quantity))
        self.find(self.CUSTOMER).send_keys(customer)
        if bypass_client_limit:
            self.driver.execute_script(
                "arguments[0].removeAttribute('max'); arguments[0].form.submit();",
                quantity_field,
            )
        else:
            self.click(self.SUBMIT)
        self.wait.until(
            lambda driver: "/medicines" in driver.current_url
            or bool(driver.find_elements(*self.FLASH))
        )
        if "/medicines" in self.driver.current_url:
            return MedicineListPage(self.driver, self.base_url)
        return self


class StockModalPage(BasePage):
    """Page object for the Bootstrap stock-update modal on `/medicines`."""

    def __init__(self, driver, base_url, modal_id):
        super().__init__(driver, base_url)
        self.modal_id = modal_id
        self.modal = (By.ID, modal_id)

    def wait_until_open(self):
        return self.wait.until(EC.visibility_of_element_located(self.modal))

    def heading(self):
        return self.find((By.CSS_SELECTOR, f"#{self.modal_id} .modal-title")).text.strip()

    def current_quantity(self):
        return int(self.find((By.CSS_SELECTOR, f"#{self.modal_id} .modal-body label strong")).text)
