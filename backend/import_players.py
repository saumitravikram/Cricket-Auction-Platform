"""Import players from a CSV (see seed/README.md and seed/players_template.csv).

Run inside the backend container, with the CSV and photos under backend/seed/:

    docker compose exec backend python import_players.py --dry-run
    docker compose exec backend python import_players.py
    docker compose exec backend python import_players.py --event-id 7

Rules
- One row per player. `phone` (10 digits) is the unique key: re-running updates
  the existing player instead of creating a duplicate.
- Email defaults to <phone>@<domain> (default domain: wpl.example, a reserved
  domain that never delivers mail but passes the app's login validation).
- Password defaults to the phone number. It is only set when the player is
  created; existing players keep their password unless --reset-passwords.
- photo_file is a file in the same folder as the CSV (jpg/png/webp/gif, <=5MB).
  It is only applied to players without a photo (so re-runs don't duplicate
  files or overwrite a photo the player uploaded); --replace-photos overrides.
- --event-id also adds every imported player to that event as a pending
  auction player at the event's base price (skips players already in it).
- --dry-run validates everything and reports what would happen, writing nothing.
"""
import argparse
import asyncio
import csv
import os
import re
import sys

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.auction import AuctionEvent, AuctionPlayer, AuctionStatus, PlayerAuctionStatus
from app.models.user import User, ROLE_PLAYER
from app.schemas.user import UserLogin
from app.services.image_storage import save_image, ImageError, MAX_IMAGE_BYTES

SPECIALITY_ALIASES = {
    "batsman": "Batsman", "batter": "Batsman", "batting": "Batsman",
    "bowler": "Bowler", "bowling": "Bowler",
    "all-rounder": "All-rounder", "all rounder": "All-rounder", "allrounder": "All-rounder",
    "wicket-keeper": "Wicket-keeper", "wicket keeper": "Wicket-keeper", "wicketkeeper": "Wicket-keeper",
    "wicket keeping": "Wicket-keeper", "wicket-keeping": "Wicket-keeper", "keeper": "Wicket-keeper", "wk": "Wicket-keeper",
}
REQUIRED_COLUMNS = {"name", "phone", "speciality"}
KNOWN_COLUMNS = REQUIRED_COLUMNS | {
    "matches_played", "runs_scored", "wickets_taken", "photo_file", "email", "password",
}
PHOTO_TYPES = {  # extension -> (content type, magic-bytes check)
    "jpg": ("image/jpeg", lambda b: b[:3] == b"\xff\xd8\xff"),
    "jpeg": ("image/jpeg", lambda b: b[:3] == b"\xff\xd8\xff"),
    "png": ("image/png", lambda b: b[:8] == b"\x89PNG\r\n\x1a\n"),
    "webp": ("image/webp", lambda b: b[:4] == b"RIFF" and b[8:12] == b"WEBP"),
    "gif": ("image/gif", lambda b: b[:4] == b"GIF8"),
}


def normalize_phone(raw: str) -> str | None:
    s = (raw or "").strip()
    if re.fullmatch(r"\d+(\.0+)?", s):  # Excel may write 9876543210.0
        s = s.split(".")[0]
    digits = re.sub(r"\D", "", s)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits if re.fullmatch(r"[6-9]\d{9}", digits) else None


def parse_count(raw: str, field: str, errors: list) -> int:
    s = (raw or "").strip().replace(",", "")
    if not s:
        return 0
    if re.fullmatch(r"\d+(\.0+)?", s):
        return int(s.split(".")[0])
    errors.append(f"{field} must be a whole number >= 0 (got {raw!r})")
    return 0


def valid_email(email: str) -> bool:
    try:
        UserLogin(email=email, password="x")  # same validation the login form uses
        return True
    except Exception:
        return False


def load_photo(csv_dir: str, name: str, errors: list):
    """Return (bytes, content_type) for a photo next to the CSV, or None."""
    if not name:
        return None
    if os.path.basename(name) != name:
        errors.append(f"photo_file must be a plain file name in the CSV folder (got {name!r})")
        return None
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in PHOTO_TYPES:
        errors.append(f"photo_file must be .jpg/.jpeg/.png/.webp/.gif (got {name!r})")
        return None
    path = os.path.join(csv_dir, name)
    if not os.path.isfile(path):
        errors.append(f"photo not found: {name}")
        return None
    if os.path.getsize(path) > MAX_IMAGE_BYTES:
        errors.append(f"photo larger than 5MB: {name}")
        return None
    with open(path, "rb") as f:
        data = f.read()
    content_type, looks_right = PHOTO_TYPES[ext]
    if not looks_right(data):
        errors.append(f"photo is not a real {ext.upper()} file: {name}")
        return None
    return data, content_type


def read_rows(csv_path: str, domain: str):
    """Parse + validate the CSV. Returns (valid rows, error messages)."""
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            sys.exit("CSV is empty")
        header = {h: (h or "").strip().lower() for h in reader.fieldnames}
        missing = REQUIRED_COLUMNS - set(header.values())
        if missing:
            sys.exit(f"CSV is missing required column(s): {', '.join(sorted(missing))}")
        unknown = set(header.values()) - KNOWN_COLUMNS - {""}
        if unknown:
            print(f"note: ignoring unknown column(s): {', '.join(sorted(unknown))}")
        raw_rows = [{header[k]: (v or "").strip() for k, v in r.items() if k in header} for r in reader]

    csv_dir = os.path.dirname(os.path.abspath(csv_path))
    rows, problems, seen_phone, seen_email = [], [], {}, {}
    for line_no, r in enumerate(raw_rows, start=2):  # line 1 is the header
        if not any(r.values()):
            continue
        errors = []
        name = r.get("name", "")
        if name.lower().startswith("example "):
            problems.append(f"line {line_no}: skipped template example row ({name})")
            continue
        if not name:
            errors.append("name is required")
        phone = normalize_phone(r.get("phone", ""))
        if not phone:
            errors.append(f"phone must be a 10-digit Indian mobile (got {r.get('phone', '')!r})")
        spec_raw = r.get("speciality", "")
        speciality = SPECIALITY_ALIASES.get(spec_raw.lower().strip())
        if not speciality:
            errors.append(f"speciality must be Batsman / Bowler / All-rounder / Wicket-keeper (got {spec_raw!r})")
        stats = {
            k: parse_count(r.get(k, ""), k, errors)
            for k in ("matches_played", "runs_scored", "wickets_taken")
        }
        email = (r.get("email") or (f"{phone}@{domain}" if phone else "")).lower()
        if email and not valid_email(email):
            errors.append(f"email is not valid for login: {email}")
        password = r.get("password") or phone or ""
        if password and len(password) < 6:
            errors.append("password must be at least 6 characters")
        photo = load_photo(csv_dir, r.get("photo_file", ""), errors)

        if phone and phone in seen_phone:
            errors.append(f"duplicate phone, same as line {seen_phone[phone]}")
        if email and email in seen_email:
            errors.append(f"duplicate email, same as line {seen_email[email]}")

        if errors:
            problems.append(f"line {line_no} ({name or 'no name'}): " + "; ".join(errors))
            continue
        seen_phone[phone] = line_no
        seen_email[email] = line_no
        rows.append(dict(line=line_no, name=name, phone=phone, email=email, password=password,
                         speciality=speciality, photo=photo, photo_name=r.get("photo_file", ""), **stats))
    return rows, problems


async def run(args):
    rows, problems = read_rows(args.csv, args.domain)
    print(f"Read {len(rows)} valid row(s) from {args.csv}")
    for p in problems:
        print(f"  ! {p}")
    if not rows:
        return 1

    created = updated = photos = photos_kept = added_to_event = already_in_event = 0
    conflicts = []
    async with AsyncSessionLocal() as db:
        event = None
        if args.event_id is not None:
            event = (await db.execute(select(AuctionEvent).where(AuctionEvent.id == args.event_id))).scalar_one_or_none()
            if not event:
                print(f"Event {args.event_id} not found")
                return 1
            if event.status == AuctionStatus.completed:
                print(f"Event {args.event_id} is completed; not adding players")
                return 1
            if event.status != AuctionStatus.draft:
                print(f"note: event '{event.name}' is {event.status.value}; players are added as pending anyway")
            in_event = set((await db.execute(
                select(AuctionPlayer.player_id).where(AuctionPlayer.event_id == event.id)
            )).scalars().all())
            next_order = len(in_event) + 1

        for r in rows:
            by_phone = (await db.execute(
                select(User).where(User.phone == r["phone"], User.deleted_at.is_(None))
            )).scalars().all()
            by_email = (await db.execute(select(User).where(User.email == r["email"]))).scalar_one_or_none()
            if len(by_phone) > 1:
                conflicts.append(f"line {r['line']} ({r['name']}): several existing accounts share phone {r['phone']}; fix in the app first")
                continue
            user = by_phone[0] if by_phone else None
            if by_email and user and by_email.id != user.id:
                conflicts.append(f"line {r['line']} ({r['name']}): email {r['email']} belongs to a different account")
                continue
            if by_email and not user:
                if by_email.deleted_at is not None:
                    conflicts.append(f"line {r['line']} ({r['name']}): email {r['email']} belongs to a deleted account")
                    continue
                user = by_email  # same person registered with this email, phone missing/different

            if user is None:
                user = User(
                    name=r["name"], email=r["email"], phone=r["phone"],
                    hashed_password=hash_password(r["password"]),
                    roles=[ROLE_PLAYER], onboarded=True,
                )
                db.add(user)
                created += 1
            else:
                user.name = r["name"]
                user.phone = r["phone"]
                if args.reset_passwords:
                    user.hashed_password = hash_password(r["password"])
                updated += 1
            user.speciality = r["speciality"]
            user.matches_played = r["matches_played"]
            user.runs_scored = r["runs_scored"]
            user.wickets_taken = r["wickets_taken"]
            user.onboarded = True
            if r["photo"] and user.profile_photo and not args.replace_photos:
                photos_kept += 1
            elif r["photo"] and not args.dry_run:
                data, ctype = r["photo"]
                try:
                    user.profile_photo = await save_image(data, ctype, "profile")
                    photos += 1
                except ImageError as e:
                    conflicts.append(f"line {r['line']} ({r['name']}): photo {r['photo_name']}: {e}")
            elif r["photo"]:
                photos += 1
            await db.flush()

            if event is not None:
                if user.id in in_event:
                    already_in_event += 1
                else:
                    db.add(AuctionPlayer(event_id=event.id, player_id=user.id,
                                         base_price=event.player_base_price, current_bid=0,
                                         status=PlayerAuctionStatus.pending, auction_order=next_order))
                    in_event.add(user.id)
                    next_order += 1
                    added_to_event += 1

        if args.dry_run:
            await db.rollback()
        else:
            await db.commit()

    prefix = "DRY RUN, nothing written. Would have: " if args.dry_run else "Done: "
    print(f"{prefix}{created} created, {updated} updated, {photos} photo(s) set"
          + (f", {photos_kept} existing photo(s) kept" if photos_kept else "")
          + (f", {added_to_event} added to event {args.event_id} ({already_in_event} already in it)" if event else ""))
    for c in conflicts:
        print(f"  ! {c}")
    print(f"Logins: email = <phone>@{args.domain} unless the row has its own email; "
          f"password = phone number unless the row has its own"
          + ("" if args.reset_passwords else " (existing players keep their current password)"))
    return 1 if (problems or conflicts) else 0


def main():
    p = argparse.ArgumentParser(description="Import players from a CSV.")
    p.add_argument("--csv", default="seed/players.csv", help="CSV path (default: seed/players.csv)")
    p.add_argument("--domain", default="wpl.example",
                   help="email domain when a row has no email (default: wpl.example)")
    p.add_argument("--event-id", type=int, help="also add the players to this event")
    p.add_argument("--reset-passwords", action="store_true",
                   help="also reset existing players' passwords to the CSV/phone value")
    p.add_argument("--replace-photos", action="store_true",
                   help="also replace photos of players who already have one")
    p.add_argument("--dry-run", action="store_true", help="validate and report without writing")
    args = p.parse_args()
    if not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", args.domain.lower()):
        sys.exit(f"--domain doesn't look like a domain: {args.domain}")
    if not os.path.isfile(args.csv):
        sys.exit(f"CSV not found: {args.csv}")
    sys.exit(asyncio.run(run(args)))


if __name__ == "__main__":
    main()
