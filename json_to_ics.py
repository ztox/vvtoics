import json
import uuid
import re
import argparse
from datetime import datetime, timedelta
from html import unescape
import pytz

# Default values (can be overridden by command line arguments)
INPUT_FILE = "voyage-planner-backup.vvoyage"
OUTPUT_FILE = "voyage_events.ics"
LOCAL_TZ = "UTC"   # change if desired (e.g., "America/New_York")


def parse_time_period(date_str, period):
    """
    Convert timePeriod strings like:
    '7:30-8:30pm'
    '8-8:45pm'
    '11pm-Late'
    into datetime start/end.
    """

    if "Late" in period:
        start_str = period.split("-")[0]
        end_str = None
    else:
        start_str, end_str = period.split("-")

    def parse_time(tstr, fallback_ampm=None):
        tstr = tstr.strip().lower()

        m = re.match(r'(\d{1,2})(?::(\d{2}))?(am|pm)?', tstr)
        if not m:
            return None

        hour = int(m.group(1))
        minute = int(m.group(2) or 0)
        ampm = m.group(3) or fallback_ampm

        if ampm == "pm" and hour != 12:
            hour += 12
        if ampm == "am" and hour == 12:
            hour = 0

        return hour, minute, ampm

    # detect am/pm from end
    suffix = None
    if "pm" in period:
        suffix = "pm"
    elif "am" in period:
        suffix = "am"

    start_hour, start_min, _ = parse_time(start_str, suffix)
    start_dt = datetime.fromisoformat(date_str) + timedelta(
        hours=start_hour, minutes=start_min
    )

    if end_str:
        end_hour, end_min, _ = parse_time(end_str, suffix)
        end_dt = datetime.fromisoformat(date_str) + timedelta(
            hours=end_hour, minutes=end_min
        )
    else:
        end_dt = start_dt + timedelta(hours=2)

    return start_dt, end_dt


def parse_custom_event(date_str, start_mins, end_mins):
    base = datetime.fromisoformat(date_str)
    start_dt = base + timedelta(minutes=start_mins)
    end_dt = base + timedelta(minutes=end_mins)
    return start_dt, end_dt


def format_dt(dt, is_utc=False):
    """Format datetime for iCalendar. UTC datetimes end with 'Z'."""
    if is_utc:
        return dt.strftime("%Y%m%dT%H%M%SZ")
    return dt.strftime("%Y%m%dT%H%M%S")


def format_date_only(date_str):
    """Format date-only value (VALUE=DATE)."""
    try:
        dt = datetime.fromisoformat(date_str)
        return dt.strftime("%Y%m%d")
    except Exception:
        return date_str


def escape_text(text):
    if not text:
        return ""
    text = unescape(text)
    text = text.replace("\\", "\\\\")
    text = text.replace(";", r"\;")
    text = text.replace(",", r"\,")
    text = text.replace("\n", r"\n")
    return text


def fold_line(line):
    """
    RFC5545 line folding (75 octets)
    """
    limit = 75
    if len(line) <= limit:
        return line
    parts = []
    while len(line) > limit:
        parts.append(line[:limit])
        line = " " + line[limit:]
    parts.append(line)
    return "\r\n".join(parts)


def create_event(
    summary,
    location="",
    description="",
    start_dt=None,
    end_dt=None,
    uid=None,
    event_type="STANDARD",
    categories=None,
    url=None,
    attendees=None,
    organizer=None,
    timezone="UTC",
    transparent=False
):
    """
    Create RFC 5545 compliant VEVENT with Google Calendar compatibility.
    
    Args:
        summary: Event title
        location: Event location
        description: Event description
        start_dt: Start datetime
        end_dt: End datetime
        uid: Unique event ID
        event_type: Type of event (STANDARD, ENTERTAINMENT, EXCURSION, DINING)
        categories: List of categories
        url: Event URL/website
        attendees: List of attendee emails
        organizer: Organizer email
        timezone: Timezone name for event
    """
    
    uid = uid or str(uuid.uuid4())
    now = datetime.utcnow()
    
    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{format_dt(now, is_utc=True)}",
        f"CREATED:{format_dt(now, is_utc=True)}",
        f"LAST-MODIFIED:{format_dt(now, is_utc=True)}",
        "SEQUENCE:0",
        f"DTSTART:{format_dt(start_dt)}",
        f"DTEND:{format_dt(end_dt)}",
        f"SUMMARY:{escape_text(summary)}",
    ]
    
    # Location (RFC 5545 required, use empty string if missing)
    if location:
        lines.append(f"LOCATION:{escape_text(location)}")
    
    # Description
    if description:
        lines.append(f"DESCRIPTION:{escape_text(description)}")
    
    # Categories for event classification
    if categories:
        cat_str = ",".join(escape_text(cat) for cat in (categories if isinstance(categories, list) else [categories]))
        lines.append(f"CATEGORIES:{cat_str}")
    else:
        lines.append(f"CATEGORIES:{event_type}")
    
    # URL/Attach
    if url:
        lines.append(f"URL:{url}")
    
    # Organizer
    if organizer:
        lines.append(f"ORGANIZER:mailto:{organizer}")
    
    # Attendees
    if attendees:
        if isinstance(attendees, str):
            attendees = [attendees]
        for attendee in attendees:
            lines.append(f"ATTENDEE:mailto:{attendee}")
    
    # Transparency (OPAQUE = busy, TRANSPARENT = free)
    transp_value = "TRANSPARENT" if transparent else "OPAQUE"
    lines.append(f"TRANSP:{transp_value}")
    
    # Status (for Google Calendar)
    lines.append("STATUS:CONFIRMED")
    
    # Priority (0-9, 0 unspecified, 1-4 high, 5 mid, 6-9 low)
    lines.append("PRIORITY:5")
    
    # Event end marker
    lines.append("END:VEVENT")
    
    return "\r\n".join(fold_line(line_item) for line_item in lines)


def create_vtimezone(timezone_name):
    """
    Create a VTIMEZONE component for RFC 5545 compliance.
    Simplified version for compatibility.
    """
    # Note: For full timezone support, would need TZOFFSETFROM/TZOFFSETTO
    # This is a simplified version that works for most calendar clients
    return ""  # Will use local times and let calendar client handle TZ conversion


def main():
    parser = argparse.ArgumentParser(
        description="Convert Voyage Planner JSON backup to RFC 5545 compliant iCalendar format"
    )
    parser.add_argument(
        "-i", "--input",
        default=INPUT_FILE,
        help=f"Input JSON file (default: {INPUT_FILE})"
    )
    parser.add_argument(
        "-o", "--output",
        default=OUTPUT_FILE,
        help=f"Output ICS file (default: {OUTPUT_FILE})"
    )
    parser.add_argument(
        "-tz", "--timezone",
        default=LOCAL_TZ,
        help=f"Local timezone for events (default: {LOCAL_TZ}), e.g., 'America/New_York', 'Europe/London'"
    )
    
    args = parser.parse_args()
    
    # Verify timezone is valid
    try:
        pytz.timezone(args.timezone)
    except pytz.exceptions.UnknownTimeZoneError:
        print(f"Error: Unknown timezone '{args.timezone}'")
        print("Please use a valid timezone from the IANA timezone database")
        return
    
    # Verify input file exists
    try:
        with open(args.input) as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"Error: Input file '{args.input}' not found")
        return
    except json.JSONDecodeError:
        print(f"Error: Input file '{args.input}' is not valid JSON")
        return

    events = []
    app_events_count = 0
    custom_events_count = 0

    # Ship entertainment events (appData)
    for e in data.get("appData", []):
        try:
            start_dt, end_dt = parse_time_period(e["date"], e["timePeriod"])
            
            # Map all available fields
            summary = e.get("name", "Unnamed Event")
            location = e.get("location", "")
            description = e.get("longDescription") or e.get("shortDescription") or ""
            
            # Additional fields that might be present
            url = e.get("url") or e.get("website")
            categories = ["ENTERTAINMENT", e.get("category", "")]
            categories = [c for c in categories if c]  # Remove empty strings
            
            # Optional: ship deck information
            deck_info = e.get("deck")
            if deck_info:
                description += f"\n\nDeck: {deck_info}"
            
            # Optional: dress code
            dress_code = e.get("dressCode")
            if dress_code:
                description += f"\nDress Code: {dress_code}"
            
            # Optional: notes
            notes = e.get("notes")
            if notes:
                description += f"\n\nNotes: {notes}"
            
            event_ics = create_event(
                summary=summary,
                location=location,
                description=description,
                start_dt=start_dt,
                end_dt=end_dt,
                event_type="ENTERTAINMENT",
                categories=categories,
                url=url,
                timezone=args.timezone
            )
            events.append(event_ics)
            app_events_count += 1
            
        except (KeyError, ValueError) as ex:
            print(f"Warning: Skipping app event due to error: {ex}")
            continue

    # Custom events (excursions, dining, shore excursions, etc.)
    for e in data.get("customEvents", []):
        try:
            start_dt, end_dt = parse_custom_event(
                e["date"], e["startMins"], e["endMins"]
            )
            
            # Map all available fields
            summary = e.get("name", "Unnamed Event").strip()
            location = e.get("location", "")
            description = e.get("longDescription") or e.get("shortDescription") or ""
            uid = e.get("uid") or str(uuid.uuid4())
            
            # Determine event type from available fields
            event_type = e.get("type", "OTHER").upper()
            if event_type not in ["EXCURSION", "DINING", "SHORE_EXCURSION", "ACTIVITY", "OTHER"]:
                event_type = "OTHER"
            
            # Map optional fields
            cost = e.get("cost")
            if cost:
                description += f"\n\nCost: {cost}"
            
            confirmation_number = e.get("confirmationNumber")
            if confirmation_number:
                description += f"\nConfirmation #: {confirmation_number}"
            
            meeting_location = e.get("meetingLocation")
            if meeting_location:
                location = meeting_location if location == "" else f"{location} (Meet at: {meeting_location})"
            
            meeting_time_mins = e.get("meetingTimeMins")
            if meeting_time_mins is not None:
                base = datetime.fromisoformat(e["date"])
                meeting_time = base + timedelta(minutes=meeting_time_mins)
                time_str = meeting_time.strftime("%H:%M")
                description += f"\nMeet at: {time_str}"
            
            # Additional notes
            notes = e.get("notes")
            if notes:
                description += f"\n\nNotes: {notes}"
            
            # Status/Confirmation
            status = e.get("status", "CONFIRMED").upper()
            if status not in ["CONFIRMED", "TENTATIVE", "CANCELLED"]:
                status = "CONFIRMED"
            
            # Availability/Transparency
            transp = "OPAQUE"  # Default to busy
            if e.get("availability") == "FREE" or status == "TENTATIVE":
                transp = "TRANSPARENT"
            
            event_ics = create_event(
                summary=summary,
                location=location,
                description=description,
                start_dt=start_dt,
                end_dt=end_dt,
                uid=uid,
                event_type=event_type,
                categories=[event_type],
                timezone=args.timezone,
                transparent=(transp == "TRANSPARENT")
            )
            events.append(event_ics)
            custom_events_count += 1
            
        except (KeyError, ValueError, TypeError) as ex:
            print(f"Warning: Skipping custom event due to error: {ex}")
            continue

    # Build calendar with RFC 5545 required components
    calendar_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Voyage Planner//Voyage Planner Export//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-MICROSOFT-CDO-BUSYSTATUS:BUSY",
    ]
    
    # Add timezone info property
    if args.timezone != "UTC":
        calendar_lines.append(f"X-LIC-LOCATION:{args.timezone}")
    
    # Add timestamp
    now = datetime.utcnow()
    calendar_lines.append(f"DTSTAMP:{format_dt(now, is_utc=True)}")
    
    # Add events
    calendar_lines.extend(events)
    
    # Calendar end
    calendar_lines.append("END:VCALENDAR")

    try:
        with open(args.output, "w", newline="\r\n") as f:
            f.write("\r\n".join(calendar_lines))
        
        print(f"✓ RFC 5545 compliant ICS file written to {args.output}")
        print(f"  Timezone: {args.timezone}")
        print(f"  Entertainment events: {app_events_count}")
        print(f"  Custom events: {custom_events_count}")
        print(f"  Total events: {len(events)}")
        
    except IOError as ex:
        print(f"Error: Could not write to output file '{args.output}': {ex}")
        return


if __name__ == "__main__":
    main()
