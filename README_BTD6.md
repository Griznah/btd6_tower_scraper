# BTD6 Tower Data Scraper

This script scrapes tower data from the [Bloons TD 6 Wiki](https://bloons.fandom.com/wiki/Bloons_TD_6) for data analysis and reference.

## Features

- Fetches tower data from the BTD6 Fandom wiki
- Extracts detailed information from tower pages
- Saves data in structured JSON format
- Handles pagination and rate limiting

## Setup

### Prerequisites

1. Ensure you have Python 3.7+ installed
2. Install `uv` using [Homebrew](https://brew.sh/):

   ```bash
   brew install uv
   ```

### Create and Activate Virtual Environment

1. Create a new virtual environment:

   ```bash
   uv venv
   ```

2. Activate the virtual environment:

   - On macOS/Linux:

     ```bash
     source .venv/bin/activate
     ```

   - On Windows (PowerShell):

     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```

### Install Dependencies

Install the required dependencies from requirements.txt:

```bash
uv pip install -r requirements.txt
```

Or install them directly:

```bash
uv pip install requests pandas tqdm beautifulsoup4
```

## Usage

1. Run the scraper:

   ```bash
   python btd6_scraper.py
   ```

2. The script will:

   - Fetch all towers in the known categories
   - Extract their infobox data
   - Save the results to `projects/bloons_all_towers.json`

## Output Format

The output JSON file contains a dictionary where:

- Keys are tower names
- Values are dictionaries containing the tower's infobox data

Example:

```json
{
  "Dart Monkey (BTD6)": {
    "cost": "$200",
    "class": "Primary",
    "damage": "1",
    "pierce": "1",
    "attack_speed": "0.95s",
    "range": "32",
    "type": "Single Target"
  }
}
```

## Customization

You can modify the following variables in `btd6_scraper.py`:

- `CATEGORY`: Change to scrape different tower categories (e.g., 'Military_Towers', 'Magic_Towers')
- `JSON_FILE`: Change the output file path
- `FANDOM_SITE`: Change to scrape a different Fandom wiki

## Notes

- The script respects the wiki's robots.txt and includes delays between requests
- Some data may require additional parsing depending on your needs
- The wiki's structure may change over time, so the scraper might need updates

## License

This project is for educational purposes only. Please respect the BTD6 wiki's terms of use.
