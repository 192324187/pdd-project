"""Real Selenium WebDriver E2E test suite mapped to Selenium_Web Excel Test IDs."""

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select, WebDriverWait
import pytest

from conftest import build_chrome_driver, scroll_and_click, set_authenticated_session


@pytest.mark.case_ids(*[f"SEL-{i:03d}" for i in range(1, 13)])
def test_protected_routes_redirect_unauthenticated_user_to_login(desktop_driver, frontend_url: str):
    desktop_driver.get(f"{frontend_url}/")
    desktop_driver.execute_script("localStorage.clear();")
    protected = [
        "/onboarding", "/home", "/scan", "/scan/objects", "/scan/currency",
        "/scan/text", "/scan/faces", "/navigation", "/assistant", "/history",
        "/profile", "/settings",
    ]
    for route in protected:
        desktop_driver.get(f"{frontend_url}{route}")
        WebDriverWait(desktop_driver, 10).until(lambda d: "/login" in d.current_url)


@pytest.mark.case_ids("SEL-292", "SEL-293", "SEL-294", "SEL-013", "SEL-014", "SEL-015")
def test_landing_onboarding_and_auth_pages(desktop_driver, frontend_url: str):
    desktop_driver.get(f"{frontend_url}/")
    desktop_driver.execute_script("localStorage.clear();")
    desktop_driver.get(f"{frontend_url}/")
    WebDriverWait(desktop_driver, 10).until(lambda d: "SEE BEYOND" in d.find_element(By.ID, "root").text)

    desktop_driver.find_element(By.CSS_SELECTOR, "a[href='/register'], button").click()
    desktop_driver.get(f"{frontend_url}/register")
    WebDriverWait(desktop_driver, 10).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, "input[type='email']")) == 1
    )
    assert len(desktop_driver.find_elements(By.CSS_SELECTOR, "input[type='password']")) == 1

    desktop_driver.get(f"{frontend_url}/login")
    WebDriverWait(desktop_driver, 10).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, "input[type='email']")) == 1
    )


@pytest.mark.case_ids("SEL-034", "SEL-035", "SEL-036", "SEL-037", "SEL-068", "SEL-069", "SEL-070", "SEL-071", "SEL-072", "SEL-073", "SEL-074", "SEL-076", "SEL-077")
def test_home_dashboard_language_persistence_and_bottom_nav(desktop_driver, frontend_url: str):
    set_authenticated_session(desktop_driver, frontend_url)
    desktop_driver.get(f"{frontend_url}/home")
    WebDriverWait(desktop_driver, 10).until(
        lambda d: "BACKEND CONNECTED" in d.find_element(By.ID, "root").text
    )
    assert "Lakshmi" in desktop_driver.find_element(By.ID, "root").text

    # Switch Header language selector across English/Telugu/Hindi/Malayalam and verify persistence
    lang_select = Select(desktop_driver.find_element(By.CSS_SELECTOR, "select[aria-label='Preferred recognition language']"))
    for code in ["te", "hi", "ml", "en"]:
        lang_select.select_by_value(code)
    lang_select.select_by_value("te")
    desktop_driver.refresh()
    WebDriverWait(desktop_driver, 10).until(
        lambda d: Select(d.find_element(By.CSS_SELECTOR, "select[aria-label='Preferred recognition language']")).first_selected_option.get_attribute("value") == "te"
    )
    Select(desktop_driver.find_element(By.CSS_SELECTOR, "select[aria-label='Preferred recognition language']")).select_by_value("en")

    # Verify BottomNav 4 tabs & active state
    for tab in ["/scan", "/history", "/profile", "/home"]:
        desktop_driver.find_element(By.CSS_SELECTOR, f"nav.bottom-nav a[href='{tab}']").click()
        WebDriverWait(desktop_driver, 10).until(
            lambda d, t=tab: t in d.current_url
            and "active" in (d.find_element(By.CSS_SELECTOR, f"nav.bottom-nav a[href='{t}']").get_attribute("class") or "")
        )


@pytest.mark.case_ids(
    "SEL-078", "SEL-081", "SEL-082", "SEL-085", "SEL-086", "SEL-089",
    "SEL-090", "SEL-093", "SEL-094", "SEL-097", "SEL-098", "SEL-101",
    "SEL-285", "SEL-288", "SEL-289",
)
def test_fake_camera_preview_device_select_and_track_cleanup(desktop_driver, frontend_url: str):
    set_authenticated_session(desktop_driver, frontend_url)
    for route in ["/scan/objects", "/scan/currency", "/scan/text", "/navigation", "/assistant"]:
        desktop_driver.get(f"{frontend_url}{route}")
        WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".thumb-cta, .document-actions .secondary-button, .camera-toggle, button")) >= 1)
        # Click camera start button
        start_btns = desktop_driver.find_elements(By.CSS_SELECTOR, ".thumb-cta, .document-actions .secondary-button")
        if start_btns:
            scroll_and_click(desktop_driver, start_btns[0])
            WebDriverWait(desktop_driver, 10).until(
                lambda d: d.execute_script("const v=document.querySelector('video'); return v && v.videoWidth > 0;")
            )
            if desktop_driver.find_elements(By.CSS_SELECTOR, "select.camera-select"):
                opts = desktop_driver.find_elements(By.CSS_SELECTOR, "select.camera-select option")
                assert len(opts) >= 1
        # Navigate away and ensure no video element remains active
        desktop_driver.get(f"{frontend_url}/home")
        WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "video")) == 0)


@pytest.mark.case_ids("SEL-079", "SEL-083", "SEL-087")
def test_camera_permission_denied_renders_camera_error(frontend_url: str):
    denied = build_chrome_driver(1280, 800, mobile=False, deny_camera=True)
    try:
        set_authenticated_session(denied, frontend_url)
        for route in ["/scan/objects", "/scan/currency", "/scan/text"]:
            denied.get(f"{frontend_url}{route}")
            btn = WebDriverWait(denied, 10).until(
                lambda d: d.find_element(By.CSS_SELECTOR, ".thumb-cta, .document-actions .secondary-button")
            )
            scroll_and_click(denied, btn)
            err = WebDriverWait(denied, 10).until(
                lambda d: d.find_element(By.CSS_SELECTOR, ".camera-error, .warning-banner")
            )
            assert "Unable to access the camera" in err.text or "Camera" in err.text or "denied" in err.text.lower()
    finally:
        denied.quit()


@pytest.mark.case_ids("SEL-175", "SEL-176", "SEL-177", "SEL-178", "SEL-241", "SEL-242", "SEL-243", "SEL-252", "SEL-253", "SEL-254", "SEL-255", "SEL-298")
def test_face_consent_gate_history_and_profile_modal(desktop_driver, frontend_url: str):
    set_authenticated_session(desktop_driver, frontend_url)
    desktop_driver.get(f"{frontend_url}/scan/faces")
    WebDriverWait(desktop_driver, 10).until(lambda d: "Open Settings" in d.find_element(By.ID, "root").text)
    desktop_driver.find_element(By.XPATH, "//button[contains(., 'Open Settings')]").click()
    WebDriverWait(desktop_driver, 10).until(lambda d: d.current_url.endswith("/settings"))

    # History filters & empty state
    desktop_driver.get(f"{frontend_url}/history")
    WebDriverWait(desktop_driver, 10).until(lambda d: "History" in d.find_element(By.ID, "root").text)
    for pill_text in ["All", "Object", "Currency", "Text", "Face", "Navigation"]:
        pill = desktop_driver.find_element(By.XPATH, f"//button[normalize-space()='{pill_text}']")
        pill.click()
    search = desktop_driver.find_element(By.CSS_SELECTOR, "input[aria-label='Search history']")
    search.send_keys("bottle")
    desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='Clear search']").click()
    assert search.get_attribute("value") == ""

    # Profile modal open & Escape close
    desktop_driver.get(f"{frontend_url}/profile")
    WebDriverWait(desktop_driver, 10).until(lambda d: "qa@smartvision.app" in d.find_element(By.ID, "root").text)
    assert desktop_driver.find_element(By.CSS_SELECTOR, ".avatar").text.strip() != ""
    scroll_and_click(desktop_driver, desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='Edit profile']"))
    WebDriverWait(desktop_driver, 5).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".modal-backdrop")) == 1)
    desktop_driver.find_element(By.CSS_SELECTOR, "input[aria-label='Profile name']").send_keys(Keys.ESCAPE)
    WebDriverWait(desktop_driver, 5).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".modal-backdrop")) == 0)


@pytest.mark.case_ids(*[f"SEL-{i:03d}" for i in range(270, 285)])
def test_zero_uncaught_console_errors_across_all_15_routes(desktop_driver, frontend_url: str):
    routes = [
        "/home", "/scan", "/history", "/profile", "/settings",
        "/scan/objects", "/scan/currency", "/scan/text", "/scan/faces",
        "/navigation", "/assistant", "/onboarding", "/", "/login", "/register",
    ]
    set_authenticated_session(desktop_driver, frontend_url)
    desktop_driver.get_log("browser")
    for idx, route in enumerate(routes):
        if idx == 0:
            set_authenticated_session(desktop_driver, frontend_url)
        elif route in ("/login", "/register", "/"):
            desktop_driver.execute_script("localStorage.clear();")
        desktop_driver.get(f"{frontend_url}{route}")
        WebDriverWait(desktop_driver, 10).until(lambda d: d.find_element(By.ID, "root").text.strip() != "")
        severe = [
            entry for entry in desktop_driver.get_log("browser")
            if entry.get("level") == "SEVERE" and "favicon" not in entry.get("message", "")
        ]
        assert not severe, f"Console SEVERE errors on {route}: {severe}"
