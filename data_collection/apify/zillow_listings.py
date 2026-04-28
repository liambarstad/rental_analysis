import os
from dotenv import load_dotenv
from apify_client import ApifyClient

from zillow_scraper.regions import REGIONS

from concurrent.futures import ThreadPoolExecutor, as_completed
from apify_client import ApifyClient

load_dotenv()

APIFY_TOKEN = os.environ['APIFY_TOKEN']
ACTOR_ID = "maxcopell/zillow-scraper"
DEST_DATASET_NAME = "zillow-listing-urls"

client = ApifyClient(APIFY_TOKEN)


def run_actor_for_url(url: str) -> dict:
    run_input = {
        "searchUrls": [{"url": url}],
        "extractionMethod": "PAGINATION_WITH_ZOOM_IN",
    }
    run = client.actor(ACTOR_ID).call(run_input=run_input)
    return {
        "url": url,
        "run_id": run["id"],
        "dataset_id": run["defaultDatasetId"],
    }


def copy_dataset_items(source_dataset_id: str, target_dataset_id: str, batch_size: int = 500) -> int:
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


def main():
    # 1) create/fetch one named dataset for all merged results
    dest = client.datasets().get_or_create(name=DEST_DATASET_NAME)
    dest_dataset_id = dest["id"]
    print(f"Destination dataset: {DEST_DATASET_NAME} ({dest_dataset_id})")

    # 2) run all states in parallel
    run_results = []
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(run_actor_for_url, zillow_url) for _, zillow_url in REGIONS]

        for future in as_completed(futures):
            result = future.result()
            run_results.append(result)
            print(f"Finished run for {result['url']}")
            print(f"  run_id={result['run_id']}")
            print(f"  dataset_id={result['dataset_id']}")

    # 3) merge every run's default dataset into the one named dataset
    total_items = 0
    for result in run_results:
        copied = copy_dataset_items(result["dataset_id"], dest_dataset_id)
        total_items += copied
        print(f"Copied {copied} items from {result['dataset_id']}")

    print(f"Done. Total appended items: {total_items}")
    print(f"Merged dataset ID: {dest_dataset_id}")


if __name__ == "__main__":
    main()
