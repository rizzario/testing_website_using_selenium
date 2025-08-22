import sys
import time
from datetime import date, timedelta

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.alert import Alert
from selenium.webdriver.chrome.options import Options

#pytest -v tests/test_insurance_form_e2e.py::test_full_quote_submission

# ====== CHANGE THIS TO YOUR LIVE URL ======
#BASE_URL = "https://rizzario.github.io/beautiful-insurance-form/" #Main repo URL
BASE_URL = "https://rizzario.github.io/remove-some-insurance-form/"  #Test repo URL

# --- Helpers ---
def wait_click(driver, locator, timeout=10):
    el = WebDriverWait(driver, timeout).until(EC.element_to_be_clickable(locator))
    el.click()
    return el

def wait_visible(driver, locator, timeout=10):
    return WebDriverWait(driver, timeout).until(EC.visibility_of_element_located(locator))

def set_value(driver, locator, value, clear=True):
    el = wait_visible(driver, locator)
    if clear:
        el.clear()
    el.send_keys(value)
    return el

def select_by_value(driver, locator, value):
    el = wait_visible(driver, locator)
    Select(el).select_by_value(value)
    return el

def select_by_text(driver, locator, text):
    el = wait_visible(driver, locator)
    Select(el).select_by_visible_text(text)
    return el

@pytest.fixture(scope="module")
def driver():
    # Headless Chrome; Selenium Manager will fetch the driver automatically (Selenium 4.6+)
    opts = Options()
    #opts.add_argument("--headless=new")
    #opts.add_argument("--window-size=1400,900")
    d = webdriver.Chrome(options=opts)
    d.maximize_window()
    d.get(BASE_URL)
    yield d
    d.quit()

def test_full_quote_submission(driver):
    # Ensure app loaded
    wait_visible(driver, (By.XPATH, "//h1[contains(., 'Practice Insurance Quote')]"))

    # ===== Step 0: Vehicle =====
    select_by_text(driver, (By.ID, "make"), "Toyota")
    set_value(driver, (By.ID, "enginePerformance"), "130")
    # Use a valid date (yyyy-mm-dd)
    set_value(driver, (By.ID, "manufactureDate"), "2020-05-15")
    set_value(driver, (By.ID, "seats"), "5")
    select_by_text(driver, (By.ID, "fuel"), "Petrol")
    set_value(driver, (By.ID, "listPrice"), "28000")
    set_value(driver, (By.ID, "licensePlate"), "ABC-1234")
    set_value(driver, (By.ID, "annualMileage"), "15000")

    wait_click(driver, (By.XPATH, "//button[normalize-space()='Next']"))

    # ===== Step 1: Insurant =====
    set_value(driver, (By.ID, "firstName"), "Alex")
    set_value(driver, (By.ID, "lastName"), "Mora")
    set_value(driver, (By.ID, "birthDate"), "1996-01-15")
    # Gender radios have name="gender" → pick by label text
    wait_click(driver, (By.XPATH, "//label[.='Male']/input"))
    set_value(driver, (By.ID, "street"), "1 Main St")
    select_by_text(driver, (By.ID, "country"), "Thailand")
    set_value(driver, (By.ID, "zip"), "10110")
    set_value(driver, (By.ID, "city"), "Bangkok")
    select_by_text(driver, (By.ID, "occupation"), "Employee")

    # Hobbies (checkboxes) – choose two
    wait_click(driver, (By.XPATH, "//label[normalize-space()='Hiking']/input"))
    wait_click(driver, (By.XPATH, "//label[normalize-space()='Cooking']/input"))

    wait_click(driver, (By.XPATH, "//button[normalize-space()='Next']"))

    # ===== Step 2: Product =====
    start = (date.today() + timedelta(days=7)).strftime("%Y-%m-%d")
    set_value(driver, (By.ID, "startDate"), start)
    select_by_value(driver, (By.ID, "insuranceSum"), "5000000")
    select_by_value(driver, (By.ID, "damage"), "full")

    # Optional products
    for label in ["Legal Protection", "Glass Protection"]:
        wait_click(driver, (By.XPATH, f"//label[normalize-space()='{label}']/input"))

    # Courtesy car = Yes
    wait_click(driver, (By.XPATH, "//label[normalize-space()='Yes']/input"))

    wait_click(driver, (By.XPATH, "//button[normalize-space()='Next']"))

    # ===== Step 3: Price =====
    # Select the "Plus" plan card
    wait_click(driver, (By.XPATH, "//button[.//div[@class='text-sm font-semibold' and normalize-space()='Plus']]"))

    wait_click(driver, (By.XPATH, "//button[normalize-space()='Next']"))

    # ===== Step 4: Review =====
    # Basic sanity checks on review details
    wait_visible(driver, (By.XPATH, "//h3[normalize-space()='Vehicle']"))
    wait_visible(driver, (By.XPATH, "//dd[contains(., 'Toyota')]"))
    wait_visible(driver, (By.XPATH, "//h3[normalize-space()='Insurant']"))
    wait_visible(driver, (By.XPATH, "//dd[contains(., 'Bangkok')]"))

    # Submit
    wait_click(driver, (By.XPATH, "//button[normalize-space()='Submit']"))

    # Success message block should appear
    success = wait_visible(
        driver,
        (By.XPATH, "//*[contains(., 'Submitted successfully') and contains(@class,'text-emerald-900')]"),
    )
    assert success is not None

def test_validation_alerts(driver):
    """
    Negative test: go back to step 0, clear a required field, and expect the alert.
    """
    # Navigate back to step 0 via Back buttons
    for _ in range(5):
        buttons = driver.find_elements(By.XPATH, "//button[normalize-space()='Back']")
        if not buttons:
            break
        buttons[0].click()
        time.sleep(0.2)

    # Clear a required field and try Next
    set_value(driver, (By.ID, "enginePerformance"), "", clear=True)
    wait_click(driver, (By.XPATH, "//button[normalize-space()='Next']"))

    # Expect a browser alert with validation text
    WebDriverWait(driver, 5).until(EC.alert_is_present())
    alert = Alert(driver)
    text = alert.text
    alert.accept()
    assert "Engine performance is required" in text
