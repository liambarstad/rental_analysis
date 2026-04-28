import os
from dotenv import load_dotenv
from apify_client import ApifyClient

from concurrent.futures import ThreadPoolExecutor, as_completed

load_dotenv()

APIFY_TOKEN = os.environ['APIFY_TOKEN']
ACTOR_ID = "crawlerbros/trulia-scraper"
DEST_DATASET_NAME = "trulia-room-for-rent-listings"

# 10000 is the actor's max for maxItems; covers any state's full result set.
MAX_ITEMS_PER_STATE = 10000

# crawlerbros/trulia-scraper is slow per state; 5 workers in parallel.
MAX_WORKERS = 5

# Push merged results in chunks to avoid huge payloads.
DESTINATION_PUSH_BATCH_SIZE = 500

US_STATE_CODES = [
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
]


def build_state_url(state_code: str) -> str:
    return (
        f"https://www.trulia.com/for_rent/{state_code}/"
        f"400-3000_price/SINGLE-FAMILY_HOME_type/room-for-rent/"
    )


client = ApifyClient(APIFY_TOKEN)


def run_actor_for_state(state_code: str) -> dict:
    state_url = build_state_url(state_code)
    run_input = {
        'startUrls': [state_url],
        'maxItems': MAX_ITEMS_PER_STATE,
        'fetchDetails': True,
        'proxyConfiguration': {
            'useApifyProxy': True,
            'apifyProxyGroups': ['RESIDENTIAL'],
        },
    }
    run = client.actor(ACTOR_ID).call(run_input=run_input)
    return {
        "state": state_code,
        "url": state_url,
        "run_id": run["id"],
        "dataset_id": run["defaultDatasetId"],
    }


def copy_dataset_items(
    source_dataset_id: str,
    target_dataset_id: str,
    batch_size: int = DESTINATION_PUSH_BATCH_SIZE,
) -> int:
    source_dataset = client.dataset(source_dataset_id)
    target_dataset = client.dataset(target_dataset_id)

    batch = []
    count = 0

    for item in source_dataset.iterate_items():
        batch.append(item)
        count += 1

        if len(batch) >= batch_size:
            target_dataset.push_items(batch)
            batch = []

    if batch:
        target_dataset.push_items(batch)

    return count


def main() -> None:
    dest = client.datasets().get_or_create(name=DEST_DATASET_NAME)
    dest_dataset_id = dest["id"]
    print(f"Destination dataset: {DEST_DATASET_NAME} ({dest_dataset_id})")
    print(f"Scraping {len(US_STATE_CODES)} states with {MAX_WORKERS} workers in parallel.")

    run_results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(run_actor_for_state, code) for code in US_STATE_CODES]

        for future in as_completed(futures):
            result = future.result()
            run_results.append(result)
            print(f"Finished run for {result['state']} ({result['url']})")
            print(f"  run_id={result['run_id']}")
            print(f"  dataset_id={result['dataset_id']}")

    total_items = 0
    for result in run_results:
        copied = copy_dataset_items(result["dataset_id"], dest_dataset_id)
        total_items += copied
        print(f"Copied {copied} items from {result['state']} ({result['dataset_id']})")

    print(f"Done. Total appended items: {total_items}")
    print(f"Merged dataset name: {DEST_DATASET_NAME}")
    print(f"Merged dataset id: {dest_dataset_id}")


if __name__ == "__main__":
    main()
