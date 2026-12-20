"""Register an explicitly selected OpenAQ location for observation ingestion."""

import argparse

from .adapters.openaq import _request
from .db import SessionLocal
from .models import Station
from .services import repository


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--location-id", required=True, type=int)
    parser.add_argument("--key", required=True, help="Local AIRWISE station key")
    parser.add_argument("--city", required=True)
    parser.add_argument("--reuse-note", required=True, help="Verified provider license and attribution")
    args = parser.parse_args()
    rows = _request(f"locations/{args.location_id}").get("results", [])
    if not rows:
        parser.error("OpenAQ location was not found")
    location = rows[0]
    coordinates = location.get("coordinates") or {}
    if coordinates.get("latitude") is None or coordinates.get("longitude") is None:
        parser.error("Location has no coordinates")
    with SessionLocal() as db:
        if repository.get_station(db, args.key):
            parser.error("Station key already exists; choose a new key")
        db.add(Station(
            key=args.key, name=location.get("name") or f"OpenAQ {args.location_id}",
            city=args.city, province="", latitude=coordinates["latitude"],
            longitude=coordinates["longitude"], provider_station_id=str(args.location_id),
            note=f"OpenAQ location {args.location_id}. Reuse: {args.reuse_note}. "
                 "School association has not been verified.",
        ))
        db.commit()
    print(f"Registered {args.key}. Review the location before starting ingestion.")


if __name__ == "__main__":
    main()
