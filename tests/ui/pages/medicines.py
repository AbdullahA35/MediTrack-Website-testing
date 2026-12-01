"""Medicine inventory, form, sale, and stock-modal page objects."""

from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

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
    CATEGORY = (By.NAME, "category")
    CLEAR_FILTERS = (By.LINK_TEXT, "Clear Filters")
    CATEGORY_COLUMN = 1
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

    def filter_by_category(self, category):
        """Pick `category` in the dropdown and submit the filter form."""
        Select(self.find(self.CATEGORY)).select_by_value(category)
        self.click(self.SEARCH_SUBMIT)
        self.wait.until(
            lambda driver: parse_qs(urlparse(driver.current_url).query).get("category") == [category]
        )
        self.wait_for_table_or_empty(self.ROWS, self.EMPTY_MESSAGE, self.EMPTY_TEXT)
        return self

    def clear_filters(self):
        self.click(self.CLEAR_FILTERS)
        self.wait.until(
            lambda driver: "category" not in parse_qs(urlparse(driver.current_url).query)
        )
        self.wait_for_table_or_empty(self.ROWS, self.EMPTY_MESSAGE, self.EMPTY_TEXT)
        return self

    def selected_category(self):
        """Return the value of the option currently selected in the filter dropdown."""
        return Select(self.find(self.CATEGORY)).first_selected_option.get_attribute("value")

    def category_options(self):
        return [
            option.get_attribute("value")
            for option in Select(self.find(self.CATEGORY)).options
        ]

    def row_categories(self):
        """Category badge text for every visible row, in table order."""
        return [
            row.find_elements(*self.CELLS)[self.CATEGORY_COLUMN].text.strip()
            for row in self.rows()
        ]

    def has_clear_filters(self):
        return bool(self.driver.find_elements(*self.CLEAR_FILTERS))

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

    def _click_delete(self, name):
        """Click Delete for `name` and return the native confirm dialog."""
        self.row(name).find_element(*self.DELETE_ACTION).click()
        return self.wait.until(EC.alert_is_present())

    def delete(self, name):
        """Delete `name`, accepting the confirmation dialog."""
        self._click_delete(name).accept()
        self.wait.until(
            lambda driver: all(
                row.find_elements(*self.CELLS)[0].text.strip() != name
                for row in driver.find_elements(*self.ROWS)
            )
        )

    def delete_confirmation_text(self, name):
        """Open the delete confirmation, return its text, and cancel it."""
        alert = self._click_delete(name)
        text = alert.text
        alert.dismiss()
        return text

    def cancel_delete(self, name):
        """Click Delete for `name` but dismiss the confirmation. Returns the dialog text."""
        return self.delete_confirmation_text(name)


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

    def fill(
        self, name, batch, quantity=9, price="7.50", expiry=None, low_stock_alert=5, category="tablet"
    ):
        self.find(self.NAME).send_keys(name)
        self.find(self.BATCH).send_keys(batch)
        Select(self.find(self.CATEGORY)).select_by_value(category)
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

    def add(
        self, name, batch, quantity=9, price="7.50", expiry=None, low_stock_alert=5, category="tablet"
    ):
        self.fill(
            name, batch, quantity, price,
            expiry=expiry, low_stock_alert=low_stock_alert, category=category,
        )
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

    def quantity_limit(self):
        """The `max` attribute the template sets from the available stock."""
        return int(self.find(self.QUANTITY).get_attribute("max"))

    def submit_blocked_by_browser(self, quantity, customer, settle_seconds=1.5):
        """Submit through the real button and report what the browser's validation did.

        Returns a dict with `rangeOverflow`, `rangeUnderflow`, `valid`, `message`,
        and `submitted` (True if the page navigated or the server flashed a message).
        """
        quantity_field = self.find(self.QUANTITY)
        quantity_field.clear()
        quantity_field.send_keys(str(quantity))
        self.find(self.CUSTOMER).send_keys(customer)
        self.click(self.SUBMIT)

        state = self.driver.execute_script(
            "const v = arguments[0].validity;"
            "return {rangeOverflow: v.rangeOverflow, rangeUnderflow: v.rangeUnderflow,"
            " valid: v.valid, message: arguments[0].validationMessage};",
            quantity_field,
        )
        try:
            WebDriverWait(self.driver, settle_seconds).until(
                lambda driver: "/sell_medicine" not in driver.current_url
                or bool(driver.find_elements(*self.FLASH))
            )
            state["submitted"] = True
        except TimeoutException:
            state["submitted"] = False
        return state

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
        self.last_alert_text = None

    def wait_until_open(self):
        return self.wait.until(EC.visibility_of_element_located(self.modal))

    def heading(self):
        return self.find((By.CSS_SELECTOR, f"#{self.modal_id} .modal-title")).text.strip()

    def current_quantity(self):
        return int(self.find((By.CSS_SELECTOR, f"#{self.modal_id} .modal-body label strong")).text)

    def update_stock(self, action, quantity, notes=""):
        """Fill and submit the modal, accept the success dialog, and wait for the reload.

        `action` is the option value: "add" (stock in) or "sell" (stock out).
        Returns a fresh MedicineListPage; the dialog text is kept in `last_alert_text`.
        """
        prefix = f"#{self.modal_id}"
        Select(self.find((By.CSS_SELECTOR, f"{prefix} select[name='action']"))).select_by_value(action)
        quantity_field = self.find((By.CSS_SELECTOR, f"{prefix} input[name='quantity']"))
        quantity_field.clear()
        quantity_field.send_keys(str(quantity))
        if notes:
            self.find((By.CSS_SELECTOR, f"{prefix} textarea[name='notes']")).send_keys(notes)

        old_page = self.driver.find_element(By.TAG_NAME, "html")
        self.click((By.CSS_SELECTOR, f"{prefix} .modal-footer .btn-primary"))
        alert = self.wait.until(EC.alert_is_present())
        self.last_alert_text = alert.text
        alert.accept()
        # script.js reloads the page ~500 ms after a successful update.
        self.wait.until(EC.staleness_of(old_page))
        return MedicineListPage(self.driver, self.base_url)
