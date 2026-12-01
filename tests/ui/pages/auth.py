"""Authentication and local static-asset page objects."""

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from tests.ui.pages.base import BasePage
from tests.ui.pages.dashboard import DashboardPage


class LoginPage(BasePage):
    """Page object for `/login`."""

    USERNAME = (By.ID, "username")
    PASSWORD = (By.ID, "password")
    SUBMIT = (By.CSS_SELECTOR, "form button[type='submit']")
    HEADING = (By.TAG_NAME, "h4")

    def open(self):
        return super().open("/login")

    def request_protected_dashboard(self):
        self.driver.get(f"{self.base_url}/dashboard")
        self.wait.until(EC.url_contains("/login"))
        return self

    def is_loaded(self):
        return self.wait_for_heading(self.HEADING, "Login")

    def submit_credentials(self, username, password):
        self.find(self.USERNAME).send_keys(username)
        self.find(self.PASSWORD).send_keys(password)
        self.click(self.SUBMIT)
        self.wait.until(
            lambda driver: "/dashboard" in driver.current_url
            or bool(driver.find_elements(*self.FLASH))
        )
        return self

    def login(self, username, password):
        self.submit_credentials(username, password)
        self.wait.until(EC.url_contains("/dashboard"))
        return DashboardPage(self.driver, self.base_url)


class SignupPage(BasePage):
    """Page object for `/signup`."""

    USERNAME = (By.ID, "username")
    EMAIL = (By.ID, "email")
    PASSWORD = (By.ID, "password")
    PASSWORD_ERROR = (By.ID, "passwordError")
    SUBMIT = (By.CSS_SELECTOR, "form button[type='submit']")

    def open(self):
        return super().open("/signup")

    def register(self, username, email, password):
        self.find(self.USERNAME).send_keys(username)
        self.find(self.EMAIL).send_keys(email)
        self.find(self.PASSWORD).send_keys(password)
        self.click(self.SUBMIT)
        self.wait.until(
            lambda driver: "/login" in driver.current_url
            or bool(driver.find_element(*self.PASSWORD_ERROR).text.strip())
            or bool(driver.find_elements(*self.FLASH))
        )
        return self

    def password_error_text(self):
        return self.wait.until(
            lambda driver: driver.find_element(*self.PASSWORD_ERROR).text.strip()
        )


class LoginPageAssets(BasePage):
    """Browser-visible check that local CSS, JS, and Bootstrap assets loaded."""

    def open(self):
        return super().open("/login")

    def local_assets_are_applied(self):
        return self.wait.until(
            lambda driver: driver.execute_script(
                "return getComputedStyle(document.body).backgroundColor === 'rgb(248, 249, 250)' "
                "&& typeof window.updateStock === 'function' "
                "&& typeof window.bootstrap === 'object' "
                "&& typeof window.bootstrap.Modal === 'function';"
            )
        )
