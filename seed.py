"""Illustrative demo data for the hackathon walkthrough.

Every seeded row is flagged ``is_demo = 1`` so it can be reset on its own
without touching real reports. Categories and priorities are produced by the
same triage engine the live app uses, so the demo shows genuine AI output.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta

from . import db
from .triage import analyze

DEMO_SEED = 2026

# (title, description, location, reporter)
DEMO_REPORTS: list[tuple[str, str, str, str]] = [
    ("Wi-Fi down in AI lab", "Internet is not working in the AI lab since morning and the whole batch is stuck.", "Computer & AI Labs", "Aarav Mehta"),
    ("Wi-Fi keeps disconnecting", "Campus wifi drops every 10 minutes in the central library reading hall.", "Central Library", "Priya Nair"),
    ("Slow network in hostel", "Network is very slow in Hostel Block during evenings, video lectures buffer.", "Hostel Block", "Rohan Gupta"),
    ("Router in Block B is down", "The router near the Block B staircase seems to be down, no internet on the second floor.", "Academic Block B", "Sneha Iyer"),
    ("Tube lights flickering", "Tube lights are flickering in the east corridor of Block A for two days.", "Academic Block A", "Kabir Singh"),
    ("Exposed wires near switchboard", "Sparking was seen from the switchboard in the hostel corridor, wires are exposed.", "Hostel Block", "Meera Joshi"),
    ("Power socket broken in lab", "A socket near desk 4 is loose and a charger burned out there.", "Computer & AI Labs", "Ishaan Rao"),
    ("Ceiling fan not rotating", "The ceiling fan in room 204 is not working and the room is very hot.", "Academic Block C", "Ananya Das"),
    ("Power cut in library", "Complete power cut in the reading room since morning, no electricity for laptops.", "Central Library", "Vikram Patel"),
    ("Water tap leaking", "The tap near the ground floor washroom is leaking and water keeps running.", "Academic Block B", "Zara Khan"),
    ("No water in hostel bathroom", "There is no water supply in the hostel bathroom on the third floor.", "Hostel Block", "Aarav Mehta"),
    ("Drinking water cooler broken", "The drinking water cooler near the canteen is broken and not dispensing water.", "Cafeteria", "Priya Nair"),
    ("Pipe burst behind canteen", "A pipe burst behind the canteen and water is flooding the walkway.", "Cafeteria", "Kabir Singh"),
    ("Washroom blocked on first floor", "The urinal in the first floor washroom is blocked and smells bad.", "Academic Block A", "Sneha Iyer"),
    ("Projector not working in room 204", "The classroom projector does not turn on at all, lecture could not start.", "Academic Block C", "Rohan Gupta"),
    ("Lab computers freezing", "Several lab computers are very slow and keep freezing during practicals.", "Computer & AI Labs", "Meera Joshi"),
    ("Broken chairs in seminar hall", "Many chairs in the seminar hall are broken and not enough seats for students.", "Administration Building", "Ishaan Rao"),
    ("Smart board not responding", "The smart board touch is not responding in Block A room 112.", "Academic Block A", "Ananya Das"),
    ("Dustbin overflowing near cafeteria", "The dustbin near the cafeteria is overflowing with garbage and the smell is spreading.", "Cafeteria", "Vikram Patel"),
    ("Washroom very dirty", "The washroom on the ground floor is dirty and unhygienic, please clean it regularly.", "Academic Block B", "Zara Khan"),
    ("Garbage not collected", "Garbage has not been collected near the sports complex for three days.", "Sports Complex", "Aarav Mehta"),
    ("Cockroaches in canteen kitchen", "Cockroaches and rats were seen near the canteen kitchen storage.", "Cafeteria", "Priya Nair"),
    ("Broken glass on pathway", "Broken glass on the pathway near the sports complex is unsafe for students walking barefoot.", "Sports Complex", "Kabir Singh"),
    ("Security guard missing at gate", "The security guard is missing at the main gate at night and visitors enter without ID.", "Parking & Main Gate", "Sneha Iyer"),
    ("CCTV not working in parking", "The CCTV camera in the parking area is not working since last week.", "Parking & Main Gate", "Meera Joshi"),
    ("Fire alarm not functioning", "The fire alarm in the hostel block is not functioning and there is smoke smell near the stairs.", "Hostel Block", "Ishaan Rao"),
    ("Stray dogs near hostel", "Stray dogs are chasing students near the hostel gate late at night.", "Hostel Block", "Ananya Das"),
    ("Door lock broken in hostel", "The door lock of room 12 in the girls hostel is broken and cannot be locked.", "Hostel Block", "Vikram Patel"),
    ("Network printer out of paper", "The printer in the admin building is jammed and out of paper.", "Administration Building", "Zara Khan"),
    ("Library computer slow", "One library computer is running very slowly, minor issue but it affects research.", "Central Library", "Aarav Mehta"),
    ("Microphone not working in hall", "The microphone and speaker in the seminar hall are not working for the event.", "Administration Building", "Priya Nair"),
    ("Corridor lights off", "All the lights in the Block C corridor are off during evening classes.", "Academic Block C", "Kabir Singh"),
    ("Hot water geyser not working", "The geyser in the hostel bathroom is not working and there is no hot water.", "Hostel Block", "Sneha Iyer"),
    ("Parking light out", "The street lamp near the parking lot is off and the area is dark.", "Parking & Main Gate", "Meera Joshi"),
]


def _status_for(age_days: float, rng: random.Random) -> str:
    roll = rng.random()
    if age_days > 21:
        return "Resolved" if roll < 0.72 else ("In Progress" if roll < 0.87 else "Pending")
    if age_days > 7:
        return "Resolved" if roll < 0.35 else ("In Progress" if roll < 0.7 else "Pending")
    return "Resolved" if roll < 0.1 else ("In Progress" if roll < 0.35 else "Pending")


def seed_demo_data(days: int = 56) -> int:
    """Insert the demo complaints spread over the last ``days`` days."""
    rng = random.Random(DEMO_SEED)
    now = datetime.now()
    inserted = 0
    for title, description, location, reporter in DEMO_REPORTS:
        age = rng.uniform(0.2, days)
        created = now - timedelta(days=age)
        created = created.replace(hour=rng.randint(8, 19), minute=rng.randint(0, 59), second=0, microsecond=0)
        analysis = analyze(title, description)
        status = _status_for(age, rng)
        stamp = created.strftime("%Y-%m-%d %H:%M:%S")
        db.insert_demo_issue(
            title=title,
            description=description,
            location=location,
            reporter=reporter,
            category=analysis.category,
            priority=analysis.priority,
            department=analysis.department,
            status=status,
            created_at=stamp,
            ai_source=analysis.category_source,
            ai_reasons=analysis.reasons,
            ai_confidence=analysis.ml_confidence,
        )
        inserted += 1
    return inserted


def seed_if_empty() -> int:
    """Populate demo data on first launch only, when the database is empty."""
    if db.total_count() == 0:
        return seed_demo_data()
    return 0


def reset_demo() -> tuple[int, int]:
    """Delete demo rows only, then reseed. Returns (deleted, inserted)."""
    deleted = db.delete_demo_data()
    inserted = seed_demo_data()
    return deleted, inserted
