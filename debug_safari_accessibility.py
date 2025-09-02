#!/usr/bin/env python3
"""
Debug script to explore Safari's accessibility structure and diagnose tab detection issues.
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


def is_safari_running() -> Optional[NSRunningApplication]:
    """Check if Safari is running and return the application if found."""
    workspace = NSWorkspace.sharedWorkspace()
    running_apps = workspace.runningApplications()

    for app in running_apps:
        if app.bundleIdentifier() == "com.apple.Safari":
            return app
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


def get_ax_attribute_names(element):
    """Get all available attribute names for an element."""
    try:
        error_code, names = AXUIElementCopyAttributeNames(element, None)
        if error_code == kAXErrorSuccess:
            return names
        return []
    except Exception:
        return []


def get_ax_children(element):
    """Safely get AX children of an element."""
    try:
        children = get_ax_attribute_value(element, kAXChildrenAttribute)
        if children:
            return children
        return []
    except Exception:
        return []


def explore_element(element, depth=0, max_depth=3):
    """Recursively explore an accessibility element and print its structure."""
    if depth > max_depth:
        return

    indent = "  " * depth

    # Get element role
    role = get_ax_attribute_value(element, kAXRoleAttribute)
    title = get_ax_attribute_value(element, kAXTitleAttribute)

    print(f"{indent}Element: role={role}, title='{title or 'N/A'}'")

    # Get all available attributes
    attrs = get_ax_attribute_names(element)
    if attrs:
        print(f"{indent}  Available attributes: {list(attrs)[:5]}{'...' if len(attrs) > 5 else ''}")

    # Get children
    children = get_ax_children(element)
    if children:
        print(f"{indent}  Children count: {len(children)}")

        # Recursively explore first few children
        for i, child in enumerate(children[:3]):  # Limit to first 3 children to avoid too much output
            print(f"{indent}  Child {i+1}:")
            explore_element(child, depth + 2, max_depth)

        if len(children) > 3:
            print(f"{indent}  ... and {len(children) - 3} more children")
    else:
        print(f"{indent}  No children")


def debug_safari_accessibility():
    """Debug Safari's accessibility structure."""
    print("=== Safari Accessibility Debug ===")

    # Check if Safari is running
    safari_app = is_safari_running()
    if not safari_app:
        print("❌ Safari is not running")
        return

    print("✅ Safari is running")

    # Get Safari's process ID
    pid = safari_app.processIdentifier()
    print(f"Safari PID: {pid}")

    # Create accessibility reference
    app_ref = AXUIElementCreateApplication(pid)
    if not app_ref:
        print("❌ Could not create accessibility reference to Safari")
        return

    print("✅ Created accessibility reference to Safari")

    # Get all available attributes on the Safari application
    app_attrs = get_ax_attribute_names(app_ref)
    print(f"Safari app attributes: {list(app_attrs) if app_attrs else 'None'}")

    # Try to get windows using different approaches
    print("\n=== Testing Window Detection ===")

    # Approach 1: kAXWindowsAttribute
    windows = get_ax_attribute_value(app_ref, kAXWindowsAttribute)
    print(f"Windows via kAXWindowsAttribute: {len(windows) if windows else 0}")

    if windows:
        for i, window in enumerate(windows):
            window_title = get_ax_attribute_value(window, kAXTitleAttribute)
            window_role = get_ax_attribute_value(window, kAXRoleAttribute)
            print(f"  Window {i+1}: title='{window_title}', role='{window_role}'")

    # Approach 2: Get children of the application
    print(f"\n=== Safari App Children ===")
    app_children = get_ax_children(app_ref)
    print(f"Safari app has {len(app_children)} direct children")

    for i, child in enumerate(app_children):
        child_role = get_ax_attribute_value(child, kAXRoleAttribute)
        child_title = get_ax_attribute_value(child, kAXTitleAttribute)
        print(f"  Child {i+1}: role='{child_role}', title='{child_title}'")

    # If we have windows, explore their structure
    if windows and len(windows) > 0:
        print(f"\n=== Exploring First Window Structure ===")
        explore_element(windows[0], depth=0, max_depth=4)

    # Alternative: explore app children that might be windows
    elif app_children:
        print(f"\n=== Exploring First App Child Structure ===")
        explore_element(app_children[0], depth=0, max_depth=4)


if __name__ == "__main__":
    debug_safari_accessibility()
