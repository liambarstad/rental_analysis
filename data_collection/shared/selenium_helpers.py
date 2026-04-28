import time
import random
from typing import Callable, Tuple, Any, Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.remote.webdriver import WebDriver

from selenium.common.exceptions import (
    StaleElementReferenceException,
    ElementClickInterceptedException,
    ElementNotInteractableException,
    NoSuchElementException,
    TimeoutException,
    InvalidSelectorException,
    WebDriverException,
)

Retryable = Tuple[type[BaseException], ...]


def retry_action(
    fn: Callable[[], Any],
    *,
    retries: int = 3,
    base_sleep: float = 0.4,
    retry_on: Retryable = (
        StaleElementReferenceException,
        ElementClickInterceptedException,
        ElementNotInteractableException,
        WebDriverException,  # catches transient driver/transport flakes
    ),
	logger=None,
) -> Any:
    """
    Run `fn()` with retries for transient Selenium failures.
    Exponential backoff: base_sleep, 2*base_sleep, 4*base_sleep, ...

    Returns fn()'s value if it succeeds, otherwise raises the last exception.
    """
    attempt = 0
    delay = base_sleep
    while True:
        try:
            return fn()
        except retry_on as e:
            if logger:
                logger.error(f'ERROR: {e}')
            attempt += 1
            if attempt > retries:
                raise
            time.sleep(delay)
            delay *= 2


def click_on_element(
	driver: WebDriver,
	locator: str,
	timeout=15
) -> None:

	def _click_on_element():
		element = WebDriverWait(driver, timeout).until(
			EC.presence_of_element_located((
				By.CSS_SELECTOR,
				locator
			))
		)
		driver.execute_script('arguments[0].click()', element)

	return retry_action(_click_on_element, retries=3)
    

def send_keys(
    driver: WebDriver, 
    locator: str,
    value: str,
	timeout=15
) -> None:

	def _send_keys():
		element = WebDriverWait(driver, timeout).until(
			EC.presence_of_element_located((
				By.CSS_SELECTOR, locator 
			))
		)
		element.clear()
		element.send_keys(value)

	return retry_action(_send_keys, retries=2)
 

def get_element_innertext(
    driver: WebDriver, 
    locator: str,
	timeout=15
) -> str:

	def _wait_for_element_text():
		element = WebDriverWait(driver, timeout).until(
			EC.presence_of_element_located((
				By.CSS_SELECTOR, locator 
			))
		)
		return element.text.replace('\n', '') if element.text else element.text

	return retry_action(_wait_for_element_text, retries=2)


def scroll_slowly(driver, selector, random_wait_sec=0):
    def _scroll():
        scrollable_element = driver.find_element(By.CSS_SELECTOR, selector)

        scroll_step = 500
        pause_time = 1.5 

        while True:
            current_position = driver.execute_script("return arguments[0].scrollTop;", scrollable_element)
            max_scroll_height = driver.execute_script("return arguments[0].scrollHeight - arguments[0].clientHeight;", scrollable_element)
            
            if current_position >= max_scroll_height:
                print("Reached the bottom of the element.")
                break

            driver.execute_script("arguments[0].scrollTop += arguments[1];", scrollable_element, scroll_step)
        
            random_wait = random.random()*random_wait_sec

            time.sleep(pause_time+random_wait)

    retry_action(_scroll, retries=3)


def _is_aw_snap(driver: WebDriver) -> bool:
    """
    Heuristically detect Chrome's crash/interstitial page ("Aw, Snap!").
    Works in headless too.
    """
    # 1) Title check (common and fast)
    try:
        title = driver.title or ""
        if "Aw, Snap" in title:
            return True
    except Exception:
        pass

    # 2) DOM signature checks for Chromium net/renderer error pages
    js = """
    return !!(
      document.querySelector('#main-frame-error, #error-page-container, .interstitial-wrapper') ||
      (document.body && document.body.innerText && document.body.innerText.includes('Aw, Snap'))
    );
    """
    try:
        return bool(driver.execute_script(js))
    except Exception:
        # If JS fails (e.g., chrome-error:// page restrictions), fall through
        return False


def _recover_driver(driver: WebDriver, recover_url: Optional[str] = None) -> None:
    """
    Default recovery: try to reload the current (or provided) URL.
    Handles chrome-error:// cases by preferring an explicit recover_url if given.
    """
    try:
        if recover_url:
            driver.get(recover_url)
            return

        # Use current_url when available and sane
        url = None
        try:
            url = driver.current_url
        except Exception:
            pass

        if url and not url.startswith("chrome-error://"):
            driver.get(url)  # reload explicitly (more robust than refresh on some crashes)
        else:
            driver.refresh()
    except WebDriverException:
        # If even recovery throws, let the caller decide on next retry
        pass


def execute_with_driver_recovery(
    driver: WebDriver,
    action: Callable[[], Any],
    *,
    retries: int = 1,
    wait_after_recover: float = 0.6,
    recover_url: Optional[str] = None,
) -> Any:
    """
    Execute `action()`. If an exception occurs and the tab shows Chrome's "Aw, Snap!" page,
    attempt recovery and retry up to `retries` times. Otherwise, re-raise immediately.

    - driver: the Selenium WebDriver
    - action: a zero-arg callable that performs the fragile step (click, navigation, etc.)
    - retries: how many times to re-run the action *after* a detected crash (default 1)
    - wait_after_recover: brief wait to let Chrome stabilize after reload
    - recover_url: optional known-good URL to load when a crash is detected
    """
    last_err = None
    for attempt in range(retries + 1):
        try:
            return action()
        except Exception as e:
            last_err = e
            if _is_aw_snap(driver):
                _recover_driver(driver, recover_url=recover_url)
                if wait_after_recover > 0:
                    time.sleep(wait_after_recover)
                # try again (if remaining attempts)
                if attempt < retries:
                    continue
            # Not an Aw Snap (or no retries left) -> surface the original error
            raise
    # Shouldn’t reach here because we re-raise above, but in case:
    raise last_err