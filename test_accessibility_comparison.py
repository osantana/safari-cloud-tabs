#!/usr/bin/env python3
"""
Test accessibility access for multiple applications to diagnose Safari-specific issues.
"""

import sys
from typing import Optional

try:
    import objc
    from Cocoa import NSWorkspace, NSRunningApplication
    from ApplicationServices import (
        AXUIElementCreateApplication,
        AXUIElementCopyAttributeNames,
        AXUIElementCopyAttributeValue,
        kAXErrorSuccess,
        kAXTitleAttribute,
        kAXWindowsAttribute,
        kAXChildrenAttribute,
        kAXRoleAttribute,
    )
except ImportError as e:
    print(f"Error: Required PyObjC modules not found: {e}")
    sys.exit(1)


def get_ax_attribute_value(element, attribute):
    """Safely get an AX attribute value."""
    try:
        error_code, value = AXUIElementCopyAttributeValue(element, attribute, None)
        if error_code == kAXErrorSuccess:
            return value
        return None
    except Exception as e:
        print(f"Exception getting attribute {attribute}: {e}")
        return None


def get_ax_attribute_names(element):
    """Get all available attribute names for an element."""
    try:
        error_code, names = AXUIElementCopyAttributeNames(element, None)
        if error_code == kAXErrorSuccess:
            return names
        return []
    except Exception as e:
        print(f"Exception getting attribute names: {e}")
        return []


def test_app_accessibility(bundle_id, app_name):
    """Test accessibility access for a specific application."""
    print(f"\n=== Testing {app_name} ({bundle_id}) ===")

    # Find the application
    workspace = NSWorkspace.sharedWorkspace()
    running_apps = workspace.runningApplications()

    target_app = None
    for app in running_apps:
        if app.bundleIdentifier() == bundle_id:
            target_app = app
            break

    if not target_app:
        print(f"❌ {app_name} is not running")
        return False, False

    print(f"✅ {app_name} is running")

    # Get process ID
    pid = target_app.processIdentifier()
    print(f"{app_name} PID: {pid}")

    # Create accessibility reference
    app_ref = AXUIElementCreateApplication(pid)
    if not app_ref:
        print(f"❌ Could not create accessibility reference to {app_name}")
        return

    print(f"✅ Created accessibility reference to {app_name}")

    # Get all available attributes
    app_attrs = get_ax_attribute_names(app_ref)
    print(f"{app_name} app attributes: {len(app_attrs) if app_attrs else 0} found")
    if app_attrs:
        print(f"  Sample attributes: {list(app_attrs)[:5]}")

    # Test window detection
    windows = get_ax_attribute_value(app_ref, kAXWindowsAttribute)
    print(f"Windows found: {len(windows) if windows else 0}")

    if windows:
        for i, window in enumerate(windows[:2]):  # Show first 2 windows
            window_title = get_ax_attribute_value(window, kAXTitleAttribute)
            window_role = get_ax_attribute_value(window, kAXRoleAttribute)
            print(f"  Window {i+1}: title='{window_title}', role='{window_role}'")

    # Test children access
    children = get_ax_attribute_value(app_ref, kAXChildrenAttribute)
    print(f"Direct children: {len(children) if children else 0}")

    return len(app_attrs) > 0, len(windows) > 0 if windows else False


def main():
    """Test accessibility for multiple applications."""
    print("=== Accessibility API Comparison Test ===")

    # Test different applications
    apps_to_test = [
        ("com.apple.finder", "Finder"),
        ("com.apple.Safari", "Safari"),
        ("com.apple.TextEdit", "TextEdit"),
        ("com.apple.Terminal", "Terminal"),
    ]

    results = {}

    for bundle_id, app_name in apps_to_test:
        has_attrs, has_windows = test_app_accessibility(bundle_id, app_name)
        results[app_name] = (has_attrs, has_windows)

    print("\n=== Summary ===")
    print("App | Has Attributes | Has Windows")
    print("-" * 35)
    for app_name, (has_attrs, has_windows) in results.items():
        attr_status = "✅" if has_attrs else "❌"
        window_status = "✅" if has_windows else "❌"
        print(f"{app_name:<12} | {attr_status:<13} | {window_status}")

    # Check if it's a Safari-specific issue
    safari_working = results.get("Safari", (False, False))
    other_apps_working = any(has_attrs for app, (has_attrs, _) in results.items() if app != "Safari")

    if not safari_working[0] and other_apps_working:
        print("\n🔍 Safari-specific accessibility issue detected!")
        print("Other apps work, but Safari doesn't respond to accessibility queries.")
        print("This suggests Safari may need additional permissions or have specific restrictions.")
    elif not any(has_attrs for _, (has_attrs, _) in results.items()):
        print("\n🔍 General accessibility issue detected!")
        print("No apps respond to accessibility queries.")
        print("This suggests a system-wide accessibility permission problem.")
    else:
        print("\n🔍 Mixed results - further investigation needed.")


if __name__ == "__main__":
    main()
