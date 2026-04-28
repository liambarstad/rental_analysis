import os
from dotenv import load_dotenv
from apify_client import ApifyClient

from zillow_scraper.regions import REGIONS

from concurrent.futures import ThreadPoolExecutor, as_completed
from apify_client import ApifyClient

from apify_client import ApifyClient

load_dotenv()

APIFY_TOKEN = os.environ['APIFY_TOKEN']
DESTINATION_DATASET_NAME = "zillow-listing-details"
SOURCE_DATASET_NAME = "zillow-listing-urls"
DETAIL_ACTOR_ID = "maxcopell/zillow-detail-scraper"

# Keep this moderate so one bad batch does not waste too much work.
DETAIL_URL_BATCH_SIZE = 250

# Push merged results in chunks to avoid huge payloads.
DESTINATION_PUSH_BATCH_SIZE = 500


def remove_duplicate_urls_preserving_order(detail_url_values: list[str]) -> list[str]:
    seen_detail_urls = set()
    unique_detail_urls = []

    for detail_url_value in detail_url_values:
        if not detail_url_value:
            continue
        if detail_url_value in seen_detail_urls:
            continue

        seen_detail_urls.add(detail_url_value)
        unique_detail_urls.append(detail_url_value)

    return unique_detail_urls


def read_unique_detail_urls_from_dataset(
    apify_client: ApifyClient,
    source_dataset_name: str,
) -> list[str]:
    source_dataset_info = apify_client.datasets().get_or_create(name=source_dataset_name)
    source_dataset_client = apify_client.dataset(source_dataset_info["id"])

    collected_detail_urls = []

    for source_item in source_dataset_client.iterate_items():
        detail_url_value = source_item.get("detailUrl")

        if isinstance(detail_url_value, str):
            stripped_detail_url_value = detail_url_value.strip()
            if stripped_detail_url_value:
                collected_detail_urls.append(stripped_detail_url_value)

    return remove_duplicate_urls_preserving_order(collected_detail_urls)


def push_items_to_dataset_in_chunks(
    destination_dataset_client,
    items_to_push: list[dict],
    push_batch_size: int,
) -> int:
    pushed_item_count = 0

    for chunk_start_index in range(0, len(items_to_push), push_batch_size):
        chunk_end_index = chunk_start_index + push_batch_size
        item_chunk = items_to_push[chunk_start_index:chunk_end_index]

        if not item_chunk:
            continue

        destination_dataset_client.push_items(item_chunk)
        pushed_item_count += len(item_chunk)

    return pushed_item_count


def run_detail_scraper_for_batch(
    apify_client: ApifyClient,
    detail_actor_id: str,
    batch_detail_urls: list[str],
) -> str:
    actor_input = {
        "startUrls": [{"url": detail_url_value} for detail_url_value in batch_detail_urls],
        "propertyStatus": "FOR_RENT",
        "extractBuildingUnits": "all",
    }

    actor_run = apify_client.actor(detail_actor_id).call(run_input=actor_input)
    return actor_run["defaultDatasetId"]


def copy_run_output_into_destination_dataset(
    apify_client: ApifyClient,
    run_output_dataset_id: str,
    destination_dataset_client,
    push_batch_size: int,
) -> int:
    run_output_dataset_client = apify_client.dataset(run_output_dataset_id)
    run_output_items = list(run_output_dataset_client.iterate_items())

    if not run_output_items:
        return 0

    return push_items_to_dataset_in_chunks(
        destination_dataset_client=destination_dataset_client,
        items_to_push=run_output_items,
        push_batch_size=push_batch_size,
    )


def main() -> None:
    apify_client = ApifyClient(APIFY_TOKEN)

    destination_dataset_info = apify_client.datasets().get_or_create(
        name=DESTINATION_DATASET_NAME
    )
    destination_dataset_client = apify_client.dataset(destination_dataset_info["id"])

    unique_detail_urls = read_unique_detail_urls_from_dataset(
        apify_client=apify_client,
        source_dataset_name=SOURCE_DATASET_NAME,
    )

    print(
        f"Found {len(unique_detail_urls)} unique detail URLs in "
        f"source dataset '{SOURCE_DATASET_NAME}'."
    )
    print(
        f"Merging all detail results into destination dataset "
        f"'{DESTINATION_DATASET_NAME}' ({destination_dataset_info['id']})."
    )

    total_detail_urls_submitted = 0
    total_detail_rows_merged = 0
    total_batches_processed = 0

    for batch_start_index in range(0, len(unique_detail_urls), DETAIL_URL_BATCH_SIZE):
        batch_end_index = batch_start_index + DETAIL_URL_BATCH_SIZE
        current_batch_detail_urls = unique_detail_urls[batch_start_index:batch_end_index]

        if not current_batch_detail_urls:
            continue

        total_batches_processed += 1
        print(
            f"Processing batch {total_batches_processed}: "
            f"{len(current_batch_detail_urls)} detail URLs"
        )

        run_output_dataset_id = run_detail_scraper_for_batch(
            apify_client=apify_client,
            detail_actor_id=DETAIL_ACTOR_ID,
            batch_detail_urls=current_batch_detail_urls,
        )

        merged_row_count = copy_run_output_into_destination_dataset(
            apify_client=apify_client,
            run_output_dataset_id=run_output_dataset_id,
            destination_dataset_client=destination_dataset_client,
            push_batch_size=DESTINATION_PUSH_BATCH_SIZE,
        )

        total_detail_urls_submitted += len(current_batch_detail_urls)
        total_detail_rows_merged += merged_row_count

        print(
            f"Batch {total_batches_processed} complete. "
            f"Submitted {len(current_batch_detail_urls)} URLs, "
            f"merged {merged_row_count} rows from run dataset {run_output_dataset_id}."
        )

    print()
    print("Done.")
    print(f"Total detail URLs submitted: {total_detail_urls_submitted}")
    print(f"Total rows merged: {total_detail_rows_merged}")
    print(f"Destination dataset name: {DESTINATION_DATASET_NAME}")
    print(f"Destination dataset id: {destination_dataset_info['id']}")


if __name__ == "__main__":
    main()