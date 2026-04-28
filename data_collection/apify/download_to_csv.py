import csv
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from apify_client import ApifyClient

from apify.trulia_details import DEST_DATASET_NAME

load_dotenv()

APIFY_TOKEN = os.environ['APIFY_TOKEN']
OUTPUT_PATH = Path('../data/raw/trulia/listings.csv')


def main() -> None:
    client = ApifyClient(APIFY_TOKEN)

    dataset_info = client.datasets().get_or_create(name=DEST_DATASET_NAME)
    dataset_id = dataset_info["id"]
    print(f"Downloading dataset '{DEST_DATASET_NAME}' ({dataset_id}) to {OUTPUT_PATH}")

    items = list(client.dataset(dataset_id).iterate_items())
    print(f"Fetched {len(items)} items")

    fieldnames = []
    seen = set()
    for item in items:
        for key in item.keys():
            if key not in seen:
                seen.add(key)
                fieldnames.append(key)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in items:
            row = {}
            for key, value in item.items():
                if isinstance(value, (dict, list)):
                    row[key] = json.dumps(value, ensure_ascii=False)
                else:
                    row[key] = value
            writer.writerow(row)

    size_kb = OUTPUT_PATH.stat().st_size / 1024
    print(f"Wrote {size_kb:.1f} KB to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
