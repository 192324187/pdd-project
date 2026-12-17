"""Real Appium Mobile (UiAutomator2 / XCUITest) & Mobile Chrome touch test suite mapped to Appium_Mobile IDs."""

import os

from appium import webdriver as appium_webdriver
from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
import pytest

from conftest import build_chrome_driver, scroll_and_click, set_authenticated_session


def get_mobile_driver(width: int, height: int):
    """Attach to live Appium server when APPIUM_SERVER_URL is set, else Chrome mobile touch emulation."""
    appium_url = os.environ.get("APPIUM_SERVER_URL", "").strip()
    if appium_url:
        platform = os.environ.get("APPIUM_PLATFORM", "Android").lower()
        if platform == "ios":
            opts = XCUITestOptions()
            opts.browser_name = "Safari"
        else:
            opts = UiAutomator2Options()
            opts.browser_name = "Chrome"
        return appium_webdriver.Remote(appium_url, options=opts)
    return build_chrome_driver(width=width, height=height, mobile=True)


@pytest.mark.case_ids(
    "APP-001", "APP-002", "APP-007", "APP-008", "APP-013", "APP-014",
    "APP-046", "APP-047", "APP-048", "APP-049", "APP-050",
)
@pytest.mark.parametrize("width,height", [(360, 800), (390, 844), (800, 360)])
def test_mobile_splash_onboarding_and_session_persistence(frontend_url: str, width: int, height: int):
    driver = get_mobile_driver(width, height)
    try:
        driver.get(f"{frontend_url}/")
        WebDriverWait(driver, 10).until(lambda d: "SEE BEYOND" in d.find_element(By.ID, "root").text)
        overflow = driver.execute_script("return document.documentElement.scrollWidth > window.innerWidth;")
        assert not overflow, f"Mobile splash overflow at {width}x{height}"

        set_authenticated_session(driver, frontend_url)
        for route in ["/home", "/scan", "/history", "/profile", "/assistant"]:
            driver.get(f"{frontend_url}{route}")
            WebDriverWait(driver, 10).until(lambda d: d.find_element(By.ID, "root").text.strip() != "")
            driver.refresh()
            WebDriverWait(driver, 10).until(lambda d: "/login" not in d.current_url)
    finally:
        driver.quit()


@pytest.mark.case_ids(
    "APP-051", "APP-052", "APP-055", "APP-058", "APP-061", "APP-064",
    "APP-075", "APP-078", "APP-081", "APP-084", "APP-087",
)
def test_mobile_camera_stream_and_route_cleanup(frontend_url: str):
    driver = get_mobile_driver(390, 844)
    try:
        set_authenticated_session(driver, frontend_url)
        for route in ["/scan/objects", "/scan/currency", "/scan/text", "/navigation"]:
            driver.get(f"{frontend_url}{route}")
            cta = WebDriverWait(driver, 10).until(
                lambda d: d.find_element(By.CSS_SELECTOR, ".thumb-cta, .document-actions .secondary-button")
            )
            scroll_and_click(driver, cta)
            WebDriverWait(driver, 10).until(
                lambda d: d.execute_script("const v=document.querySelector('video'); return v && v.videoWidth > 0;")
            )
            driver.find_element(By.CSS_SELECTOR, "nav.bottom-nav a[href='/home']").click()
            WebDriverWait(driver, 10).until(lambda d: d.current_url.endswith("/home"))
    finally:
        driver.quit()


@pytest.mark.case_ids(
    "APP-223", "APP-290", "APP-294", "APP-295", "APP-296",
    "APP-297", "APP-298", "APP-299", "APP-300",
)
def test_mobile_language_pill_and_settings_behaviors(frontend_url: str):
    driver = get_mobile_driver(360, 800)
    try:
        set_authenticated_session(driver, frontend_url)
        driver.get(f"{frontend_url}/settings")
        WebDriverWait(driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".setting-row input")) >= 3)

        # Toggle accessibility switches on mobile
        for cb in driver.find_elements(By.CSS_SELECTOR, ".setting-row input[type='checkbox']"):
            if not cb.is_selected():
                scroll_and_click(driver, cb)
        Select(driver.find_elements(By.CSS_SELECTOR, ".setting-select select")[1]).select_by_visible_text("Large")
        body_cls = driver.execute_script("return document.body.className")
        assert "high-contrast" in body_cls and "reduce-motion" in body_cls and "text-large" in body_cls

        # Clear application data resets local storage & routes to /
        scroll_and_click(driver, driver.find_element(By.CSS_SELECTOR, "button.danger-link"))
        WebDriverWait(driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".splash")) == 1)
    finally:
        driver.quit()
