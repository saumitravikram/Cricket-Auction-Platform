import asyncio
import random

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.user import User, ROLE_PLAYER
from app.core.security import hash_password

NAMES = [
    "Aarav", "Vihaan", "Aditya", "Arjun", "Sai", "Rishabh", "Krishna", "Ishaan", "Dhruv", "Rudra",
    "Diya", "Saanvi", "Aanya", "Ananya", "Aadhya", "Priya", "Riya", "Kavya", "Ishita", "Meera",
    "Kabir", "Vivaan", "Advik", "Aryan", "Reyansh", "Atharv", "Ayaan", "Darsh", "Ranbir", "Shivansh",
    "Nisha", "Neha", "Neha", "Kiara", "Prisha", "Navya", "Mira", "Sara", "Zara", "Tara"
]

SURNAMES = [
    "Patel", "Sharma", "Singh", "Kumar", "Das", "Rao", "Gupta", "Mishra", "Joshi", "Verma",
    "Chauhan", "Yadav", "Shah", "Reddy", "Nair", "Iyer", "Bose", "Dasgupta", "Ghosh", "Mukherjee"
]

SPECIALITIES = ["Batsman", "Bowler", "All-rounder", "Wicket-keeper"]


def sample_stats() -> dict:
    """Plausible stats that match the speciality."""
    speciality = random.choice(SPECIALITIES)
    matches = random.randint(5, 120)
    if speciality == "Batsman":
        runs = matches * random.randint(18, 45)
        wickets = random.randint(0, matches // 10)
    elif speciality == "Bowler":
        runs = matches * random.randint(2, 10)
        wickets = int(matches * random.uniform(0.8, 2.2))
    elif speciality == "All-rounder":
        runs = matches * random.randint(12, 30)
        wickets = int(matches * random.uniform(0.5, 1.4))
    else:  # Wicket-keeper
        runs = matches * random.randint(12, 32)
        wickets = 0
    return dict(matches_played=matches, runs_scored=runs, wickets_taken=wickets, speciality=speciality)


async def seed_players():
    """Create player1..player40@test.com (password: password) with sample stats.

    Safe to re-run: existing test players keep their account and get fresh stats.
    """
    created = updated = 0
    async with AsyncSessionLocal() as db:
        for i in range(40):
            email = f"player{i+1}@test.com"
            existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
            stats = sample_stats()
            if existing:
                for k, v in stats.items():
                    setattr(existing, k, v)
                updated += 1
                continue

            user = User(
                name=f"{random.choice(NAMES)} {random.choice(SURNAMES)}",
                email=email,
                phone=f"+9198{random.randint(10000000, 99999999)}",
                hashed_password=hash_password("password"),
                roles=[ROLE_PLAYER],
                batting_rating=round(random.uniform(3.0, 9.5), 1),
                bowling_rating=round(random.uniform(3.0, 9.5), 1),
                fielding_rating=round(random.uniform(3.0, 9.5), 1),
                onboarded=True,
                **stats,
            )
            db.add(user)
            created += 1

        await db.commit()
        print(f"Test players: {created} created, {updated} updated with sample stats")


if __name__ == "__main__":
    asyncio.run(seed_players())
