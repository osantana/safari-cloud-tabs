# Safari Tabs

A command-line tool for managing Safari iCloud Tabs. This utility allows you to
list, filter, and open Safari tabs that are synchronized across your Apple
devices via iCloud.

## Features

- List all devices with iCloud Tabs
- Filter tabs by device name or URL content
- Open tabs in your preferred browser
- Print tab information without opening
- Batch open multiple tabs with configurable delays
- Support for multiple browsers (Safari, Chrome, Firefox)

## Installation

Install from PyPI:

```bash
pip install safari-tabs
```

## Requirements

- Python 3.13+
- macOS (required for accessing Safari's CloudTabs.db)
- Safari with iCloud Tabs enabled

## Usage

### Basic Commands

```bash
# List all available devices with iCloud tabs
safari-tabs --list-devices

# Open all tabs from all devices
safari-tabs

# Print all tabs without opening them
safari-tabs --print
```

### Filtering Options

```bash
# Filter tabs by device name (substring match)
safari-tabs --device "iPhone"

# Filter tabs by URL content
safari-tabs --contains "github.com"

# Combine filters
safari-tabs --device "MacBook" --contains "docs.google.com"

# Limit the number of tabs opened
safari-tabs --limit 5
```

### Browser Selection

```bash
# Open in Safari (default on macOS)
safari-tabs --browser safari

# Open in Chrome
safari-tabs --browser chrome

# Open in Firefox
safari-tabs --browser firefox

# Use system default browser
safari-tabs --browser default
```

### Advanced Options

```bash
# Custom database path
safari-tabs --db "/path/to/CloudTabs.db"

# Adjust delay between opening tabs (default: 0.15 seconds)
safari-tabs --delay 0.5

# Combine multiple options
safari-tabs --device "iPhone" --limit 3 --browser chrome --delay 1.0
```

## Examples

### Example 1: List all devices

```bash
$ safari-tabs --list-devices
Devices with iCloud Tabs:
- John's iPhone
- John's MacBook Pro
- John's iPad
```

### Example 2: Print tabs from a specific device

```bash
$ safari-tabs --device "iPhone" --print
Found 3 URLs:
[John's iPhone] https://github.com/user/repo
[John's iPhone] https://stackoverflow.com/questions/123
[John's iPhone] https://docs.python.org/3/
```

### Example 3: Open tabs with specific content

```bash
$ safari-tabs --contains "github" --browser chrome
Found 2 URLs:
[John's iPhone] https://github.com/user/repo1
[John's MacBook Pro] https://github.com/user/repo2
Opened 2 tabs.
```

## How It Works

Safari stores iCloud Tabs information in a SQLite database located at
`~/Library/Safari/CloudTabs.db`. This tool:

1. Connects to the CloudTabs.db SQLite database
2. Queries for tabs and associated device information
3. Filters results based on your criteria
4. Opens the URLs in your preferred browser with configurable delays

## Troubleshooting

### Database not found

If you see "ERROR: database not found", ensure:

- Safari is installed and has been run at least once
- iCloud Tabs is enabled in Safari preferences
- You're running on macOS

### No devices found

If no devices appear when using `--list-devices`:

- Check that iCloud Tabs is enabled in Safari
- Ensure you're signed into iCloud
- Try opening Safari and waiting for sync

### Browser not found

If you see "Warning: browser 'name' not found":

- The specified browser isn't installed or not in PATH
- The tool will fall back to the system default browser

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the Anti-capitalist Software License - see the LICENSE file for
details.

## Changelog

### 0.1.0

- Initial release
- Basic tab listing and opening functionality
- Support for multiple browsers
- Device and URL filtering
- Configurable delays and limits

## Development

To run the script from a cloned repository:

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd tabs
   ```

2Alternatively, you can use `uv run` (if you have uv installed):

   ```bash
   uv run cli.py --help
   uv run cli.py --list-devices
   uv run cli.py --print
   ```

All the same command-line options are available when running from the cloned
repository.
