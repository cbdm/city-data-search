"""update_large_cities.py
Parse downloaded file from worldpopulationreview.com to json we can use in cds.
If there is not exactly 1 match for an entry, it asks you to choose one.
"""

import json
from pathlib import Path
import requests
import urllib.parse
from os import getenv
from dotenv import load_dotenv
from collections import Counter

load_dotenv()

INPUT_JSON = Path("largest-cities-by-population-2026.json")
POP_KEY = "pop2026"
GEONAMES_USER = getenv("GEONAMES_USER", "demo")
RESULT_JSON = Path("large_cities_new.json")


def pick_geoname_candidate(city, country, pop, matches):
    if not matches:
        return None

    target = city.strip().lower()
    exact_matches = [
        m
        for m in matches
        if (m.get("toponymName") or "").strip().lower() == target
        or (m.get("name") or "").strip().lower() == target
    ]

    if len(exact_matches) == 1:
        return exact_matches[0]

    pool = exact_matches + [m for m in matches if m not in exact_matches]
    print(f"Ambiguous match for {city}, {country} ({pop=}):")
    for idx, m in enumerate(pool):
        m_name = m.get("toponymName", "N/A")
        m_state = (m.get("adminCodes1") or {}).get("ISO3166_2", "N/A")
        m_country = m.get("countryName", "N/A")
        m_pop = m.get("population", "?")
        print(
            f"  [{idx+1}] {m_name}, {m_state}, {m_country} (pop={m_pop}, lat={m.get('lat')}, lng={m.get('lng')})"
        )
    print("  [0] Skip (don't include this city in result)")

    while True:
        choice = input("Select candidate number: ").strip()
        if choice == "0":
            return None
        if choice.isdigit() and 1 <= int(choice) <= len(pool):
            return pool[int(choice) - 1]


with open(INPUT_JSON) as file_in:
    source_rows = json.load(file_in)
row_count = len(source_rows)

output = []

for i, row in enumerate(source_rows):
    city = str(row["city"]).strip()
    country = str(row["country"]).strip()
    pop_int = int(row[POP_KEY])
    print(f"Processing ({i+1}/{row_count}): {city=}, {country=}, {pop_int=}")

    query_sring = urllib.parse.quote_plus(f"{city}, {country}")
    url = (
        "http://api.geonames.org/searchJSON?"
        "&maxRows=5&lang=en"
        "&cities=cities15000"
        f"&username={GEONAMES_USER}"
        f"&q={query_sring}"
    )
    response = requests.get(url)
    data = json.loads(response.text)

    geoname_city_data = pick_geoname_candidate(
        city,
        country,
        pop_int,
        data.get("geonames"),
    )
    if not geoname_city_data:
        print(f"... skipping; not found")
        continue

    if not all(
        (geoname_city_data.get("lat", False), (geoname_city_data.get("lng", False)))
    ):
        print(f"... skipping; don't have coordinates!")
        continue

    name = geoname_city_data.get("toponymName", "N/A")
    state = geoname_city_data.get("adminCodes1", {}).get("ISO3166_2", "")
    country = geoname_city_data.get("countryName", "N/A")

    output.append(
        {
            "name": f"{name}, {state}{', ' if state else ''}{country}",
            "coordinates": [
                float(geoname_city_data.get("lat", "0")),
                float(geoname_city_data.get("lng", "0")),
            ],
            "population": pop_int,
        }
    )

RESULT_JSON.write_text(
    json.dumps(output, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

##
## Find duplicate entries
##

print("Possibly duplicated entries below, manual attention required.")


def find_pop_matches(pop):
    return "; ".join(
        [
            f"{row['city']}, {row['country']}"
            for row in source_rows
            if int(row[POP_KEY]) == pop
        ]
    )


print("-- START OF DUPLICATES --")

for i, (name, count) in enumerate(
    Counter([entry["name"] for entry in output]).most_common()
):
    if count < 2:
        break
    print(f"[#{i+1}] Entries for {name}:")
    for j, pop in enumerate(
        [entry["population"] for entry in output if entry["name"] == name]
    ):
        print(f"  {j+1}. {pop=} (pop_matches: {find_pop_matches(pop)})")
    print()

print("-- END OF DUPLICATES --")
