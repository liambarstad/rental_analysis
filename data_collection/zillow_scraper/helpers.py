import json
import urllib.parse
import requests
import hashlib
from pathlib import Path

from shared.selenium_helpers import retry_action


def get_zillow_listing_url(
	state_name: str,
	region_id: int,
    min_price: int = 500,
    max_price: int = 2500
) -> str:
	search_filter = json.dumps({
		'isMapVisible': False,
		'filterState': {'sort': {'value': 'priorityscore'},
		'fr': {'value': True},
		'fsba': {'value': False},
		'fsbo': {'value': False},
		'nc': {'value': False},
		'cmsn': {'value': False},
		'auc': {'value': False},
		'fore': {'value': False},
		'mf': {'value': False},
		'land': {'value': False},
		'manu': {'value': False},
		'r4r': {'value': True},
		'r4re': {'value': False},
		'apco': {'value': False},
		'tow': {'value': False},
		'apa': {'value': False},
		'con': {'value': False},
		'mp': {'min': min_price, 'max': max_price}},
		'isListVisible': True,
		'usersSearchTerm': state_name,
		#'regionSelection':[ {'regionId': region_id,'regionType': 2 }]
	})

	query_params = urllib.parse.urlencode({
		'searchQueryState': search_filter
	})

	return f'https://www.zillow.com/ut/rentals?{query_params}'


def scrape_listing_urls(driver) -> list[str]:
	scrape_js = '''
		return [ ...new Set(
			Array.from(document.querySelectorAll('[data-test="property-card-photo-link"],[data-testid="carousel-photo"]'))
			.map(el => el.href)
		) ];
	'''

	def _scrape():
		url_list = driver.execute_script(scrape_js)
		return url_list

	return retry_action(_scrape, retries=3)


def download_image(url: str, image_dir: str):
    image_id = hashlib.md5(url.encode('utf-8')).hexdigest()
    
    save_dir = Path(image_dir)
    save_dir.mkdir(parents=True, exist_ok=True)
    
    # Define the file path (Assuming .jpg, which is standard for Zillow)
    file_path = save_dir / f"{image_id}.jpg" 

    response = requests.get(url, stream=True, timeout=10)
    response.raise_for_status()
    
    with open(file_path, 'wb') as file:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                file.write(chunk)
                
    return image_id