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
| `team_owner` | no | `yes` / `no` (blank = no). Marks captain candidates; it does not create teams | `yes` |
| `photo_file` | no | File name of the player's photo, saved in the **same folder as the CSV** (jpg/jpeg/png/webp). Blank = initial shown instead | `rahul.jpg` |
| `email` | no | Login email. Blank = `<phone>@<domain>` (domain chosen at import, e.g. `wpl.invalid`) | |
| `password` | no | Login password. Blank = the phone number | |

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
