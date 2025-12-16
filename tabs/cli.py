import argparse
import os
import sqlite3
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from typing import Iterable


DEFAULT_DB = str(Path.home() / "Library/Containers/com.apple.Safari/Data/Library/Safari/CloudTabs.db")

def connect_db(db_path: str) -> sqlite3.Connection:
    if not os.path.exists(db_path):
        sys.exit(f"ERROR: database not found: {db_path}")
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        sys.exit(f"ERROR opening SQLite: {e}")


def list_devices(conn: sqlite3.Connection) -> list[str]:
    sql = "SELECT device_name FROM cloud_tab_devices ORDER BY device_name;"
    try:
        rows = conn.execute(sql).fetchall()
    except sqlite3.Error as e:
        sys.exit(f"ERROR querying devices: {e}")
    return [r["device_name"] for r in rows if r["device_name"]]

def fetch_urls(
    conn: sqlite3.Connection,
    device_filter: str = '',
    contains: str = '',
    limit: int = 0,
) -> list[tuple[str, str]]:
    clauses = ["c.url LIKE 'http%'"]
    params: list = []

    if device_filter:
        clauses.append("d.device_name LIKE ?")
        params.append(f"%{device_filter}%")

    if contains:
        clauses.append("c.url LIKE ?")
        params.append(f"%{contains}%")

    where = "WHERE " + " AND ".join(clauses) if clauses else ""

    if limit > 0:
        limit_clause = "LIMIT ?"
        params.append(limit)
    else:
        limit_clause = ""

    sql = f"""
    SELECT d.device_name AS device, c.position AS pos, c.url AS url
    FROM cloud_tabs c
    LEFT JOIN cloud_tab_devices d ON c.device_uuid = d.device_uuid
    {where}
    GROUP BY url
    ORDER BY d.device_name NULLS LAST, c.position DESC
    {limit_clause}
    ;
    """

    try:
        rows = conn.execute(sql, params).fetchall()
    except sqlite3.Error as e:
        sys.exit(f"ERROR querying URLs: {e}")

    return [(row["device"], row["url"]) for row in rows if row["url"]]


def pick_browser(name: str = "default"):
    name = name.lower()
    mapping = {
        "default": None,
        "safari": "safari",
        "chrome": "google-chrome" if sys.platform != "darwin" else "chrome",
        "firefox": "firefox",
    }
    key = mapping.get(name, name)
    return webbrowser.get(key)


def open_all(urls: Iterable[str], controller, delay: float, new_tab: bool = True):
    if new_tab:
        opener = controller.open_new_tab
    else:
        opener = controller.open

    count = 0
    for url in urls:
        try:
            opener(url)
            count += 1
        except webbrowser.Error as exc:
            print(f"Failed opening {url}: {exc}", file=sys.stderr)
        time.sleep(max(0.0, delay))
    return count



def get_safari_tabs_state():
    script = """
    set safariState to ""
    tell application "Safari"
        repeat with w in windows
            repeat with t in tabs of w
                set safariState to safariState & (URL of t as text) & linefeed
            end repeat
        end repeat
    end tell
    return safariState
    """
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            text=True,
            capture_output=True,
            check=True,
        )
        tabs = result.stdout.strip().split("\n")
        return [tab for tab in tabs if tab]
    except subprocess.CalledProcessError as e:
        print("Failed to fetch Safari tabs:", e)
        return []


def close_safari():
    script = 'tell application "Safari" to quit'
    try:
        subprocess.run(["osascript", "-e", script], check=True)
        time.sleep(2)
    except subprocess.CalledProcessError as e:
        print("Failed to terminate Safari:", e)


def reopen_safari_with_tabs(tabs):
    script = 'tell application "Safari" to activate\n'
    script += "delay 2\n"  # Wait for Safari to fully load
    for tab in tabs:
        script += f'tell application "Safari" to open location "{tab}"\n'
    try:
        subprocess.run(["osascript", "-e", script], check=True)
    except subprocess.CalledProcessError as e:
        print("Failed to reopen Safari with tabs:", e)

def restart_safari_gracefully():
    tabs = get_safari_tabs_state()
    if not tabs:
        print("No tabs found or failed to fetch tabs.")
        return

    print(f"Found {len(tabs)} tabs to restore.")
    close_safari()

    print("Reopening Safari...")
    reopen_safari_with_tabs(tabs)
    print("Safari has been restarted with previous tabs restored.")


def main():
    ap = argparse.ArgumentParser(
        description="Opens Safari iCloud Tabs (CloudTabs.db) in browser."
    )
    ap.add_argument("--db", default=DEFAULT_DB, help=f"Path to CloudTabs.db (default: {DEFAULT_DB})")
    ap.add_argument("--device", help="Filter by device name (substring)")
    ap.add_argument("--contains", help="Filter by URL substring (e.g., 'docs.google.com')")
    ap.add_argument("--limit", type=int, default=0, help="Limit the number of URLs opened")
    ap.add_argument("--delay", type=float, default=0.2, help="Delay between opens (seconds, default: 0.2)")
    ap.add_argument("--browser", choices=["default", "safari", "chrome", "firefox"],
                    default="default", help="Choose browser (default: system default)")
    ap.add_argument("--print", dest="dry_run", action="store_true",
                    help="Don't open; just print URLs")
    ap.add_argument("--list-devices", action="store_true", help="List devices and exit")
    args = ap.parse_args()

    conn = connect_db(args.db)

    if args.list_devices:
        devices = list_devices(conn)
        if not devices:
            print("No devices found.")
            return
        print("Devices with iCloud Tabs:")
        for d in devices:
            print(f"- {d}")
        return

    rows = fetch_urls(conn, args.device, args.contains, args.limit)
    if not rows:
        msg = "No URLs found"
        if args.device:
            msg += f" for device containing '{args.device}'"
        if args.contains:
            msg += f" with substring '{args.contains}'"
        print(msg + ".")
        return

    print(f"Found {len(rows)} URLs:")
    for dev, url in rows:
        print(f"[{dev}] {url}")

    if args.dry_run:
        return

    controller = pick_browser(args.browser)
    opened = open_all((u for _, u in rows), controller, delay=args.delay)
    print(f"Opened {opened} tabs.")

if __name__ == "__main__":
    main()
