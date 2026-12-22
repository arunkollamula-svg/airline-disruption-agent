"""Checks that the synthetic data is consistent and covers the policy.

Run from the project root:  python -m pytest
"""

import json
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


FLIGHTS = {f["flight_id"]: f for f in load("data/flights.json")["flights"]}
BOOKINGS = {b["pnr"]: b for b in load("data/bookings.json")}
SCENARIOS = load("tests/scenarios.json")


def minutes_between(start, end):
    return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds() / 60


def test_ids_are_unique():
    assert len(FLIGHTS) == len(load("data/flights.json")["flights"])
    assert len(BOOKINGS) == len(load("data/bookings.json"))


def test_every_booking_is_on_a_real_flight():
    for booking in BOOKINGS.values():
        assert booking["flight_id"] in FLIGHTS


def test_every_booking_has_a_scenario():
    assert {s["pnr"] for s in SCENARIOS} == set(BOOKINGS)


def test_status_matches_the_other_fields():
    for flight in FLIGHTS.values():
        assert (flight["cause"] is None) == (flight["status"] == "ON_TIME")
        cancelled = flight["status"] == "CANCELLED"
        assert (flight["estimated_departure"] is None) == cancelled
        assert (flight["estimated_arrival"] is None) == cancelled
        assert (flight["cancellation_notified_at"] is not None) == cancelled


def test_every_cause_in_the_policy_is_used():
    causes = {f["cause"] for f in FLIGHTS.values() if f["cause"]}
    assert causes == {"TECHNICAL", "CREW", "OPERATIONAL",
                      "WEATHER", "ATC", "SECURITY", "AIRPORT_CLOSURE"}


def test_every_distance_band_is_used():
    distances = [FLIGHTS[b["flight_id"]]["distance_km"] for b in BOOKINGS.values()]
    assert any(d <= 1500 for d in distances)
    assert any(1500 < d <= 3500 for d in distances)
    assert any(d > 3500 for d in distances)


def test_every_special_service_code_is_used():
    codes = {p["special_service"] for b in BOOKINGS.values() for p in b["passengers"]}
    assert codes == {None, "UMNR", "MEDA", "WCHR"}


@pytest.mark.parametrize("flight_number, departure_delay, arrival_delay", [
    ("DN203", 119, 119),  # just under the meal limit
    ("DN221", 120, 120),  # meal limit
    ("DN701", 190, 170),  # leaves over 3 h late, lands under 3 h late
    ("DN721", 180, 180),  # cash limit
    ("DN831", 300, 300),  # refund limit
    ("DN801", 480, 480),  # hotel limit
])
def test_delays_sit_on_the_policy_limits(flight_number, departure_delay, arrival_delay):
    flight = FLIGHTS[f"{flight_number}-2027-01-15"]
    assert minutes_between(flight["scheduled_departure"], flight["estimated_departure"]) == departure_delay
    assert minutes_between(flight["scheduled_arrival"], flight["estimated_arrival"]) == arrival_delay


def test_rebooking_targets_are_possible():
    for scenario in SCENARIOS:
        booking = BOOKINGS[scenario["pnr"]]
        old = FLIGHTS[booking["flight_id"]]
        assert (scenario["rebook_to"] is not None) == (old["status"] == "CANCELLED")
        if scenario["rebook_to"]:
            new = FLIGHTS[scenario["rebook_to"]]
            assert new["destination"] == old["destination"]
            assert new["status"] == "ON_TIME"
            assert sum(new["seats_available"].values()) >= len(booking["passengers"])


def test_contact_details_are_fake():
    for booking in BOOKINGS.values():
        assert booking["contact"]["email"].endswith("@example.com")
        assert booking["contact"]["phone"].startswith("+965 0000 ")