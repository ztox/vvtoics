# Virgin Voyages Planner Backup to ICS

A small Python utility that converts a backup export from [claytonraymond2004/virgin-voyages-planner](https://github.com/claytonraymond2004/virgin-voyages-planner) into an `.ics` calendar file for import into major calendar apps.

## Important Disclaimer

- This is a **poorly supported, vibe-coded utility**.
- It works for my use case, but there are no guarantees, no formal releases, and no dedicated support.
- Always keep your original backup file so you can retry with different settings if needed.

## Credit

This script depends on the excellent base project:

- [claytonraymond2004/virgin-voyages-planner](https://github.com/claytonraymond2004/virgin-voyages-planner)

That app does the heavy lifting (viewing, organizing, and exporting your voyage planning data). This repo only converts its backup JSON into ICS format.

## What This Script Does

- Reads a Virgin Voyages Planner backup JSON file.
- Converts:
  - app events (`appData`)
  - custom events (`customEvents`)
- Writes a single `.ics` file you can import into calendar apps.

## Prerequisites

- Python 3.9+
- `pip`
- The Python package `pytz`
- A backup export from Virgin Voyages Planner (JSON file)

## Step 1: Export a Backup from Virgin Voyages Planner

1. Open the planner app: <https://claytonraymond2004.github.io/virgin-voyages-planner/>
2. Load your voyage data in the app (if not already loaded).
3. Open the **hamburger menu** (top menu icon).
4. Click **Export Backup**.
5. Save the downloaded backup file to your computer.

Tip: The planner README calls this the Backup & Restore flow (Export Backup from menu, then upload backup to restore).

## Step 2: Run This Converter

From this folder (the one containing `json_to_ics.py`):

```bash
python3 -m pip install pytz
```

### Basic run (explicit file names)

```bash
python3 json_to_ics.py -i your-backup-file.json -o voyage_events.ics
```

### Optional timezone override

Default timezone is `UTC`. To use your local timezone:

```bash
python3 json_to_ics.py -i your-backup-file.json -o voyage_events.ics -tz America/New_York
```

### Full flag reference

```bash
python3 json_to_ics.py --help
```

- `-i, --input` input JSON file (default: `voyage-planner-backup.vvoyage`)
- `-o, --output` output ICS file (default: `voyage_events.ics`)
- `-tz, --timezone` IANA timezone (default: `UTC`)

## Step 3: Import ICS into Google Calendar (Web)

1. Open <https://calendar.google.com/> in a browser.
2. In the left sidebar, find **Other calendars**.
3. Click the **+** next to **Other calendars**.
4. Click **Import**.
5. Under **Select file from your computer**, choose your generated `.ics` file (for example `voyage_events.ics`).
6. Choose the destination calendar.
7. Click **Import**.
8. Refresh your calendar view if events do not appear immediately.

## Step 4: Import ICS into Apple Calendar

### Mac (Apple Calendar app)

1. Open **Calendar**.
2. In the menu bar, click **File** -> **Import...**
3. Select `voyage_events.ics`.
4. Choose the calendar to import into (or create a new one).
5. Confirm import.

### iPhone/iPad

Apple Calendar on iOS/iPadOS does not provide the same direct local-file import flow as Mac for most users.

Recommended beginner path:

1. Import the `.ics` into a cloud calendar first (Google, Outlook, or iCloud on web).
2. Ensure that account is enabled in iPhone/iPad calendar settings.
3. Let Calendar sync the imported events down to your device.

## Step 5: Import ICS into Outlook Calendar

### Outlook on the web

1. Open <https://outlook.live.com/calendar/> (personal) or your Microsoft 365 Outlook web calendar.
2. Click **Add calendar**.
3. Choose **Upload from file** (wording may vary slightly by account type).
4. Select `voyage_events.ics`.
5. Choose the target calendar.
6. Click **Import**.

### Outlook desktop (Windows/Mac)

1. Open Outlook.
2. Go to Calendar.
3. Use **File** -> **Open & Export** -> **Import/Export** (Windows) or **File** -> **Import** (Mac).
4. Choose iCalendar/ICS import.
5. Select `voyage_events.ics` and complete the prompts.

## Troubleshooting

- **`Unknown timezone` error**
  - Use a valid IANA timezone name like `America/New_York`, `America/Chicago`, `Europe/London`.
- **`Input file not found` error**
  - Confirm the path and filename in `-i`.
- **Events missing after import**
  - Check the destination calendar you imported into.
  - Verify date range filters in your calendar view.
  - Re-run conversion with a timezone closer to your voyage planning timezone.
- **Bad file format / JSON error**
  - Re-export backup from Virgin Voyages Planner and try again.

## Known Limitations

- This script is best-effort and may not perfectly map every field from future planner backup formats.
- Calendar app behavior varies (especially around timezone display and overlap handling).
- No formal backward compatibility guarantee.

## License / Usage

No formal support promise. Use at your own risk and verify imported events before travel.
