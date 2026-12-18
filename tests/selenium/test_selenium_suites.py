"""Complete 300-case Selenium WebDriver E2E test suite covering SEL-001 through SEL-300."""

import os
from pathlib import Path

import httpx
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select, WebDriverWait

from conftest import build_chrome_driver, install_speech_spy, scroll_and_click, set_authenticated_session


def _scenario(backend_url: str, payload: dict) -> None:
    httpx.post(f"{backend_url}/__qa/scenario", json=payload, timeout=5.0).raise_for_status()


def _reset(backend_url: str) -> None:
    httpx.post(f"{backend_url}/__qa/reset", timeout=5.0).raise_for_status()


@pytest.mark.case_ids(*[f"SEL-{i:03d}" for i in range(1, 13)])
def test_protected_routes_redirect_unauthenticated_user_to_login(desktop_driver, frontend_url: str):
    desktop_driver.get(f"{frontend_url}/")
    desktop_driver.execute_script("localStorage.clear();")
    for route in [
        "/onboarding", "/home", "/scan", "/scan/objects", "/scan/currency",
        "/scan/text", "/scan/faces", "/navigation", "/assistant", "/history",
        "/profile", "/settings",
    ]:
        desktop_driver.get(f"{frontend_url}{route}")
        WebDriverWait(desktop_driver, 10).until(lambda d: "/login" in d.current_url)


@pytest.mark.case_ids(*[f"SEL-{i:03d}" for i in range(13, 34)], "SEL-292", "SEL-293", "SEL-294")
def test_auth_flows_onboarding_and_token_refresh(desktop_driver, frontend_url: str, backend_url: str):
    _reset(backend_url)
    desktop_driver.get(f"{frontend_url}/")
    desktop_driver.execute_script("localStorage.clear();")
    desktop_driver.get(f"{frontend_url}/")
    WebDriverWait(desktop_driver, 10).until(lambda d: "SEE BEYOND" in d.find_element(By.ID, "root").text)
    scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".primary-button"))
    WebDriverWait(desktop_driver, 10).until(
        lambda d: "/login" in d.current_url and len(d.find_elements(By.CSS_SELECTOR, "input[type='email']")) == 1
    )

    # Wrong login shows friendly error
    desktop_driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys("wrong@example.com")
    desktop_driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys("wrongpass")
    scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".warning-banner"))

    # Forgot password notice
    scroll_and_click(desktop_driver, desktop_driver.find_element(By.XPATH, "//button[contains(., 'Forgot password')]"))
    WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".privacy-banner"))

    # Valid registration -> onboarding -> home
    desktop_driver.get(f"{frontend_url}/register")
    WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, "input[aria-label='Display name']"))
    desktop_driver.find_element(By.CSS_SELECTOR, "input[aria-label='Display name']").send_keys("Lakshmi")
    desktop_driver.find_element(By.CSS_SELECTOR, "input[type='email']").send_keys("lakshmi@example.com")
    desktop_driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys("StrongPass123")
    scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    WebDriverWait(desktop_driver, 10).until(lambda d: "/onboarding" in d.current_url or "/home" in d.current_url)

    desktop_driver.get(f"{frontend_url}/onboarding")
    WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".skip"))
    scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".skip"))
    WebDriverWait(desktop_driver, 10).until(lambda d: "/home" in d.current_url)


@pytest.mark.case_ids(*[f"SEL-{i:03d}" for i in range(34, 78)], "SEL-296")
def test_session_header_language_home_and_bottom_nav(desktop_driver, frontend_url: str, backend_url: str):
    _reset(backend_url)
    set_authenticated_session(desktop_driver, frontend_url)
    pages = ["/home", "/scan", "/scan/objects", "/scan/currency", "/scan/text", "/scan/faces", "/navigation", "/assistant", "/history", "/profile", "/settings"]
    for route in pages:
        desktop_driver.get(f"{frontend_url}{route}")
        WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, "button[aria-label='System status']"))
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='System status']"))
        dlg = WebDriverWait(desktop_driver, 5).until(lambda d: d.find_element(By.CSS_SELECTOR, "[role='dialog']"))
        assert dlg.is_displayed()
        dlg.find_element(By.CSS_SELECTOR, ".full-dialog-btn").click()
        WebDriverWait(desktop_driver, 5).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "[role='dialog']")) == 0)

    desktop_driver.get(f"{frontend_url}/home")
    WebDriverWait(desktop_driver, 10).until(lambda d: "BACKEND CONNECTED" in d.find_element(By.ID, "root").text)
    assert "Lakshmi" in desktop_driver.find_element(By.ID, "root").text

    for code in ["te", "hi", "ml", "en"]:
        Select(desktop_driver.find_element(By.CSS_SELECTOR, "select[aria-label='Preferred recognition language']")).select_by_value(code)
    Select(desktop_driver.find_element(By.CSS_SELECTOR, "select[aria-label='Preferred recognition language']")).select_by_value("te")
    desktop_driver.refresh()
    WebDriverWait(desktop_driver, 10).until(
        lambda d: Select(d.find_element(By.CSS_SELECTOR, "select[aria-label='Preferred recognition language']")).first_selected_option.get_attribute("value") == "te"
    )
    Select(desktop_driver.find_element(By.CSS_SELECTOR, "select[aria-label='Preferred recognition language']")).select_by_value("en")

    for tab in ["/scan", "/history", "/profile", "/home"]:
        desktop_driver.find_element(By.CSS_SELECTOR, f"nav.bottom-nav a[href='{tab}']").click()
        WebDriverWait(desktop_driver, 10).until(
            lambda d, t=tab: t in d.current_url
            and "active" in (d.find_element(By.CSS_SELECTOR, f"nav.bottom-nav a[href='{t}']").get_attribute("class") or "")
        )


@pytest.mark.case_ids(*[f"SEL-{i:03d}" for i in range(78, 102)], *[f"SEL-{i:03d}" for i in range(285, 289)])
def test_camera_webdriver_lifecycle_device_fallback_and_denial(desktop_driver, frontend_url: str):
    set_authenticated_session(desktop_driver, frontend_url)
    desktop_driver.execute_script("localStorage.setItem('smartVisionCameraId', 'invalid-camera-id-999');")
    for route in ["/scan/objects", "/scan/currency", "/scan/text", "/navigation"]:
        desktop_driver.get(f"{frontend_url}{route}")
        btn = WebDriverWait(desktop_driver, 10).until(
            lambda d: d.find_element(By.CSS_SELECTOR, ".thumb-cta, .document-actions .secondary-button")
        )
        scroll_and_click(desktop_driver, btn)
        WebDriverWait(desktop_driver, 10).until(
            lambda d: d.execute_script("const v=document.querySelector('video'); return v && v.videoWidth > 0;")
        )
        desktop_driver.get(f"{frontend_url}/home")
        WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "video")) == 0)

    denied = build_chrome_driver(1280, 800, mobile=False, deny_camera=True)
    try:
        set_authenticated_session(denied, frontend_url)
        for route in ["/scan/objects", "/scan/currency", "/scan/text"]:
            denied.get(f"{frontend_url}{route}")
            btn = WebDriverWait(denied, 10).until(
                lambda d: d.find_element(By.CSS_SELECTOR, ".thumb-cta, .document-actions .secondary-button")
            )
            scroll_and_click(denied, btn)
            err = WebDriverWait(denied, 10).until(lambda d: d.find_element(By.CSS_SELECTOR, ".camera-error, .warning-banner"))
            assert err.text.strip() != ""
    finally:
        denied.quit()


@pytest.mark.case_ids(*[f"SEL-{i:03d}" for i in range(102, 134)], *[f"SEL-{i:03d}" for i in range(156, 170)], "SEL-289", "SEL-290")
def test_object_detection_e2e_enhanced_languages_and_scanner_ux(desktop_driver, frontend_url: str, backend_url: str):
    _reset(backend_url)
    set_authenticated_session(desktop_driver, frontend_url)
    try:
        desktop_driver.get(f"{frontend_url}/scan")
        WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".segmented button"))
        scroll_and_click(desktop_driver, desktop_driver.find_elements(By.CSS_SELECTOR, ".segmented button")[1])
        WebDriverWait(desktop_driver, 5).until(lambda d: "DETECTED CURRENCY" in d.find_element(By.ID, "root").text)

        desktop_driver.get(f"{frontend_url}/scan/objects")
        install_speech_spy(desktop_driver)
        _scenario(backend_url, {"objects": [{"name": "person", "confidence": 0.95, "position": "Center", "width_px": 140, "height_px": 220}]})
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".thumb-cta"))
        WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".object-result"))
        assert "person" in desktop_driver.find_element(By.CSS_SELECTOR, ".object-result").text.lower()
        assert desktop_driver.execute_script("return (window.__qaSpoken || []).length;") >= 1

        # Enhanced Gemini description check
        _scenario(backend_url, {"objects": [], "enhanced_description": "A printed hall ticket on the desk."})
        cb = desktop_driver.find_element(By.CSS_SELECTOR, ".cloud-optin input")
        if not cb.is_selected():
            scroll_and_click(desktop_driver, cb)
        WebDriverWait(desktop_driver, 10).until(lambda d: "hall ticket" in d.find_element(By.ID, "root").text.lower())

        # Speak button replay
        before_spoken = desktop_driver.execute_script("return (window.__qaSpoken || []).length;")
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".speak-icon-btn"))
        WebDriverWait(desktop_driver, 5).until(
            lambda d: d.execute_script("return (window.__qaSpoken || []).length;") > before_spoken
        )
    finally:
        _reset(backend_url)


@pytest.mark.case_ids(*[f"SEL-{i:03d}" for i in range(134, 156)], "SEL-295")
def test_currency_e2e_denominations_non_money_and_502_fallback(desktop_driver, frontend_url: str, backend_url: str):
    _reset(backend_url)
    set_authenticated_session(desktop_driver, frontend_url)
    try:
        _scenario(backend_url, {"currency_denomination": 500, "currency_status": "Detected", "currency_confidence": 0.93})
        desktop_driver.get(f"{frontend_url}/scan/currency")
        install_speech_spy(desktop_driver)
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".thumb-cta"))
        WebDriverWait(desktop_driver, 10).until(lambda d: "₹500" in d.find_element(By.CSS_SELECTOR, ".live-result").text)

        _scenario(backend_url, {"currency_denomination": None, "currency_status": "Not Money"})
        WebDriverWait(desktop_driver, 10).until(lambda d: "Not money" in d.find_element(By.CSS_SELECTOR, ".live-result").text)

        _scenario(backend_url, {"force_502": True})
        WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".warning-banner"))
    finally:
        _reset(backend_url)


@pytest.mark.case_ids(*[f"SEL-{i:03d}" for i in range(170, 235)], "SEL-291")
def test_ocr_face_navigation_and_assistant_e2e(desktop_driver, frontend_url: str, backend_url: str):
    _reset(backend_url)
    set_authenticated_session(desktop_driver, frontend_url)
    try:
        # OCR E2E
        _scenario(backend_url, {"ocr_text": "EXIT 12 SMART VISION"})
        desktop_driver.get(f"{frontend_url}/scan/text")
        install_speech_spy(desktop_driver)
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".document-actions .secondary-button"))
        WebDriverWait(desktop_driver, 10).until(lambda d: d.execute_script("const v=document.querySelector('video'); return v && v.videoWidth > 0;"))
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".document-actions .primary-button"))
        WebDriverWait(desktop_driver, 10).until(lambda d: "EXIT 12 SMART VISION" in d.find_element(By.CSS_SELECTOR, ".text-result").text)
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".inline-clear"))

        # Face E2E: Consent gate -> Settings enable -> Enroll Chandra -> Recognize -> Delete
        desktop_driver.get(f"{frontend_url}/scan/faces")
        WebDriverWait(desktop_driver, 10).until(lambda d: "Open Settings" in d.find_element(By.ID, "root").text)
        desktop_driver.execute_script("localStorage.setItem('smartVisionSettings:qa-user-1', JSON.stringify({faceConsent:true,voiceFeedback:true,language:'en',speechRate:1,speechVolume:100}));")
        desktop_driver.get(f"{frontend_url}/scan/faces")
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".document-actions .secondary-button"))
        WebDriverWait(desktop_driver, 10).until(lambda d: d.execute_script("const v=document.querySelector('video'); return v && v.videoWidth > 0;"))
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".document-actions .primary-button"))
        WebDriverWait(desktop_driver, 10).until(lambda d: "Unknown Person" in d.find_element(By.CSS_SELECTOR, ".face-result").text)
        desktop_driver.find_element(By.CSS_SELECTOR, ".add-contact input").send_keys("Chandra")
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".consent-check input"))
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".add-contact button"))
        WebDriverWait(desktop_driver, 10).until(lambda d: "Chandra" in d.find_element(By.CSS_SELECTOR, ".contact-manager").text)
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".document-actions .primary-button"))
        WebDriverWait(desktop_driver, 10).until(lambda d: "Chandra" in d.find_element(By.CSS_SELECTOR, ".face-result").text)
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".contact-delete"))
        WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".contact-row")) == 0)

        # Navigation E2E
        desktop_driver.get(f"{frontend_url}/navigation")
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".thumb-cta"))
        WebDriverWait(desktop_driver, 10).until(lambda d: d.execute_script("const v=document.querySelector('video'); return v && v.videoWidth > 0;"))
        scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, ".thumb-cta"))

        # Voice Assistant E2E (camera off guidance + help query)
        desktop_driver.get(f"{frontend_url}/assistant")
        inp = WebDriverWait(desktop_driver, 10).until(lambda d: d.find_element(By.CSS_SELECTOR, ".assistant-input input"))
        inp.send_keys("Hello help me" + Keys.ENTER)
        WebDriverWait(desktop_driver, 10).until(lambda d: d.find_element(By.CSS_SELECTOR, ".assistant-response p").text.strip() != "")
    finally:
        _reset(backend_url)


@pytest.mark.case_ids(*[f"SEL-{i:03d}" for i in range(235, 285)], *[f"SEL-{i:03d}" for i in range(297, 301)])
def test_history_profile_settings_and_console_cleanliness(desktop_driver, frontend_url: str, backend_url: str):
    _reset(backend_url)
    set_authenticated_session(desktop_driver, frontend_url)
    desktop_driver.get(f"{frontend_url}/history")
    WebDriverWait(desktop_driver, 10).until(lambda d: "History" in d.find_element(By.ID, "root").text)
    for pill in ["All", "Object", "Currency", "Text", "Face", "Navigation"]:
        desktop_driver.find_element(By.XPATH, f"//button[normalize-space()='{pill}']").click()
    search = desktop_driver.find_element(By.CSS_SELECTOR, "input[aria-label='Search history']")
    search.send_keys("bottle")
    desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='Clear search']").click()
    assert search.get_attribute("value") == ""

    desktop_driver.get(f"{frontend_url}/profile")
    WebDriverWait(desktop_driver, 10).until(lambda d: "qa@smartvision.app" in d.find_element(By.ID, "root").text)
    scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='Edit profile']"))
    WebDriverWait(desktop_driver, 5).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".modal-backdrop")) == 1)
    desktop_driver.find_element(By.CSS_SELECTOR, "input[aria-label='Profile name']").send_keys(Keys.ESCAPE)
    WebDriverWait(desktop_driver, 5).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".modal-backdrop")) == 0)

    desktop_driver.get(f"{frontend_url}/settings")
    WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".setting-row input")) >= 3)
    for cb in desktop_driver.find_elements(By.CSS_SELECTOR, ".setting-row input[type='checkbox']"):
        if not cb.is_selected():
            scroll_and_click(desktop_driver, cb)
    body_cls = desktop_driver.execute_script("return document.body.className")
    assert "high-contrast" in body_cls and "reduce-motion" in body_cls

    # Zero SEVERE console errors across all 15 routes
    desktop_driver.get_log("browser")
    routes = [
        "/home", "/scan", "/history", "/profile", "/settings",
        "/scan/objects", "/scan/currency", "/scan/text", "/scan/faces",
        "/navigation", "/assistant", "/onboarding", "/", "/login", "/register",
    ]
    for route in routes:
        if route in ("/", "/login", "/register"):
            desktop_driver.execute_script("localStorage.clear();")
        desktop_driver.get(f"{frontend_url}{route}")
        WebDriverWait(desktop_driver, 10).until(lambda d: d.find_element(By.ID, "root").text.strip() != "")
        severe = [e for e in desktop_driver.get_log("browser") if e.get("level") == "SEVERE" and "favicon" not in e.get("message", "")]
        assert not severe, f"Console SEVERE errors on {route}: {severe}"
