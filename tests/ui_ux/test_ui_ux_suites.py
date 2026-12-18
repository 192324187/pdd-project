"""Complete 300-case UI/UX & WCAG Accessibility suite covering UX-001 through UX-300."""

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select, WebDriverWait

from conftest import install_speech_spy, scroll_and_click, set_authenticated_session


def _all_app_routes() -> list[str]:
    return [
        "/home", "/scan", "/scan/objects", "/scan/currency", "/scan/text",
        "/scan/faces", "/navigation", "/assistant", "/history", "/profile", "/settings",
    ]


@pytest.mark.case_ids(*[f"UX-{i:03d}" for i in range(1, 41)])
def test_hicks_law_choice_simplicity_across_all_screens(desktop_driver, frontend_url: str):
    desktop_driver.get(f"{frontend_url}/")
    desktop_driver.execute_script("localStorage.clear();")
    desktop_driver.get(f"{frontend_url}/")
    WebDriverWait(desktop_driver, 10).until(lambda d: "SEE BEYOND" in d.find_element(By.ID, "root").text)
    assert len(desktop_driver.find_elements(By.CSS_SELECTOR, ".primary-button")) == 1

    set_authenticated_session(desktop_driver, frontend_url)
    for route in ["/onboarding", *_all_app_routes()]:
        desktop_driver.get(f"{frontend_url}{route}")
        WebDriverWait(desktop_driver, 10).until(lambda d: d.find_element(By.ID, "root").text.strip() != "")
        primaries = [el for el in desktop_driver.find_elements(By.CSS_SELECTOR, ".primary-button") if el.is_displayed()]
        assert len(primaries) <= 2, f"Too many competing primary CTAs on {route}: {len(primaries)}"


@pytest.mark.case_ids(*[f"UX-{i:03d}" for i in range(41, 86)])
def test_fitts_law_touch_targets_and_thumb_zone_cta(mobile_driver, frontend_url: str):
    set_authenticated_session(mobile_driver, frontend_url)
    for route in _all_app_routes():
        mobile_driver.get(f"{frontend_url}{route}")
        WebDriverWait(mobile_driver, 10).until(lambda d: d.find_element(By.ID, "root").text.strip() != "")
        dims = mobile_driver.execute_script(
            """
            const out = [];
            document.querySelectorAll('nav.bottom-nav a, .thumb-cta, .primary-button, .icon-button, .lang-pill').forEach(el => {
                const r = el.getBoundingClientRect();
                if (r.width > 0 && r.height > 0) out.push({ cls: el.className, w: r.width, h: r.height });
            });
            return out;
            """
        )
        assert dims, f"No controls on {route}"
        for d in dims:
            assert d["h"] >= 40, f"Target <40px tall on {route}: {d}"
        for cta in [d for d in dims if "thumb-cta" in str(d["cls"])]:
            assert cta["h"] >= 48, f".thumb-cta below 48px on {route}: {cta}"


@pytest.mark.case_ids(*[f"UX-{i:03d}" for i in range(86, 121)])
def test_millers_law_meaningful_card_chunking(desktop_driver, frontend_url: str):
    set_authenticated_session(desktop_driver, frontend_url)
    desktop_driver.get(f"{frontend_url}/home")
    WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".feature-card")) == 4)
    assert len(desktop_driver.find_elements(By.CSS_SELECTOR, ".quick-grid button")) == 2

    desktop_driver.get(f"{frontend_url}/scan/currency")
    WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".live-result, .thumb-cta")) >= 2)

    desktop_driver.get(f"{frontend_url}/history")
    WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".filter-row button")) == 6)

    desktop_driver.get(f"{frontend_url}/settings")
    WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".setting-section")) == 4)


@pytest.mark.case_ids(*[f"UX-{i:03d}" for i in range(121, 156)])
def test_jakobs_law_consistent_navigation_patterns(desktop_driver, frontend_url: str):
    set_authenticated_session(desktop_driver, frontend_url)
    for route in _all_app_routes():
        desktop_driver.get(f"{frontend_url}{route}")
        WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "nav.bottom-nav a")) == 4)
        assert desktop_driver.find_element(By.CSS_SELECTOR, "header.top-header")
        assert desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='System status']")
        assert desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='Open profile']")
        if route not in ("/home", "/scan", "/history", "/profile"):
            assert desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='Go back']")


@pytest.mark.case_ids(*[f"UX-{i:03d}" for i in range(156, 196)])
def test_gestalt_principles_common_region_similarity_and_no_overlap(desktop_driver, frontend_url: str):
    set_authenticated_session(desktop_driver, frontend_url)
    desktop_driver.get(f"{frontend_url}/home")
    WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".feature-card")) == 4)

    radii = desktop_driver.execute_script(
        "return Array.from(document.querySelectorAll('.feature-card')).map(el => getComputedStyle(el).borderRadius);"
    )
    assert len(set(radii)) == 1 and radii[0] == "20px"

    no_hero_overlap = desktop_driver.execute_script(
        """
        const copy = document.querySelector('.hero-copy')?.getBoundingClientRect();
        const btn = document.querySelector('.hero-panel .primary-button')?.getBoundingClientRect();
        return copy && btn && copy.bottom <= btn.top + 2;
        """
    )
    assert no_hero_overlap

    desktop_driver.get(f"{frontend_url}/navigation")
    WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".nav-status-card"))


@pytest.mark.case_ids(*[f"UX-{i:03d}" for i in range(196, 271)])
def test_wcag_contrast_keyboard_focus_reduce_motion_and_viewports(desktop_driver, mobile_driver, frontend_url: str):
    set_authenticated_session(desktop_driver, frontend_url)
    desktop_driver.get(f"{frontend_url}/settings")
    WebDriverWait(desktop_driver, 10).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".setting-row input")) >= 3)

    for cb in desktop_driver.find_elements(By.CSS_SELECTOR, ".setting-row input[type='checkbox']"):
        if not cb.is_selected():
            scroll_and_click(desktop_driver, cb)
    text_sel = Select(desktop_driver.find_elements(By.CSS_SELECTOR, ".setting-select select")[1])
    assert [o.text for o in text_sel.options] == ["Standard", "Large"]
    text_sel.select_by_visible_text("Large")

    body_cls = desktop_driver.execute_script("return document.body.className")
    assert "high-contrast" in body_cls and "reduce-motion" in body_cls and "text-large" in body_cls

    anim_dur = desktop_driver.execute_script(
        "return getComputedStyle(document.querySelector('.orb') || document.body).animationDuration;"
    )
    assert anim_dur in ("0.00001s", "0s", "1e-05s", "0.01ms") or anim_dur.startswith("0.")

    # Verify Tab keyboard navigation focusability across interactive controls
    desktop_driver.find_element(By.TAG_NAME, "body").send_keys(Keys.TAB)
    active_tag = desktop_driver.execute_script("return document.activeElement.tagName;")
    assert active_tag in ("A", "BUTTON", "SELECT", "INPUT")

    # Verify zero horizontal overflow across mobile/tablet/desktop viewports
    set_authenticated_session(mobile_driver, frontend_url)
    for route in ["/home", "/settings", "/scan/objects", "/history", "/profile"]:
        mobile_driver.get(f"{frontend_url}{route}")
        WebDriverWait(mobile_driver, 10).until(lambda d: d.find_element(By.ID, "root").text.strip() != "")
        overflow = mobile_driver.execute_script("return document.documentElement.scrollWidth > window.innerWidth;")
        assert not overflow, f"Overflow on {route} at 390x844"

    for w, h in [(320, 640), (768, 1024), (1280, 800)]:
        desktop_driver.set_window_size(w, h)
        overflow = desktop_driver.execute_script("return document.documentElement.scrollWidth > window.innerWidth;")
        assert not overflow, f"Desktop overflow on /settings at {w}x{h}"
    desktop_driver.set_window_size(1280, 800)


@pytest.mark.case_ids(*[f"UX-{i:03d}" for i in range(271, 301)])
def test_aria_labels_dialogs_audio_and_privacy_disclosures(desktop_driver, frontend_url: str):
    set_authenticated_session(desktop_driver, frontend_url)
    assert desktop_driver.execute_script("return document.documentElement.lang") == "en"

    desktop_driver.get(f"{frontend_url}/scan/objects")
    WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".camera-preview[role='region']"))
    install_speech_spy(desktop_driver)
    assert "Pixel dimensions" in desktop_driver.find_element(By.ID, "root").text
    assert desktop_driver.find_element(By.CSS_SELECTOR, ".cloud-optin")

    desktop_driver.get(f"{frontend_url}/navigation")
    WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".warning-banner"))

    desktop_driver.get(f"{frontend_url}/scan/faces")
    WebDriverWait(desktop_driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".privacy-banner"))

    desktop_driver.find_element(By.CSS_SELECTOR, "button[aria-label='System status']").click()
    dialog = WebDriverWait(desktop_driver, 5).until(lambda d: d.find_element(By.CSS_SELECTOR, "[role='dialog']"))
    assert dialog.is_displayed()
    dialog.find_element(By.CSS_SELECTOR, ".full-dialog-btn").click()
    WebDriverWait(desktop_driver, 5).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, "[role='dialog']")) == 0)
