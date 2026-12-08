"""Browser-driven end-to-end tests for auth.

Runs against the live app and the selenium grid started by
``docker compose -f docker/docker-compose.dev.yml up``, so it uses the
seeded development database rather than the test database. Run with::

    rosemary test auth --e2e
"""

import uuid

import pyotp
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from tests.selenium_support import close_driver, get_host_for_selenium_testing, initialize_driver

pytestmark = pytest.mark.e2e


def _log_in(driver, host, email, password="1234"):
    driver.get(f"{host}/login")
    driver.find_element(By.NAME, "email").send_keys(email)
    driver.find_element(By.NAME, "password").send_keys(password)
    driver.find_element(By.ID, "submit").click()
    WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href="/logout"]')))


def _sign_up_fresh_user(driver, host):
    unique_email = f"selenium_role_{uuid.uuid4().hex[:8]}@example.com"
    driver.get(f"{host}/signup/")
    driver.find_element(By.NAME, "name").send_keys("Role")
    driver.find_element(By.NAME, "surname").send_keys("Tester")
    driver.find_element(By.NAME, "email").send_keys(unique_email)
    driver.find_element(By.NAME, "password").send_keys("1234")
    driver.find_element(By.ID, "submit").click()
    WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href="/logout"]')))
    return unique_email


def _scroll_and_click(driver, element):
    WebDriverWait(driver, 15).until(lambda d: d.execute_script("return document.readyState") == "complete")
    driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'});", element)
    WebDriverWait(driver, 15).until(EC.element_to_be_clickable(element))
    driver.execute_script(
        "if (arguments[0].form && typeof arguments[0].form.requestSubmit === 'function') {"
        " arguments[0].form.requestSubmit(arguments[0]);"
        "} else { arguments[0].click(); }",
        element,
    )


def test_login_with_seeded_user_reaches_the_dashboard():
    driver = initialize_driver()
    try:
        host = get_host_for_selenium_testing()
        driver.get(f"{host}/login")

        driver.find_element(By.NAME, "email").send_keys("user1@example.com")
        driver.find_element(By.NAME, "password").send_keys("1234")
        driver.find_element(By.ID, "submit").click()

        # The logout control is an icon link, so match on its href rather than
        # on link text.
        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href="/logout"]')))
        assert driver.current_url.rstrip("/") == host.rstrip("/")
    finally:
        close_driver(driver)


def test_login_with_wrong_password_keeps_the_user_on_the_form():
    driver = initialize_driver()
    try:
        host = get_host_for_selenium_testing()
        driver.get(f"{host}/login")

        driver.find_element(By.NAME, "email").send_keys("user1@example.com")
        driver.find_element(By.NAME, "password").send_keys("definitely-not-the-password")
        driver.find_element(By.ID, "submit").click()

        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.NAME, "password")))
        assert "/login" in driver.current_url
        assert not driver.find_elements(By.CSS_SELECTOR, 'a[href="/logout"]')
    finally:
        close_driver(driver)


def test_anonymous_user_is_redirected_from_admin_users_to_login():
    driver = initialize_driver()
    try:
        host = get_host_for_selenium_testing()
        driver.get(f"{host}/admin/users")

        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.NAME, "password")))
        assert "/login" in driver.current_url
        assert not driver.find_elements(By.CSS_SELECTOR, 'a[href="/logout"]')
    finally:
        close_driver(driver)


def test_non_admin_user_receives_403_on_admin_users():
    driver = initialize_driver()
    try:
        host = get_host_for_selenium_testing()
        _log_in(driver, host, "user2@example.com")
        driver.get(f"{host}/admin/users")

        heading = WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, "h1")))
        assert heading.text.strip() == "403"
        assert "Forbidden" in driver.find_element(By.CSS_SELECTOR, "p.lead").text
    finally:
        close_driver(driver)


def test_admin_panel_protects_self_role_and_updates_isolated_user_role_with_flash_alert():
    driver = initialize_driver()
    try:
        host = get_host_for_selenium_testing()
        temp_email = _sign_up_fresh_user(driver, host)

        driver.get(f"{host}/logout")
        WebDriverWait(driver, 15).until(lambda d: not d.find_elements(By.CSS_SELECTOR, 'a[href="/logout"]'))

        _log_in(driver, host, "user1@example.com")
        driver.get(f"{host}/admin/users")

        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, "table.table")))
        assert "User Roles Management" in driver.find_element(By.CSS_SELECTOR, "h1").text

        admin_row = driver.find_element(
            By.XPATH, "//table//tbody//tr[td[contains(normalize-space(), 'user1@example.com')]]"
        )
        assert "(You)" in admin_row.text
        assert "admin" in admin_row.text
        assert not admin_row.find_element(By.CSS_SELECTOR, "select.form-select").is_enabled()
        assert not admin_row.find_element(By.TAG_NAME, "button").is_enabled()

        target_row = driver.find_element(
            By.XPATH, f"//table//tbody//tr[td[contains(normalize-space(), '{temp_email}')]]"
        )
        assert "user" in target_row.find_element(By.CSS_SELECTOR, "td:nth-child(5)").text

        Select(target_row.find_element(By.CSS_SELECTOR, 'select[name="role"]')).select_by_value("curator")
        _scroll_and_click(driver, target_row.find_element(By.CSS_SELECTOR, 'button[type="submit"]'))

        alert = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".alert.alert-success .alert-message"))
        )
        assert f"Role of {temp_email} updated to curator." in alert.text

        updated_row = driver.find_element(
            By.XPATH, f"//table//tbody//tr[td[contains(normalize-space(), '{temp_email}')]]"
        )
        assert "curator" in updated_row.find_element(By.CSS_SELECTOR, "td:nth-child(5)").text
        selected_role = Select(updated_row.find_element(By.NAME, "role")).first_selected_option.get_attribute("value")
        assert selected_role == "curator"
    finally:
        close_driver(driver)


def test_two_factor_auth_full_lifecycle():
    driver = initialize_driver()
    try:
        host = get_host_for_selenium_testing()
        temp_email = _sign_up_fresh_user(driver, host)

        # 1. Open 2FA setup page and verify QR code + manual secret.
        driver.get(f"{host}/profile/2fa")
        secret_el = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "code.user-select-all"))
        )
        secret = secret_el.text.strip()
        qr_img = driver.find_element(By.CSS_SELECTOR, 'img[alt="2FA QR Code"]')
        assert qr_img.get_attribute("src").startswith("data:image/png;base64,")

        # 2. Activate 2FA with valid TOTP code and verify recovery codes appear.
        driver.find_element(By.NAME, "code").send_keys(pyotp.TOTP(secret).now())
        _scroll_and_click(driver, driver.find_element(By.ID, "submit"))
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.XPATH, "//span[contains(@class, 'badge') and text()='Enabled']"))
        )
        assert "Save Your Single-Use Recovery Codes" in driver.page_source

        # 3. Log out and verify /login redirects to /login/2fa without authenticating yet.
        driver.get(f"{host}/logout")
        WebDriverWait(driver, 15).until(lambda d: not d.find_elements(By.CSS_SELECTOR, 'a[href="/logout"]'))

        driver.get(f"{host}/login")
        driver.find_element(By.NAME, "email").send_keys(temp_email)
        driver.find_element(By.NAME, "password").send_keys("1234")
        _scroll_and_click(driver, driver.find_element(By.ID, "submit"))

        WebDriverWait(driver, 15).until(lambda d: "/login/2fa" in d.current_url)
        assert not driver.find_elements(By.CSS_SELECTOR, 'a[href="/logout"]')

        # 4. Complete 2FA challenge with valid TOTP code.
        driver.find_element(By.NAME, "code").send_keys(pyotp.TOTP(secret).now())
        _scroll_and_click(driver, driver.find_element(By.ID, "submit"))
        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href="/logout"]')))

        # 5. Disable 2FA with valid TOTP code.
        driver.get(f"{host}/profile/2fa")
        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.NAME, "code")))
        driver.find_element(By.NAME, "code").send_keys(pyotp.TOTP(secret).now())
        _scroll_and_click(driver, driver.find_element(By.ID, "submit"))
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.XPATH, "//span[contains(@class, 'badge') and text()='Disabled']"))
        )
    finally:
        close_driver(driver)
