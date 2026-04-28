import os
import re
import time
import sys
import argparse
from pathlib import Path

import pandas as pd
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException

from shared.logger import setup_logger
from shared.chrome_browser import get_browser
from shared.selenium_helpers import (
    click_on_element,
    scroll_slowly,
    retry_action
)

from zillow_scraper.regions import REGIONS
from zillow_scraper.helpers import (
    get_zillow_listing_url, 
    scrape_listing_urls,
    download_image
)
import zillow_scraper.listing as listing


def parse_arguments():
    parser = argparse.ArgumentParser(description="Zillow Scraper Execution Script")

    parser.add_argument(
        '--start-state', 
        type=str, 
        help='The name of the state to begin scraping with ',
        default=None 
    )

    parser.add_argument(
        '--use-existing', 
        action='store_true', 
        help='Whether or not to start with the existing listing urls'
    )

    return parser.parse_args()


MIN_PRICE = 300
MAX_PRICE = 3000
LISTING_URLS_FILE = '../data/raw/zillow/listing_urls.csv'
IMAGES_DIR = '../data/raw/zillow/listing_images'

DF_COLS = [
    'is_scraped',
    'monthly_price', #
    'address', #
    'listed_by', #
    'description', #
    'room_sqft', #
    'property_sqft', #
    'beds', #
    'baths', #
    'housemates', #
    'male_roommates', #
    'female_roommates', #
    'non_binary_roommates', #
    'non_identified_rommates', #
    'rooms', #
    'roommate_description', #
    #'male_gender_preference',
    #'female_gender_preference',
    #'non_binary_gender_preference',
    'cats_on_property', #
    'dogs_on_property' #
    'rent', #
    'security_deposit', #
    'renters_share_monthly_utils', #
    #'cats_allowed',
    #'small_dogs_allowed',
    #'big_dogs_allowed',
    'photo_ids', #
    'laundry', #
    # washer/dryer included
    # washer/dryer hookups
    # shared or in building
    # no laundry facilities
    'cooling_central', #
    'cooling_wall', #
    'cooling_window',

    'heating_baseboard', #
    'heating_forced_air', #
    'heating_heat_pump', #
    'heating_wall', #
    'dishwasher', #
    'dryer', #
    'washer', #
    'freezer',
    'microwave',
    'oven',
    'refrigerator',
    

    'flooring_carpet',
    'flooring_hardwood', #
    'flooring_tile',

    'private_bath', #
    'furnished', #
    'furnished_shared_space', #
    
    'parking_attached_garage', #
    'parking_detached_garage',
    'parking_off_street', #

    'has_basement' #
    
    'balcony_or_deck',
    'pool',
    'bicycle_storage', #
    'ev_charging_station',

    'lease_duration', #
    'lease_terms', #

    'price_history', #
    'days_on_zillow',
    'contacts',  #
]


if __name__ == '__main__':

    args = parse_arguments()

    logger = setup_logger(logger_name='zillow_scraper', execution_log_dir='../data/logs/zillow_scraper')
    logger.info(f'** Starting scraping run **')

    listing_urls = pd.DataFrame(columns=DF_COLS)
    if args.use_existing:
        logger.info(f'Using existing URLS at "{LISTING_URLS_FILE}"')
        try:
            listing_urls = pd.read_csv(LISTING_URLS_FILE, index_col=0)
            if listing_urls.columns == DF_COLS:
                logger.warning(f'Columns in existing df: {len(listing_urls.columns)}, not equal to columns requested: {len(DF_COLS)}')
        except FileNotFoundError:
            logger.error(f'Listing URLS file: "{LISTING_URLS_FILE}" not found')
        

    region_start_idx = 0
    # start at region if argument is passed
    if args.start_state:
        region_start_idx = next((i for i, region in enumerate(REGIONS) if region[0] == args.start_state), -1)
        if region_start_idx == -1:
            logger.error(f'Starting state {args.start_state} not found.')
            sys.exit(1)
        else:
            logger.info(f'Starting with state {args.start_state}, index {region_start_idx}/{len(REGIONS)-1}')

    for region in REGIONS[region_start_idx]:
        state_name, region_id = region
        logger.info(f'Scraping listings for state "{state_name}", region {region}')

        driver = get_browser()
        listing_url = get_zillow_listing_url(state_name, region_id, MIN_PRICE, MAX_PRICE)

        driver.get(listing_url)

        try:
            # remove popups
            click_on_element(driver, '[role="dialog"] button', 2)
        except TimeoutException:
            pass

        page = 1
        
        def scrape_listing_page():
            logger.info(f'Scraping page {page}...')
            # scroll to load all listing items and scrape urls
            scroll_slowly(driver, '[data-testid="search-page-list-container"]')
            found_urls = scrape_listing_urls(driver)
            logger.info(f'Found {len(found_urls)} URLs')
            listing_urls |= set(found_urls)

        
        def save_images(driver, address: str):
            click_on_element('[data-mst-cy="gallery-see-all-photos-button"]')
            scroll_slowly(driver, '[class*="DialogBody"]')
            time.sleep(2)

            def _get_img_urls():
                img_ids = []
                imgs = driver.find_elements(By.CSS_SELECTOR, '[class*="StyledModalBody"] img')
                for img in imgs:
                    address_slug = re.sub(r'[^a-zA-Z]', '_', address).lower()
                    img_dir = os.path.join(IMAGES_DIR, address_slug)
                    img_id = download_image(img.get_attribute('src'), img_dir)
                    img_ids.append(img_id)
                return img_ids

            img_ids = retry_action(_get_img_urls)
            click_on_element(driver, '[data-testid="desktop-action-bar"] button')

            return img_ids
        

        def scrape_listing():
            address = listing.get_address(driver)
            if address:
                image_ids = save_images(address)
                row = {
                    'is_scraped': True,
                    'monthly_price': listing.get_monthly_price(driver),
                    'address': listing.get_address(driver),
                    'listed_by': listing.listed_by(driver),
                    'description': listing.get_description(driver),
                    # remember to check description w/ AI to see if it sounds like room for rent
                    'room_sqft': listing.get_room_sqft(driver),
                    'property_sqft': listing.get_property_sqft(driver),
                    'beds': listing.get_beds(driver),
                    'baths': listing.get_baths(driver),
                    'housemates': listing.get_housemates(driver),
                    'male_roommates': listing.get_male_roommates(driver),
                    'female_roommates': listing.get_female_roommates(driver),
                    'non_binary_roommates': listing.get_non_binary_roommates(driver),
                    'non_identified_roommates': listing.get_non_identified_roommates(driver),
                    'rooms': listing.get_rooms(driver),
                    'roommate_description': listing.get_roommate_description(driver),
                    'cats_on_property': listing.get_cats_on_property(driver),
                    'dogs_on_property': listing.get_dogs_on_property(driver),
                    'rent': listing.get_rent(driver),
                    'security_deposit': listing.get_security_deposit(driver),
                    'renters_share_montly_utils': listing.get_utils_info(driver),
                    'photo_ids': image_ids,
                    'laundry': listing.get_laundry(driver),
                    'cooling_central': listing.get_cooling_central(driver),
                    'cooling_wall': listing.get_cooling_wall(driver),

                    'heating_baseboard': listing.get_heating_baseboard(driver),
                    'heating_forced_air': listing.get_heating_forced_air(driver),
                    'heating_heat_pump': listing.get_heating_heatpump(driver),
                    'heating_wall': listing.get_heating_wall(driver),
                    'dishwasher': listing.get_dishwasher(driver),
                    'dryer': listing.get_dryer(driver),
                    'washer': listing.get_washer(driver),

                    'flooring_hardwood': listing.get_flooring_hardwood(driver),

                    'private_bath': listing.get_private_bath(driver),
                    'furnished': listing.get_furnished(driver),
                    'furnished_shared_space': listing.get_furnished_shared_space(driver),

                    'parking_attached_garage': listing.get_parking_attached_garage(driver),

                    'parking_off_street': listing.get_parking_off_street(driver),
                    'has_basement': listing.has_basement(driver),

                    'bicycle_storage': listing.get_bicycle_storage(driver),
                    
                    'lease_duration': listing.get_lease_duration(driver),
                    'lease_terms': listing.get_lease_terms(driver),

                    'price_history': listing.get_price_history(driver),
                    'days_on_zillow': listing.get_days_on_zillow(driver),
                    'contacts': listing.get_contacts(driver),

                    # get lister information for scam detection
                    # check if is master bedroom
                    
                }

        scrape_listing_page()
        # continue scraping urls, navigating through pages
        #while True:
        #    try:
        #        click_on_element(driver, '[aria-label="Next page"]:not([aria-disabled="true"])', 2)
        #        scrape_listing_page()
        #
        #    except TimeoutException:
        #        break
        
        #logger.info(f'Saving listing urls, total length: {len(listing_urls)}.')
        #os.makedirs(Path(LISTING_URLS_FILE).parent, exist_ok=True)
        #pd.DataFrame(listing_urls, columns=['listings']).to_csv(LISTING_URLS_FILE)
        # 
        #driver.close()
