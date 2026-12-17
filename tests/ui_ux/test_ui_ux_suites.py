"""Real UI/UX Laws & WCAG Accessibility automated audit mapped to UI_UX_Accessibility Excel Test IDs."""

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select, WebDriverWait
import pytest

from conftest import build_chrome_driver, scroll_and_click, set_authenticated_session


@pytest.mark.case_ids(
    "UX-001", "UX-002", "UX-007", "UX-008", "UX-009", "UX-010",
    "UX-039", "UX-040", "UX-181", "UX-182", "UX-271", "UX-278", "UX-299",
)
def test_ux_laws_and_aria_on_landing_and_home(desktop_driver, frontend_url: str):
    desktop_driver.get(f"{frontend_url}/")
    WebDriverWait(desktop_driver, 10).until(lambda d: d.find_element(By.ID, "root").text.strip() != "")

    html_lang = desktop_driver.execute_script("return document.documentElement.lang")
    assert html_lang == "en"

    # Hick's Law: clear primary CTA on Splash
    primary_ctas = desktop_driver.find_elements(By.CSS_SELECTOR, ".primary-button, a.primary-button")
    assert 1 <= len(primary_ctas) <= 2

    # Sign in as QA user and verify Home Dashboard UX
    set_authenticated_session(desktop_driver, frontend_url)
    desktop_driver.get(f"{frontend_url}/home")
    WebDriverWait(desktop_driver, 10).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, ".feature-card")) >= 4
    )

    # Jakob's Law: 4-tab BottomNav + labeled Header controls
    nav_links = desktop_driver.find_elements(By.CSS_SELECTOR, "nav.bottom-nav a")
    assert len(nav_links) == 4
    assert desktop_driver.find_element(By.CSS_SELECTOR, "select[aria-label='Preferred recognition language']")
    assert desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='System status']")
    assert desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='Open profile']")


@pytest.mark.case_ids(
    "UX-041", "UX-042", "UX-050", "UX-051", "UX-055", "UX-056",
    "UX-065", "UX-066", "UX-121", "UX-122", "UX-125", "UX-126",
)
def test_fitts_law_touch_targets_and_thumb_zone_cta(frontend_url: str):
    mobile = build_chrome_driver(390, 844, mobile=True)
    try:
        set_authenticated_session(mobile, frontend_url)
        for route in ["/home", "/scan", "/scan/objects", "/scan/currency", "/history", "/settings"]:
            mobile.get(f"{frontend_url}{route}")
            WebDriverWait(mobile, 10).until(lambda d: d.find_element(By.ID, "root").text.strip() != "")

            dims = mobile.execute_script(
                """
                const targets = [];
                document.querySelectorAll('nav.bottom-nav a, .thumb-cta, .icon-button').forEach(el => {
                    const r = el.getBoundingClientRect();
                    if (r.width > 0 && r.height > 0) {
                        targets.push({ cls: el.className, w: r.width, h: r.height, top: r.top });
                    }
                });
                return targets;
                """
            )
            assert dims, f"No interactive controls rendered on {route}"
            for t in dims:
                assert t["h"] >= 40, f"Target too short on {route}: {t}"
            for cta in [t for t in dims if "thumb-cta" in str(t["cls"])]:
                assert cta["h"] >= 48, f".thumb-cta below Fitts height on {route}: {cta}"
    finally:
        mobile.quit()


@pytest.mark.case_ids(
    "UX-199", "UX-200", "UX-210", "UX-215", "UX-220", "UX-250",
    "UX-255", "UX-260", "UX-274", "UX-280", "UX-289", "UX-298",
)
def test_settings_accessibility_modes_and_responsive_widths(desktop_driver, frontend_url: str):
    set_authenticated_session(desktop_driver, frontend_url)
    desktop_driver.get(f"{frontend_url}/settings")
    WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".setting-row input")) >= 3)

    # Toggle High Contrast, Reduce Motion, and Text size Large
    checkboxes = desktop_driver.find_elements(By.CSS_SELECTOR, ".setting-row input[type='checkbox']")
    for cb in checkboxes:
        if not cb.is_selected():
            scroll_and_click(desktop_driver, cb)

    text_select = Select(desktop_driver.find_elements(By.CSS_SELECTOR, ".setting-select select")[1])
    options = [o.text for o in text_select.options]
    assert "English" not in options
    assert "Large" in options
    text_select.select_by_visible_text("Large")

    body_classes = desktop_driver.execute_script("return document.body.className")
    assert "high-contrast" in body_classes
    assert "reduce-motion" in body_classes
    assert "text-large" in body_classes

    # Verify responsive viewports have zero horizontal overflow
    for w, h in [(320, 640), (360, 800), (390, 844), (768, 1024), (1280, 800)]:
        desktop_driver.set_window_size(w, h)
        overflow = desktop_driver.execute_script("return document.documentElement.scrollWidth > window.innerWidth;")
        assert not overflow, f"Horizontal overflow on /settings at {w}x{h}"
    desktop_driver.set_window_size(1280, 800)


@pytest.mark.case_ids("UX-272", "UX-273", "UX-275", "UX-276", "UX-277", "UX-279")
def test_aria_live_regions_camera_and_dialogs(desktop_driver, frontend_url: str):
    set_authenticated_session(desktop_driver, frontend_url)
    desktop_driver.get(f"{frontend_url}/scan/objects")
    WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".camera-preview[role='region']"))

    assert desktop_driver.find_element(By.CSS_SELECTOR, ".camera-preview[role='region']").get_attribute("aria-label")
    assert desktop_driver.find_element(By.CSS_SELECTOR, ".orb-wrap").get_attribute("aria-label")

    # Open Bell status dialog and verify role="dialog" + Escape close
    desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='System status']").click()
    dialog = WebDriverWait(desktop_driver, 5).until(lambda d: d.find_element(By.CSS_SELECTOR, "[role='dialog']"))
    assert dialog.is_displayed()
    dialog.find_element(By.CSS_SELECTOR, ".full-dialog-btn").send_keys(Keys.ESCAPE)
    WebDriverWait(desktop_driver, 5).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "[role='dialog']")) == 0)
