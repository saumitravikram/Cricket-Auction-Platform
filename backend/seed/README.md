# Player seed template

Fill `players_template.csv` (Excel or Google Sheets, then save or download as **CSV**).
One row per player. Delete the two `Example ...` rows before importing.

| Column | Required | What to put | Example |
|---|---|---|---|
| `name` | yes | Player's full name | `Rahul Sharma` |
| `phone` | yes | 10-digit mobile, no +91, no spaces. Used as the unique key: re-importing the same phone updates that player instead of creating a duplicate | `9876543210` |
| `speciality` | yes | Exactly one of: `Batsman`, `Bowler`, `All-rounder`, `Wicket-keeper` | `All-rounder` |
| `matches_played` | no | Whole number, blank = 0 | `40` |
| `runs_scored` | no | Whole number, blank = 0 | `1250` |
| `wickets_taken` | no | Whole number, blank = 0 | `12` |
| `photo_file` | no | File name of the player's photo, saved in the **same folder as the CSV** (jpg/jpeg/png/webp). Blank = initial shown instead | `rahul.jpg` |
| `email` | no | Login email. Blank = `<phone>@<domain>` (default domain `wpl.example`: reserved, never delivers mail, but valid for login. Change with `--domain`) | |
| `password` | no | Login password, at least 6 characters. Blank = the phone number. Only set when the player is first created | |

## Tips

- In Excel, format the `phone` column as **Text** before pasting numbers, so it stays exactly 10 digits.
- Speciality from the Google Form maps as: All-Rounder → `All-rounder`, Batting → `Batsman`, Bowling → `Bowler`, Wicket keeping → `Wicket-keeper`.
- Remove duplicate submissions (same person twice) before importing.
- Keep the filled CSV and photos **out of git**: they contain personal data. In `backend/seed/`, every `.csv` except this template, and all `.jpg/.jpeg/.png/.webp` files, are gitignored.

## Folder layout for the import

    backend/seed/
      players.csv        <- your filled copy of the template
      rahul.jpg          <- photos sit next to the CSV
      neha.png
      ...

## Running the import

From the repo root, with the app running (`docker compose up -d`):

    # 1. Check the file. Writes nothing, lists every problem row with its line number
    docker compose exec backend python import_players.py --dry-run

    # 2. Import (create new players, update existing ones matched by phone)
    docker compose exec backend python import_players.py

    # Or import AND add everyone to an event as pending players (event id is in the URL, e.g. /organizer/events/7)
    docker compose exec backend python import_players.py --event-id 7

Options:

| Option | Effect |
|---|---|
| `--csv seed/other.csv` | Use a different file (default `seed/players.csv`) |
| `--domain mywpl.example` | Email domain for rows without an email (default `wpl.example`) |
| `--event-id N` | Also add the players to event N at its base price (skips players already in it) |
| `--reset-passwords` | Also reset existing players' passwords to the CSV value / phone |
| `--replace-photos` | Also replace photos of players who already have one (by default a photo is only added when the player has none) |
| `--dry-run` | Validate and report only |

Safe to re-run: it matches players by phone, so fixing a row and running again updates that player.
Rows that fail validation are skipped and listed; the rest are imported. Exit code is 1 if any row was skipped.

Players log in with email `<phone>@wpl.example` and password = their phone number (unless the row sets them).

