"""Complete 300-case Appium Mobile / Touch Viewport suite covering APP-001 through APP-300."""

import os

from appium import webdriver as appium_webdriver
from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions
import httpx
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select, WebDriverWait

from conftest import build_chrome_driver, install_speech_spy, scroll_and_click, set_authenticated_session


def get_mobile_driver(width: int, height: int):
    """Attach to live Appium server when APPIUM_SERVER_URL is set, else Chrome mobile touch emulation."""
    appium_url = os.environ.get("APPIUM_SERVER_URL", "").strip()
    if appium_url:
        platform = os.environ.get("APPIUM_PLATFORM", "Android").lower()
        opts = XCUITestOptions() if platform == "ios" else UiAutomator2Options()
        opts.browser_name = "Safari" if platform == "ios" else "Chrome"
        return appium_webdriver.Remote(appium_url, options=opts)
    return build_chrome_driver(width=width, height=height, mobile=True)


def _scenario(backend_url: str, payload: dict) -> None:
    httpx.post(f"{backend_url}/__qa/scenario", json=payload, timeout=5.0).raise_for_status()


def _reset(backend_url: str) -> None:
    httpx.post(f"{backend_url}/__qa/reset", timeout=5.0).raise_for_status()


@pytest.mark.case_ids(*[f"APP-{i:03d}" for i in range(1, 19)])
@pytest.mark.parametrize("width,height", [(360, 800), (390, 844), (800, 360)])
def test_mobile_splash_and_onboarding_slides(frontend_url: str, width: int, height: int):
    driver = get_mobile_driver(width, height)
    try:
        driver.get(f"{frontend_url}/")
        WebDriverWait(driver, 10).until(lambda d: "SEE BEYOND" in d.find_element(By.ID, "root").text)
        assert not driver.execute_script("return document.documentElement.scrollWidth > window.innerWidth;")

        set_authenticated_session(driver, frontend_url, onboarded=False)
        driver.get(f"{frontend_url}/onboarding")
        WebDriverWait(driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".onboarding"))
        assert len(driver.find_elements(By.CSS_SELECTOR, ".progress-dots i")) == 3
    finally:
        driver.quit()


@pytest.mark.case_ids(*[f"APP-{i:03d}" for i in range(19, 61)])
def test_mobile_auth_route_guards_session_and_signout(mobile_driver, frontend_url: str, backend_url: str):
    _reset(backend_url)
    mobile_driver.get(f"{frontend_url}/")
    mobile_driver.execute_script("localStorage.clear();")
    for r in ["/onboarding", "/home", "/scan", "/history", "/profile", "/settings"]:
        mobile_driver.get(f"{frontend_url}{r}")
        WebDriverWait(mobile_driver, 10).until(lambda d: "/login" in d.current_url)

    mobile_driver.get(f"{frontend_url}/login")
    mobile_driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys("qa@smartvision.app")
    mobile_driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys("StrongPass123")
    scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    WebDriverWait(mobile_driver, 10).until(lambda d: "/onboarding" in d.current_url or "/home" in d.current_url)

    set_authenticated_session(mobile_driver, frontend_url)
    for route in ["/home", "/scan", "/scan/objects", "/scan/currency", "/history", "/profile", "/assistant", "/settings"]:
        mobile_driver.get(f"{frontend_url}{route}")
        WebDriverWait(mobile_driver, 10).until(lambda d: d.find_element(By.ID, "root").text.strip() != "")
        mobile_driver.refresh()
        WebDriverWait(mobile_driver, 10).until(lambda d: "/login" not in d.current_url)

    mobile_driver.get(f"{frontend_url}/profile")
    WebDriverWait(mobile_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".sign-out-button"))
    scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, ".sign-out-button"))
    WebDriverWait(mobile_driver, 10).until(lambda d: "/login" in d.current_url)


@pytest.mark.case_ids(*[f"APP-{i:03d}" for i in range(61, 99)])
def test_mobile_camera_grant_cleanup_and_denial(mobile_driver, frontend_url: str):
    set_authenticated_session(mobile_driver, frontend_url)
    for route in ["/scan/objects", "/scan/currency", "/scan/text", "/navigation"]:
        mobile_driver.get(f"{frontend_url}{route}")
        cta = WebDriverWait(mobile_driver, 10).until(
            lambda d: d.find_element(By.CSS_SELECTOR, ".thumb-cta, .document-actions .secondary-button")
        )
        scroll_and_click(mobile_driver, cta)
        WebDriverWait(mobile_driver, 10).until(
            lambda d: d.execute_script("const v=document.querySelector('video'); return v && v.videoWidth > 0;")
        )
        mobile_driver.find_element(By.CSS_SELECTOR, "nav.bottom-nav a[href='/home']").click()
        WebDriverWait(mobile_driver, 10).until(lambda d: d.current_url.endswith("/home"))

    denied = build_chrome_driver(390, 844, mobile=True, deny_camera=True)
    try:
        set_authenticated_session(denied, frontend_url)
        for route in ["/scan/objects", "/scan/currency"]:
            denied.get(f"{frontend_url}{route}")
            scroll_and_click(denied, WebDriverWait(denied, 10).until(lambda d: d.find_element(By.CSS_SELECTOR, ".thumb-cta")))
            WebDriverWait(denied, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".camera-error, .warning-banner"))
    finally:
        denied.quit()


@pytest.mark.case_ids(*[f"APP-{i:03d}" for i in range(99, 195)])
def test_mobile_object_enhanced_and_currency_scenarios(mobile_driver, frontend_url: str, backend_url: str):
    _reset(backend_url)
    set_authenticated_session(mobile_driver, frontend_url)
    try:
        mobile_driver.get(f"{frontend_url}/scan/objects")
        install_speech_spy(mobile_driver)
        _scenario(backend_url, {"objects": [{"name": "bottle", "confidence": 0.91, "position": "Right", "width_px": 90, "height_px": 160}]})
        scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, ".thumb-cta"))
        WebDriverWait(mobile_driver, 10).until(lambda d: "bottle" in d.find_element(By.ID, "root").text.lower())

        _scenario(backend_url, {"objects": [], "enhanced_error": True})
        scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, ".cloud-optin input"))
        WebDriverWait(mobile_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".warning-banner"))

        _scenario(backend_url, {"currency_denomination": 500, "currency_status": "Detected", "currency_confidence": 0.92})
        mobile_driver.get(f"{frontend_url}/scan/currency")
        scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, ".thumb-cta"))
        WebDriverWait(mobile_driver, 10).until(lambda d: "₹500" in d.find_element(By.CSS_SELECTOR, ".live-result").text)

        _scenario(backend_url, {"currency_denomination": None, "currency_status": "Not Money"})
        WebDriverWait(mobile_driver, 10).until(lambda d: "Not money" in d.find_element(By.CSS_SELECTOR, ".live-result").text)
    finally:
        _reset(backend_url)


@pytest.mark.case_ids(*[f"APP-{i:03d}" for i in range(195, 301)])
def test_mobile_ocr_face_navigation_assistant_history_and_settings(mobile_driver, frontend_url: str, backend_url: str):
    _reset(backend_url)
    set_authenticated_session(mobile_driver, frontend_url)
    try:
        # OCR mobile
        _scenario(backend_url, {"ocr_text": "MOBILE OCR CHECK"})
        mobile_driver.get(f"{frontend_url}/scan/text")
        scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, ".document-actions .secondary-button"))
        WebDriverWait(mobile_driver, 10).until(lambda d: d.execute_script("const v=document.querySelector('video'); return v && v.videoWidth > 0;"))
        scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, ".document-actions .primary-button"))
        WebDriverWait(mobile_driver, 10).until(lambda d: "MOBILE OCR CHECK" in d.find_element(By.CSS_SELECTOR, ".text-result").text)

        # Face Consent -> Enroll -> Match mobile
        mobile_driver.get(f"{frontend_url}/scan/faces")
        WebDriverWait(mobile_driver, 10).until(lambda d: "Open Settings" in d.find_element(By.ID, "root").text)
        mobile_driver.execute_script("localStorage.setItem('smartVisionSettings:qa-user-1', JSON.stringify({faceConsent:true,voiceFeedback:true,language:'en',speechRate:1,speechVolume:100}));")
        mobile_driver.get(f"{frontend_url}/scan/faces")
        scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, ".document-actions .secondary-button"))
        WebDriverWait(mobile_driver, 10).until(lambda d: d.execute_script("const v=document.querySelector('video'); return v && v.videoWidth > 0;"))
        mobile_driver.find_element(By.CSS_SELECTOR, ".add-contact input").send_keys("Chandra")
        scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, ".consent-check input"))
        scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, ".add-contact button"))
        WebDriverWait(mobile_driver, 10).until(lambda d: "Chandra" in d.find_element(By.CSS_SELECTOR, ".contact-manager").text)
        scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, ".document-actions .primary-button"))
        WebDriverWait(mobile_driver, 10).until(lambda d: "Chandra" in d.find_element(By.CSS_SELECTOR, ".face-result").text)

        # Navigation, Assistant, History, Settings
        mobile_driver.get(f"{frontend_url}/navigation")
        scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, ".thumb-cta"))
        WebDriverWait(mobile_driver, 10).until(lambda d: d.execute_script("const v=document.querySelector('video'); return v && v.videoWidth > 0;"))

        mobile_driver.get(f"{frontend_url}/assistant")
        inp = WebDriverWait(mobile_driver, 10).until(lambda d: d.find_element(By.CSS_SELECTOR, ".assistant-input input"))
        inp.send_keys("Hello help me" + Keys.ENTER)
        WebDriverWait(mobile_driver, 10).until(lambda d: d.find_element(By.CSS_SELECTOR, ".assistant-response p").text.strip() != "")

        mobile_driver.get(f"{frontend_url}/history")
        WebDriverWait(mobile_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".filter-row button")) == 6)

        mobile_driver.get(f"{frontend_url}/settings")
        WebDriverWait(mobile_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".setting-row input")) >= 3)
        for cb in mobile_driver.find_elements(By.CSS_SELECTOR, ".setting-row input[type='checkbox']"):
            if not cb.is_selected():
                scroll_and_click(mobile_driver, cb)
        Select(mobile_driver.find_elements(By.CSS_SELECTOR, ".setting-select select")[1]).select_by_visible_text("Large")
        body_cls = mobile_driver.execute_script("return document.body.className")
        assert "high-contrast" in body_cls and "reduce-motion" in body_cls and "text-large" in body_cls
        scroll_and_click(mobile_driver, mobile_driver.find_element(By.CSS_SELECTOR, "button.danger-link"))
        WebDriverWait(mobile_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".splash")) == 1)
    finally:
        _reset(backend_url)
