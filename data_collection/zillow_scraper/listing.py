import re

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import ElementNotFoundException

from shared.selenium_helpers import (
    retry_action,
    get_element_innertext
)


def _get_el_by_text(driver, text: str, exact=False):
    def _find_by_text():
        if exact:
            return driver.execute_script(f'''
                return Array.from(
                    document.querySelectorAll('[class*="Text-c11n"]')
                ).find(el => el.innerText == '{text}');
            ''')
        else:
            return driver.execute_script(f'''
                return Array.from(
                    document.querySelectorAll('[class*="Text-c11n"]')
                ).find(el => el.innerText.includes('{text}'));
            ''')
    return retry_action(_find_by_text, retries=3)
    

def _get_contents_by_text(driver, text: str, exact=False):
    def _get_contents():
        el = _get_el_by_text(driver, text, exact)
        return el.text if el else None
    return retry_action(_get_contents, retries=3)


def _parse_number(text: str):
    numbers = re.findall(r'\d+', text)
    if len(numbers):
        try:
            return int(''.join(numbers))
        except:
            return None
    return None


def get_monthly_price(driver):
    price_text = get_element_innertext(driver, '[data-testid="price"]')
    return _parse_number(price_text)


def get_address(driver):
    addr_text = get_element_innertext(driver, '[class*="AddressWrapper"]')
    if '(Undisclosed Address)' in addr_text:
        return None
    return addr_text


def listed_by(driver):
    text = get_element_innertext(driver, '.ds-listing-agent-header')
    parts = text.split('Listed by')
    if len(parts) < 2:
        return None
    return parts[1].strip()


def get_description(driver):
    def _get_desc():
        xpath = f"//h3[text()='Room details']/following-sibling::*[1]"
        element = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((
                By.XPATH, xpath
            ))
        )
        return element.text
    return retry_action(_get_desc, retries=3)


def get_room_sqft(driver):
    def _get_sqft():
        room_sqft_el = _get_el_by_text(driver, 'sqft room', exact=True)
        if not room_sqft_el:
            return None
        sqft_el = room_sqft_el.find_element(By.XPATH, './preceding-sibling::*[1]')
        return _parse_number(sqft_el.text)
    return retry_action(_get_sqft, retries=3)


def get_property_sqft(driver):
    bed_path_selector = '[data-testid="bed-bath-item"] strong'
    def _get_sqft():
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((
                By.CSS_SELECTOR, bed_path_selector
            ))
        )
        els = driver.find_elements(By.CSS_SELECTOR, bed_path_selector)
        return _parse_number(els[-1].text)
    return retry_action(_get_sqft, retries=3)


def get_beds(driver):
    bed_path_selector = '[data-testid="bed-bath-item"] strong'
    def _get_beds():
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((
                By.CSS_SELECTOR, bed_path_selector
            ))
        )
        els = driver.find_elements(By.CSS_SELECTOR, bed_path_selector)
        return _parse_number(els[0].text)
    return retry_action(_get_beds, retries=3)


def get_baths(driver):
    bed_path_selector = '[data-testid="bed-bath-item"] strong'
    def _get_baths():
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((
                By.CSS_SELECTOR, bed_path_selector
            ))
        )
        els = driver.find_elements(By.CSS_SELECTOR, bed_path_selector)
        return _parse_number(els[1].text)
    return retry_action(_get_baths, retries=3)
    

def get_housemates(driver):
    def _get_sqft():
        room_sqft_el = _get_el_by_text(driver, 'housemates', exact=True)
        if not room_sqft_el:
            return None
        sqft_el = room_sqft_el.find_element(By.XPATH, './preceding-sibling::*[1]')
        if not sqft_el:
            return None
        return _parse_number(sqft_el.text)
    return retry_action(_get_sqft)
    

def get_male_roommates(driver):
    def _get_male_roommates():
        curr_housemates_el = _get_el_by_text(driver, 'Current housemates', exact=True) 
        if not curr_housemates_el:
            return None
        housemates_info_el = curr_housemates_el.find_element(By.XPATH, './following-sibling::*[1]')
        info_el = housemates_info_el.find_element(By.TAG, 'span')
        matches = re.findall(r'\d+(?=\s+male)', info_el.text)
        if not matches.length:
            return None
        return _parse_number(matches[0])
    return retry_action(_get_male_roommates)


def get_female_roommates(driver):
    def _get_female_roommates():
        curr_housemates_el = _get_el_by_text(driver, 'Current housemates', exact=True) 
        if not curr_housemates_el:
            return None
        housemates_info_el = curr_housemates_el.find_element(By.XPATH, './following-sibling::*[1]')
        info_el = housemates_info_el.find_element(By.TAG, 'span')
        matches = re.findall(r'\d+(?=\s+female)', info_el.text)
        if not matches.length:
            return None
        return _parse_number(matches[0])
    return retry_action(_get_female_roommates)


def get_non_binary_roommates(driver):
    def _get_non_binary_roommates():
        curr_housemates_el = _get_el_by_text(driver, 'Current housemates', exact=True) 
        if not curr_housemates_el:
            return None
        housemates_info_el = curr_housemates_el.find_element(By.XPATH, './following-sibling::*[1]')
        info_el = housemates_info_el.find_element(By.TAG, 'span')
        matches = re.findall(r'\d+(?=\s+non-binary)', info_el.text)
        if not matches.length:
            return None
        return _parse_number(matches[0])
    return retry_action(_get_non_binary_roommates)


def get_non_identified_roommates(driver):
    def _get_non_identifed_roommates():
        curr_housemates_el = _get_el_by_text(driver, 'Current housemates', exact=True) 
        if not curr_housemates_el:
            return None
        housemates_info_el = curr_housemates_el.find_element(By.XPATH, './following-sibling::*[1]')
        info_el = housemates_info_el.find_element(By.TAG, 'span')
        matches = re.findall(r'\d+(?=\s+prefer)', info_el.text)
        if not matches.length:
            return None
        return _parse_number(matches[0])
    return retry_action(_get_non_identifed_roommates)


def get_rooms(driver):
    def _get_rooms():
        room_el = _get_el_by_text(driver, 'rooms', exact=True)
        if not room_el:
            return None
        el = room_el.find_element(By.XPATH, './preceding-sibling::*[1]')
        return _parse_number(el.text)
    return retry_action(_get_rooms)


def get_roommate_description(driver):
    def _get_roommate_description():
        roommate_desc_title = _get_el_by_text('Housemate details')
        if not roommate_desc_title:
            return None
        info_el = roommate_desc_title.find_element(By.XPATH, './following-sibling::*[1]')
        return info_el.text
    return retry_action(_get_roommate_description)


def get_cats_on_property(driver):
    def _get_cats():
        title_el = _get_el_by_text(driver, 'Current pets', exact=True)
        if not title_el:
            return None
        el = title_el.find_element(By.XPATH, './preceding-sibling::*[1]')
        matches = re.findall(r'\d+(?=\s+cats)', el.text)
        if not matches.length:
            return None
        return _parse_number(matches[0])
    return retry_action(_get_cats)


def get_dogs_on_property(driver):
    def _get_dogs():
        title_el = _get_el_by_text(driver, 'Current pets', exact=True)
        if not title_el:
            return None
        el = title_el.find_element(By.XPATH, './preceding-sibling::*[1]')
        matches = re.findall(r'\d+(?=\s+dogs)', el.text)
        if not matches.length:
            return None
        return _parse_number(matches[0])
    return retry_action(_get_dogs)
    

def get_rent(driver):
    price = get_element_innertext(driver, '[data-testid="price"]')
    return _parse_number(price)


def get_security_deposit(driver):
    def _get_sec_deposit():
        sec_title_el = _get_el_by_text(driver, 'Security deposit', exact=True)
        if not sec_title_el:
            return None
        sec_deposit_el = sec_title_el.find_element(By.XPATH, './../following-sibling::*[1]')
        return _parse_number(sec_deposit_el)
    return retry_action(_get_sec_deposit)


def get_utils_info(driver):
    def _get_utils_info():
        title_el = _get_el_by_text(driver, 'Utilities description', exact=True)
        if not title_el:
            return None
        container_el = title_el.find_element(By.XPATH, './following-sibling::*[1]')
        info_el = container_el.find_element(By.TAG, 'span')
        return info_el.text
    return retry_action(_get_utils_info)
        

def get_laundry(driver):
    laundry_text = _get_contents_by_text(driver, 'Laundry:')
    if not laundry_text:
        return None
    parts = laundry_text.split('Laundry:')
    return parts[-1].strip()
    

def get_cooling_central(driver):
    central_air = _get_el_by_text(driver, 'Central Air', exact=True)
    if central_air:
        return 1
    return 0


def get_cooling_wall(driver):
    wall = _get_el_by_text(driver, 'Wall Unit', exact=True)
    if wall:
        return 1
    return 0


def get_heating_baseboard(driver):
    baseboard = _get_el_by_text(driver, 'Baseboard', exact=True)
    if baseboard:
        return 1
    return 0
    
def get_heating_forced_air(driver):
    forced_air = _get_el_by_text(driver, 'Forced Air', exact=True)
    if forced_air:
        return 1
    return 0


def get_heating_heatpump(driver):
    heatpump = _get_el_by_text(driver, 'Heat Pump', exact=True)
    if heatpump:
        return 1
    return 0
    

def get_heating_wall(driver):
    wall = _get_el_by_text(driver, 'Wall Furnace', exact=True)
    if wall:
        return 1
    return 0
    

def get_dishwasher(driver):
    def _get_dishwasher():
        appliances_title = _get_el_by_text(driver, 'Appliances', exact=True)
        if not appliances_title: return 0
        container_el = appliances_title.find_element(By.XPATH, './following-sibling::*[1]')
        if not container_el: return 0
        info_el = container_el.find_element(By.TAG, 'span')
        return int('Dishwasher' in info_el.text)
    return retry_action(_get_dishwasher)


def get_dryer(driver):
    def _get_dryer():
        appliances_title = _get_el_by_text(driver, 'Appliances', exact=True)
        if not appliances_title: return 0
        container_el = appliances_title.find_element(By.XPATH, './following-sibling::*[1]')
        if not container_el: return 0
        info_el = container_el.find_element(By.TAG, 'span')
        return int('Dryer' in info_el.text)
    return retry_action(_get_dryer)
    

def get_washer(driver):
    def _get_washer():
        appliances_title = _get_el_by_text(driver, 'Appliances', exact=True)
        if not appliances_title: return 0
        container_el = appliances_title.find_element(By.XPATH, './following-sibling::*[1]')
        if not container_el: return 0
        info_el = container_el.find_element(By.TAG, 'span')
        return int('Dryer' in info_el.text)
    return retry_action(_get_washer)

        
def get_flooring_hardwood(driver):
    flooring_txt = _get_contents_by_text(driver, 'Flooring:')
    return int(flooring_txt and 'Hardwood' in flooring_txt)


def get_private_bath(driver):
    def _get_bath():
        title_el = _get_el_by_text(driver, 'Room has private bath')
        if not title_el: return 0
        container_el = title_el.find_element(By.XPATH, './following-sibling::*[1]')
        if not container_el: return 0
        info_el = container_el.find_element(By.TAG, 'span')
        return int('Yes' in info_el.text)
    return retry_action(_get_bath)
    

def get_furnished(driver):
    def _get_furnished():
        title_el = _get_el_by_text(driver, 'Room furnished')
        if not title_el: return 0
        container_el = title_el.find_element(By.XPATH, './following-sibling::*[1]')
        if not container_el: return 0
        info_el = container_el.find_element(By.TAG, 'span')
        return int('Yes' in info_el.text)
    return retry_action(_get_furnished)


def get_furnished_shared_space(driver):
    fss_txt = _get_contents_by_text(driver, 'Furnished shared space')   
    return int(fss_txt and 'Yes' in fss_txt)


def get_parking_attached_garage(driver):
    parking_txt = _get_contents_by_text(driver, 'Parking features')
    return int(parking_txt and 'Attached' in parking_txt)


def get_parking_off_street(driver):
    parking_txt = _get_contents_by_text(driver, 'Parking features')
    return int(parking_txt and 'Off Street' in parking_txt)
    

def has_basement(driver):
    basement_text = _get_contents_by_text(driver, 'Has basement:')
    parts = basement_text.split('Has basement:')
    if len(parts) < 2:
        return None
    value = parts[1].strip()
    if value == 'Yes':
        return 1
    elif value == 'No':
        return 0
    else:
        return
    
    
def get_bicycle_storage(driver):
    ext_feat_txt = _get_contents_by_text(driver, 'Exterior features')
    return int(ext_feat_txt and 'Bicycle storage' in ext_feat_txt)


def get_lease_duration(driver):
    def _get_lease():
        title_el = _get_el_by_text(driver, 'Lease duration')
        if not title_el: return None
        container_el = title_el.find_element(By.XPATH, './following-sibling::*[1]')
        if not container_el: return None
        info_el = container_el.find_element(By.TAG, 'span')
        return info_el.text
    return retry_action(_get_lease)


def get_lease_terms(driver):
    def _get_lease():
        title_el = _get_el_by_text(driver, 'Lease description')
        if not title_el: return None
        container_el = title_el.find_element(By.XPATH, './following-sibling::*[1]')
        if not container_el: return None
        info_el = container_el.find_element(By.TAG, 'span')
        return info_el.text
    return retry_action(_get_lease)


def get_price_history(driver):
    def _get_history():
        history = []
        history_els = driver.get_elements(By.CSS_SELECTOR, '[class*="StyledTableComponents"][class*="LegacyStyledRow"][id]')
        for history_el in history_els:
            date_el = history_el.get_element(By.CSS_SELECTOR, 'td:first-child span')
            event_el = history_el.get_element(By.CSS_SELECTOR, 'td:nth-child(2) span')
            price_el = history_el.get_element(By.CSS_SELECTOR, 'td:nth-child(3) span')
            history.append({
                'date': date_el.text if date_el else None,
                'event': event_el.text if event_el else None,
                'price': _parse_number(price_el.text.split('\n')[0]) if price_el else None
            })
        return history
        
    return retry_action(_get_history)


def get_days_on_zillow(driver):
    try:
        days = get_element_innertext(driver, '[class*="LegacyStyledOverviewStats"] dt:first-child strong')
        return _parse_number(days)
    except ElementNotFoundException:
        return None
    

def get_contacts(driver):
    try:
        return get_element_innertext(driver, '.ds-listing-agent-header')
    except ElementNotFoundException:
        return None