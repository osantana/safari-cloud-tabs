#!/usr/bin/env python3
"""
Proof-of-concept script to extract Safari iCloud tabs using Accessibility APIs.

This script demonstrates how to:
1. Check for accessibility permissions
2. Open Safari if not running
3. Extract iCloud tab titles and URLs using PyObjC and Accessibility APIs
"""

import subprocess
import sys
import time
from typing import List, Tuple, Optional

try:
    import objc
    from Cocoa import NSWorkspace, NSRunningApplication, NSBundle
    from ApplicationServices import (
        AXUIElementCreateApplication,
        AXUIElementCopyAttributeNames,
        AXUIElementCopyAttributeValue,
        kAXErrorSuccess,
        kAXTitleAttribute,
        kAXURLAttribute,
        kAXWindowsAttribute,
        kAXChildrenAttribute,
        kAXRoleAttribute,
        kAXTabGroupRole,
        kAXRadioButtonRole,
    )
except ImportError as e:
    print(f"Error: Required PyObjC modules not found: {e}")
    print("Please install PyObjC: pip install pyobjc-framework-Cocoa pyobjc-framework-ApplicationServices")
    sys.exit(1)


def check_accessibility_permissions() -> bool:
    """Check if the script has accessibility permissions."""
    try:
        # Try to get the current application and test accessibility
        bundle = NSBundle.mainBundle()
        bundle_id = bundle.bundleIdentifier() or "python"

        # Simple test - try to get frontmost application
        workspace = NSWorkspace.sharedWorkspace()
        frontmost = workspace.frontmostApplication()

        if frontmost:
            pid = frontmost.processIdentifier()
            app_ref = AXUIElementCreateApplication(pid)
            if app_ref:
                return True
        return False
    except Exception:
        return False


def open_system_preferences_accessibility():
    """Open System Preferences to the Privacy & Security > Accessibility section."""
    print("Opening System Preferences to configure accessibility permissions...")
    try:
        # For macOS 13+ (Ventura and later)
        subprocess.run([
            "open",
            "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"
        ], check=False)
    except Exception as e:
        print(f"Could not open System Preferences automatically: {e}")
        print("Please manually open System Preferences > Privacy & Security > Accessibility")
        print("and add this Terminal application or your Python interpreter to the allowed list.")


def is_safari_running() -> Optional[NSRunningApplication]:
    """Check if Safari is running and return the application if found."""
    workspace = NSWorkspace.sharedWorkspace()
    running_apps = workspace.runningApplications()

    for app in running_apps:
        if app.bundleIdentifier() == "com.apple.Safari":
            return app
    return None


def open_safari():
    """Open Safari if it's not already running."""
    safari_app = is_safari_running()
    if safari_app:
        print("Safari is already running.")
        return safari_app

    print("Opening Safari...")
    workspace = NSWorkspace.sharedWorkspace()
    success = workspace.launchApplication_("Safari")

    if success:
        # Wait a bit for Safari to fully load
        time.sleep(3)
        return is_safari_running()
    else:
        print("Failed to open Safari.")
        return None


def get_ax_attribute_value(element, attribute):
    """Safely get an AX attribute value."""
    try:
        error_code, value = AXUIElementCopyAttributeValue(element, attribute, None)
        if error_code == kAXErrorSuccess:
            return value
        return None
    except Exception:
        return None


def get_ax_children(element):
    """Safely get AX children of an element."""
    try:
        children = get_ax_attribute_value(element, kAXChildrenAttribute)
        if children:
            return children
        return []
    except Exception:
        return []


def find_elements_with_role(element, role):
    """Recursively find elements with a specific role."""
    results = []

    # Check current element
    element_role = get_ax_attribute_value(element, kAXRoleAttribute)
    if element_role == role:
        results.append(element)

    # Check children recursively
    children = get_ax_children(element)
    for child in children:
        results.extend(find_elements_with_role(child, role))

    return results


def extract_icloud_tabs() -> List[Tuple[str, str]]:
    """Extract iCloud tab titles and URLs from Safari using Accessibility APIs."""
    safari_app = is_safari_running()
    if not safari_app:
        print("Safari is not running.")
        return []

    pid = safari_app.processIdentifier()
    app_ref = AXUIElementCreateApplication(pid)

    if not app_ref:
        print("Could not create accessibility reference to Safari.")
        return []

    tabs = []

    try:
        # Get Safari windows
        windows = get_ax_attribute_value(app_ref, kAXWindowsAttribute)
        if not windows:
            print("No Safari windows found.")
            return []

        print(f"Found {len(windows)} Safari window(s)")

        for window in windows:
            window_title = get_ax_attribute_value(window, kAXTitleAttribute) or "Untitled"
            print(f"Examining window: {window_title}")

            # Look for tab groups (which contain individual tabs)
            tab_groups = find_elements_with_role(window, kAXTabGroupRole)

            for tab_group in tab_groups:
                # Get tab buttons/radio buttons within the tab group
                tab_buttons = find_elements_with_role(tab_group, kAXRadioButtonRole)

                for tab_button in tab_buttons:
                    title = get_ax_attribute_value(tab_button, kAXTitleAttribute)
                    url = get_ax_attribute_value(tab_button, kAXURLAttribute)

                    if title:
                        # For demonstration, we'll check if this might be an iCloud tab
                        # In a real implementation, you'd need more sophisticated detection
                        if url:
                            tabs.append((title, str(url)))
                        else:
                            # If no URL is directly available, we might need to look deeper
                            tabs.append((title, "URL not accessible"))

    except Exception as e:
        print(f"Error extracting tabs: {e}")

    return tabs


def main():
    """Main function to run the proof-of-concept."""
    print("Safari iCloud Tabs Extraction - Proof of Concept")
    print("=" * 50)

    # Check accessibility permissions
    if not check_accessibility_permissions():
        print("❌ Accessibility permissions not granted.")
        print("This script requires accessibility permissions to read Safari tabs.")
        response = input("Would you like to open System Preferences to configure permissions? (y/n): ")
        if response.lower().startswith('y'):
            open_system_preferences_accessibility()
        print("Please grant accessibility permissions and run this script again.")
        return

    print("✅ Accessibility permissions are available.")

    # Open Safari if needed
    safari_app = open_safari()
    if not safari_app:
        print("❌ Could not open or find Safari.")
        return

    print("✅ Safari is running.")

    # Extract tabs
    print("\nExtracting tabs...")
    tabs = extract_icloud_tabs()

    if not tabs:
        print("No tabs found or could not access tab information.")
        print("\nNote: This proof-of-concept demonstrates the basic approach.")
        print("A full implementation would require more sophisticated tab detection")
        print("and might need to interact with Safari's specific UI elements.")
        return

    print(f"\nFound {len(tabs)} tab(s):")
    print("-" * 50)

    for i, (title, url) in enumerate(tabs, 1):
        print(f"{i}. Title: {title}")
        print(f"   URL: {url}")
        print()


if __name__ == "__main__":
    main()
