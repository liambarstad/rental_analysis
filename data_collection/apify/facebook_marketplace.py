import os
from dotenv import load_dotenv
from apify_client import ApifyClient

#from concurrent.futures import ThreadPoolExecutor, as_completed
from apify_client import ApifyClient

load_dotenv()

APIFY_TOKEN = os.environ['APIFY_TOKEN']
#ACTOR_ID = 'curious_coder/facebook-marketplace'
ACTOR_ID = 'inquisitive_sarangi/facebook-marketplace-scraper'
#DEST_DATASET_NAME = 'zillow-listing-urls'

client = ApifyClient(APIFY_TOKEN)


def run_actor_for_url(urls: str) -> dict:
    run_input = {
        'searchUrls': urls,
        #'search': 'room for rent',
        #'category': 'propertyrentals',
        #'isC2CListingOnly': True,
        #'extendItem': True,
        'lat': '32.70',
        'lng': '-117.11',
        #'radius': '1',
        #'local': True,
        'maxPage': 1,
        'proxy': {
            'useApifyProxy': True,
            'apifyProxyGroups': ['RESIDENTIAL'],
            'apifyProxyCountry': 'US'
        } 
    }
    run = client.actor(ACTOR_ID).call(run_input=run_input)
    return {
        'run_id': run['id'],
        'dataset_id': run['defaultDatasetId'],
    }


def main():
    urls = [
        #'https://www.facebook.com/marketplace/category/propertyrentals?minPrice=300&maxPrice=3000&query=room%20for%20rent&exact=false&latitude=32.7062&longitude=-117.1126&radius=1'
        #'https://www.facebook.com/marketplace/category/propertyrentals?minPrice=300&maxPrice=3000&exact=false'
        'https://www.facebook.com/marketplace/category/propertyrentals?minPrice=300&maxPrice=3000&isC2CListingOnly=1&propertyType=house&query=room%20for%20rent&exact=true&latitude=32.7062&longitude=-117.1126&radius=3'
    ]
    run_actor_for_url(urls=urls)


if __name__ == '__main__':
    main()