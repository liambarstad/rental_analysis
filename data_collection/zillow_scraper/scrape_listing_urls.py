import os
import sys
import argparse
from pathlib import Path

import pandas as pd
from selenium.common.exceptions import TimeoutException

from shared.logger import setup_logger
from shared.chrome_browser import get_browser
from shared.selenium_helpers import (
    click_on_element,
    scroll_slowly,
)

from zillow_scraper.regions import REGIONS
from zillow_scraper.helpers import (
    get_zillow_listing_url, 
    scrape_listing_urls,
)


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

if __name__ == '__main__':

    args = parse_arguments()

    logger = setup_logger(logger_name='zillow_scraper', execution_log_dir='../data/logs/zillow_listing_scraper')
    logger.info(f'** Starting scraping run **')

    listing_urls = set([])

    if args.use_existing:
        logger.info(f'Using existing URLS at "{LISTING_URLS_FILE}"')
        try:
            listing_urls_df = pd.read_csv(LISTING_URLS_FILE, index_col=0)
            listing_urls = set(listing_urls_df[listing_urls_df.columns[0]].tolist())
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

    for region in REGIONS[region_start_idx:]:
        state_name, region_id = region
        logger.info(f'Scraping listings for state "{state_name}", region {region}')

        driver = get_browser(use_proxy=False)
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
            pd.DataFrame(listing_urls).to_csv(LISTING_URLS_FILE)
        
        while True:
            try:
                click_on_element(driver, '[aria-label="Next page"]:not([aria-disabled="true"])', 2)
                scrape_listing_page()

            except TimeoutException:
                break

        logger.info(f'Saving listing urls, total length: {len(listing_urls)}.')
        os.makedirs(Path(LISTING_URLS_FILE).parent, exist_ok=True)
        pd.DataFrame(listing_urls, columns=['listings']).to_csv(LISTING_URLS_FILE)

        scrape_listing_page()