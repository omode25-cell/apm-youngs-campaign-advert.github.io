import os
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = os.getenv("APP_TEST_BASE_URL", "http://127.0.0.1:8765/")
ARTIFACTS = Path("qa-artifacts")




def set_select_value(driver, element, value):
    """Set a visible native select and fire its real DOM change events.

    Chrome's headless option popup is not consistently exposed as a clickable
    WebElement, so assert the control is visible and drive the native select
    value/change event rather than clicking the browser-owned option popup.
    """
    WebDriverWait(driver, 5).until(lambda d: element.is_displayed() and element.is_enabled())
    driver.execute_script(
        "arguments[0].value = arguments[1];"
        "arguments[0].dispatchEvent(new Event('input', {bubbles:true}));"
        "arguments[0].dispatchEvent(new Event('change', {bubbles:true}));",
        element, value,
    )


def human_click(driver, element):
    driver.execute_script("arguments[0].scrollIntoView({block:'center',inline:'nearest'});", element)
    WebDriverWait(driver, 5).until(lambda d: element.is_displayed() and element.is_enabled())
    ActionChains(driver).move_to_element(element).pause(0.1).click().perform()


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1366,900")
    browser = webdriver.Chrome(options=options)
    browser.set_page_load_timeout(30)
    yield browser
    browser.quit()


def test_landing_navigation_and_gratitude(driver):
    driver.get(BASE_URL)
    assert "Oyo Youth Appreciation" in driver.title
    assert driver.find_element(By.CSS_SELECTOR, ".hero h1").is_displayed()
    assert driver.find_element(By.ID, "gratitude-walk")
    assert driver.find_element(By.ID, "appreciation")
    for link in driver.find_elements(By.CSS_SELECTOR, ".nav-links a[href^='#']"):
        target = link.get_attribute("href").split("#", 1)[-1]
        assert driver.find_elements(By.ID, target), f"Missing navigation target: {target}"
    ARTIFACTS.mkdir(exist_ok=True)
    driver.save_screenshot(str(ARTIFACTS / "desktop-home.png"))


def test_walk_hashtag_discovery_panel_uses_official_anchor_tags(driver):
    driver.get(BASE_URL)
    assert "#OyoYouthforContinuity" in driver.find_element(By.TAG_NAME, "body").text
    assert "#OyoYouthAppreciationWalk" in driver.find_element(By.TAG_NAME, "body").text
    panel = driver.find_element(By.CSS_SELECTOR, ".related-hashtag-panel")
    assert "Related hashtags discovered" in panel.text
    assert driver.find_element(By.ID, "home-related-hashtags").is_displayed()
    WebDriverWait(driver, 5).until(
        lambda d: "not configured" in d.find_element(By.ID, "home-related-hashtag-state").text.lower()
    )


def test_four_languages_switch_and_persist(driver):
    driver.get(BASE_URL)
    menu = driver.find_element(By.CSS_SELECTOR, ".menu-toggle")
    if menu.get_attribute("aria-expanded") != "true":
        human_click(driver, menu)
    selector = Select(driver.find_element(By.ID, "site-language"))
    assert {option.get_attribute("value") for option in selector.options} == {"en", "yo", "saki", "deep"}
    for code in ("en", "yo", "saki", "deep"):
        selector.select_by_value(code)
        assert driver.execute_script(
            "return localStorage.getItem('ibadan-anthem-language')"
        ) == code
        expected_lang = "en" if code == "en" else "yo"
        assert driver.execute_script("return document.documentElement.lang") == expected_lang


def test_responsive_widths_and_mobile_menu(driver):
    driver.get(BASE_URL)
    for width in (320, 360, 375, 390, 425, 768, 1024, 1280, 1440):
        driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
            "width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False
        })
        sizes = driver.execute_script(
            "return {viewport:innerWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth}"
        )
        assert sizes["document"] <= sizes["viewport"] + 1, f"Horizontal overflow at {width}px: {sizes}"
        assert sizes["body"] <= sizes["viewport"] + 1, f"Body overflow at {width}px: {sizes}"
    driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
        "width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": False
    })
    menu = driver.find_element(By.CSS_SELECTOR, ".menu-toggle")
    assert menu.is_displayed()
    menu.click()
    assert menu.get_attribute("aria-expanded") == "true"
    driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
    assert menu.get_attribute("aria-expanded") == "false"
    assert driver.switch_to.active_element == menu
    ARTIFACTS.mkdir(exist_ok=True)
    driver.save_screenshot(str(ARTIFACTS / "mobile-home.png"))


def test_registration_consent_and_demo_confirmation(driver):
    driver.get(BASE_URL)
    form = driver.find_element(By.ID, "interestForm")
    name = form.find_element(By.NAME, "name")
    email = form.find_element(By.NAME, "email")
    consent = form.find_element(By.NAME, "consent")
    assert name.get_attribute("required") is not None
    assert email.get_attribute("type") == "email"
    assert consent.get_attribute("required") is not None
    name.send_keys("Synthetic Youth Leader 0001")
    email.send_keys("leader0001@example.com")
    human_click(driver, consent)
    human_click(driver, form.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.ID, "formStatus"), "device only")
    )
    assert driver.execute_script(
        "return JSON.parse(localStorage.getItem('ibadanAnthemInterest') || '[]').length"
    ) == 1


def test_feedback_consent_and_demo_confirmation(driver):
    driver.get(BASE_URL)
    form = driver.find_element(By.ID, "discussionForm")
    conversations = driver.find_element(By.ID, "conversations")
    assert conversations.is_displayed()
    assert driver.execute_script(
        "return document.querySelector('#conversations').closest('select') === null"
    )
    discussion_input = driver.find_element(By.ID, "discussionText")
    human_click(driver, discussion_input)
    discussion_input.send_keys("Synthetic cohort feedback: make the community calendar easier to find.")
    assert not driver.execute_script("return arguments[0].checkValidity()", form)
    discussion_consent = driver.find_element(By.ID, "discussionConsent")
    human_click(driver, discussion_consent)
    assert discussion_consent.is_selected()
    assert driver.execute_script("return arguments[0].checkValidity()", form)
    submit_button = form.find_element(By.CSS_SELECTOR, "button[type='submit']")
    human_click(driver, submit_button)
    WebDriverWait(driver, 5).until(
        lambda d: bool(d.find_element(By.ID, "discussionStatus").text.strip())
    )
    feedback_status = driver.find_element(By.ID, "discussionStatus").text
    assert "device only" in feedback_status, f"Unexpected feedback status: {feedback_status!r}"
    assert driver.execute_script(
        "return JSON.parse(localStorage.getItem('ibadanAnthemLocalDiscussions') || '[]').length"
    ) == 1


def install_runtime_error_probe(driver):
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """window.__qaRuntimeErrors = [];
        window.addEventListener('error', event => window.__qaRuntimeErrors.push(event.message || 'window error'));
        window.addEventListener('unhandledrejection', event => window.__qaRuntimeErrors.push(String(event.reason || 'unhandled rejection')));"""
    })


def test_no_uncaught_javascript_console_errors(driver):
    install_runtime_error_probe(driver)
    driver.get(BASE_URL)
    errors = driver.execute_script("return window.__qaRuntimeErrors || []")
    assert not errors, errors


def test_election_directory_separates_incumbent_from_upcoming_candidate(driver):
    driver.get(BASE_URL)
    outer = driver.find_element(By.CSS_SELECTOR, "#election-seats > details > summary")
    human_click(driver, outer)
    presidential = driver.find_element(By.CSS_SELECTOR, '[data-election-level="presidential"]')
    if not presidential.get_attribute("open"):
        human_click(driver, presidential.find_element(By.TAG_NAME, "summary"))
    selector = Select(driver.find_element(By.ID, "election-seat-select-presidential"))
    selector.select_by_value("0")
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.CSS_SELECTOR, ".election-officeholder-party"), "All Progressives Congress")
    )
    assert driver.find_element(By.CSS_SELECTOR, ".election-officeholder-profile").is_displayed()
    assert driver.find_element(By.CSS_SELECTOR, ".election-upcoming-candidates").is_displayed()
    cards = driver.find_elements(By.CSS_SELECTOR, ".election-upcoming-card")
    assert len(cards) == 1
    makinde = [card for card in cards if "Oluseyi Abiodun Makinde" in card.text]
    assert makinde and "APM" in makinde[0].text
    assert all("APM" in card.text for card in cards)
    candidate_card = cards[0]
    view_candidate = candidate_card.find_element(By.CSS_SELECTOR, ".election-candidate-view")
    driver.execute_script("document.documentElement.style.scrollBehavior='auto'; arguments[0].scrollIntoView({block:'nearest',inline:'nearest'});", view_candidate)
    stable_scroll_y = driver.execute_script("return window.scrollY")
    driver.execute_script("arguments[0].click();", view_candidate)
    candidate_details = candidate_card.find_element(By.CSS_SELECTOR, ".election-candidate-details")
    assert candidate_details.is_displayed()
    assert "Oluseyi Abiodun Makinde" in candidate_details.text
    assert "APM" in candidate_details.text
    assert "President of the Federal Republic of Nigeria" in candidate_details.text
    assert view_candidate.get_attribute("aria-expanded") == "true"
    assert abs(driver.execute_script("return window.scrollY") - stable_scroll_y) <= 2
    driver.execute_script("arguments[0].click();", view_candidate)
    assert not candidate_details.is_displayed()
    gallery_frame = driver.find_element(By.CSS_SELECTOR, ".election-gallery-frame")
    assert gallery_frame.size["width"] <= 340
    assert "APC" in driver.find_element(By.CSS_SELECTOR, ".election-officeholder-party").text
    count = driver.find_element(By.CSS_SELECTOR, ".election-gallery-count")
    assert count.text == "01 / 03"
    human_click(driver, driver.find_element(By.CSS_SELECTOR, ".election-gallery-next"))
    WebDriverWait(driver, 3).until(
        EC.text_to_be_present_in_element((By.CSS_SELECTOR, ".election-gallery-count"), "02 / 03")
    )
    assert count.text == "02 / 03"
    selector.select_by_value("1")
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.CSS_SELECTOR, ".election-officeholder-party"), "All Progressives Congress")
    )
    vice_presidential_cards = driver.find_elements(By.CSS_SELECTOR, ".election-upcoming-card")
    assert len(vice_presidential_cards) == 1
    assert any("Musa Lawal Daura" in card.text and "APM" in card.text
               for card in vice_presidential_cards)
    assert all("APM" in card.text for card in vice_presidential_cards)


def test_community_dashboard_script_and_filters(driver):
    install_runtime_error_probe(driver)
    driver.get(BASE_URL.rstrip("/") + "/community-dashboard/")
    assert driver.find_element(By.CSS_SELECTOR, ".dashboard-hero h1").is_displayed()
    period = Select(driver.find_element(By.ID, "periodFilter"))
    period.select_by_value("month")
    area = Select(driver.find_element(By.ID, "areaFilter"))
    area.select_by_value("creative")
    assert driver.find_element(By.ID, "meta-status").text
    assert driver.find_element(By.CSS_SELECTOR, ".demo-banner").is_displayed()
    errors = driver.execute_script("return window.__qaRuntimeErrors || []")
    assert not errors, errors


def test_oyo_deputy_governor_selector_shows_deputy_candidates(driver):
    driver.get(BASE_URL)
    human_click(driver, driver.find_element(By.CSS_SELECTOR, "#election-seats > details > summary"))
    governor_level = driver.find_element(By.CSS_SELECTOR, '[data-election-level="governorship"]')
    human_click(driver, governor_level.find_element(By.TAG_NAME, "summary"))
    selector = Select(driver.find_element(By.ID, "election-seat-select-governorship"))
    selector.select_by_value("1")
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.CSS_SELECTOR, ".election-officeholder-party"), "People’s Democratic Party")
    )
    cards = driver.find_elements(By.CSS_SELECTOR, ".election-upcoming-card")
    assert len(cards) == 1
    assert any("Salawu Muftau Open" in card.text for card in cards)
    assert all("APM" in card.text and "Deputy-governorship candidate" in card.text for card in cards)


def test_legislative_local_and_ward_registers_are_selectable(driver):
    driver.get(BASE_URL)
    human_click(driver, driver.find_element(By.CSS_SELECTOR, "#election-seats > details > summary"))

    senate = driver.find_element(By.CSS_SELECTOR, '[data-election-level="senate"]')
    human_click(driver, senate.find_element(By.TAG_NAME, "summary"))
    senate_select = Select(driver.find_element(By.ID, "election-seat-select-senate"))
    assert len(senate_select.options) == 4
    set_select_value(driver, senate_select._el, "0")
    WebDriverWait(driver, 5).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, ".election-upcoming-card")) == 1
    )
    senate_cards = driver.find_elements(By.CSS_SELECTOR, ".election-upcoming-card")
    assert any("Oguntoyinbo Olufemi Ajadi" in card.text and "APM" in card.text
               for card in senate_cards)
    assert all("APM" in card.text for card in senate_cards)
    senate_link = driver.find_element(By.CSS_SELECTOR, "#election-detail-senate .election-register-source")
    assert "final-list-oyo-senatorial-districts.pdf" in senate_link.get_attribute("href")
    assert not driver.find_element(By.CSS_SELECTOR, "#election-detail-senate .election-subject-gallery").is_displayed()

    reps = driver.find_element(By.CSS_SELECTOR, '[data-election-level="reps"]')
    human_click(driver, reps.find_element(By.TAG_NAME, "summary"))
    reps_select = Select(driver.find_element(By.ID, "election-seat-select-reps"))
    assert len(reps_select.options) == 15
    set_select_value(driver, reps_select._el, "0")
    reps_cards = driver.find_elements(By.CSS_SELECTOR, "#election-detail-reps .election-upcoming-card")
    assert len(reps_cards) == 1 and "APM" in reps_cards[0].text
    reps_link = driver.find_element(By.CSS_SELECTOR, "#election-detail-reps .election-register-source")
    assert "final-list-oyo-house-of-representatives.pdf" in reps_link.get_attribute("href")

    assembly = driver.find_element(By.CSS_SELECTOR, '[data-election-level="assembly"]')
    human_click(driver, assembly.find_element(By.TAG_NAME, "summary"))
    assembly_select = Select(driver.find_element(By.ID, "election-seat-select-assembly"))
    assert len(assembly_select.options) == 33
    set_select_value(driver, assembly_select._el, "0")
    assembly_cards = driver.find_elements(By.CSS_SELECTOR, "#election-detail-assembly .election-upcoming-card")
    assert len(assembly_cards) == 1 and "OYEWO OLUWASEUN" in assembly_cards[0].text
    assert "APM" in assembly_cards[0].text
    assembly_link = driver.find_element(By.CSS_SELECTOR, "#election-detail-assembly .election-register-source")
    assert "a752f3ef-224f-4d5b-8ffb-fbfe23436e4a-final-list-oyo-state-house-of-assembly.pdf" in assembly_link.get_attribute("href")

    local = driver.find_element(By.CSS_SELECTOR, '[data-election-level="local"]')
    human_click(driver, local.find_element(By.TAG_NAME, "summary"))
    local_select = Select(driver.find_element(By.ID, "election-seat-select-local"))
    assert len(local_select.options) == 34
    set_select_value(driver, local_select._el, "0")
    local_links = driver.find_elements(By.CSS_SELECTOR, "#election-detail-local .election-register-source")
    assert any("oysiec.org" in link.get_attribute("href") for link in local_links)
    assert any("documents/resources/rac/OYO.pdf" in link.get_attribute("href")
               for link in local_links)

    wards = driver.find_element(By.CSS_SELECTOR, '[data-election-level="wards"]')
    driver.execute_script("arguments[0].open = true", wards)
    wards_select_element = driver.find_element(By.ID, "election-seat-select-wards")
    WebDriverWait(driver, 5).until(lambda d: wards_select_element.is_displayed())
    wards_select = Select(wards_select_element)
    assert len(wards_select.options) == 34
    set_select_value(driver, wards_select._el, "0")
    assert "351 Registration Areas" in driver.find_element(
        By.CSS_SELECTOR, "#election-detail-wards .election-candidate-note"
    ).text
    ward_links = driver.find_elements(By.CSS_SELECTOR, "#election-detail-wards .election-register-source")
    assert any("documents/resources/rac/OYO.pdf" in link.get_attribute("href")
               for link in ward_links)
