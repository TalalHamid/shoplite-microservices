"""Selenium tests of the complete application: browser, services and database."""
import os
import uuid

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def place_order(driver, customer, quantity):
    """Fill in the order form, submit it and return the message shown."""
    driver.find_element(By.ID, "customer").send_keys(customer)
    box = driver.find_element(By.ID, "quantity")
    box.clear()
    box.send_keys(str(quantity))
    driver.find_element(By.ID, "order-button").click()
    message = WebDriverWait(driver, 20).until(EC.visibility_of_element_located((By.ID, "message")))
    return message.text


def first_stock(driver):
    return int(driver.find_element(By.CSS_SELECTOR, ".product .stock").text)


def test_products_are_listed(driver):
    assert driver.title == "ShopLite - Products"
    assert len(driver.find_elements(By.CLASS_NAME, "product")) == 12


def test_recommendations_are_shown(driver):
    items = driver.find_elements(By.CSS_SELECTOR, "#recommendations li")
    assert len(items) == 3
    assert all(" + " in item.text for item in items)


def test_order_is_saved_and_listed(driver):
    customer = f"Customer {uuid.uuid4().hex[:8]}"
    assert "placed for" in place_order(driver, customer, 2)
    assert customer in driver.find_element(By.ID, "orders").text


def test_order_reduces_stock(driver, base_url):
    before = first_stock(driver)
    place_order(driver, "Stock Test", 3)
    driver.get(base_url)
    assert first_stock(driver) == before - 3


def test_order_without_name_is_rejected(driver):
    assert "Customer name is required" in place_order(driver, " ", 1)


def test_navigation_to_orders(driver):
    driver.find_element(By.ID, "nav-orders").click()
    WebDriverWait(driver, 20).until(EC.title_is("ShopLite - Orders"))


@pytest.mark.skipif(os.environ.get("DEMO_FAILURE") != "true", reason="Runs only for the failure demo")
def test_deliberate_failure_for_demo(driver):
    """Fails on purpose, to show the screenshot and that later stages stop."""
    assert driver.title == "This title is wrong on purpose"
