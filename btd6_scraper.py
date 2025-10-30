import json
import os
import re
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Configure for BTD6
FANDOM_SITE = 'bloons'
FANDOM_URL = f'https://{FANDOM_SITE}.fandom.com'
JSON_FILE = f"projects/{FANDOM_SITE}_all_towers.json"

# Headers to mimic a browser request
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

class BTD6TowerScraper:
    """Specialized scraper for BTD6 tower data."""
    
    def __init__(self, output_file: str = JSON_FILE):
        self.output_file = output_file
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
    
    def _get_page_content(self, url: str, use_selenium: bool = False) -> Optional[BeautifulSoup]:
        """Fetch and parse a web page, optionally using Selenium for JavaScript rendering."""
        try:
            if use_selenium:
                # Set up Chrome in headless mode
                chrome_options = Options()
                chrome_options.add_argument('--headless')
                chrome_options.add_argument('--no-sandbox')
                chrome_options.add_argument('--disable-dev-shm-usage')
                
                driver = webdriver.Chrome(options=chrome_options)
                try:
                    print(f"  Fetching {url} with Selenium...")
                    driver.get(url)
                    # Wait for the page to load (adjust timeout as needed)
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CLASS_NAME, 'page-content'))
                    )
                    # Let JavaScript execute
                    time.sleep(2)
                    page_source = driver.page_source
                    return BeautifulSoup(page_source, 'html.parser')
                finally:
                    driver.quit()
            else:
                # First try with requests
                print(f"  Fetching {url}...")
                response = self.session.get(url, timeout=10)
                response.raise_for_status()
                return BeautifulSoup(response.content, 'html.parser')
                
        except Exception as e:
            print(f"  Error fetching {url}: {str(e)}")
            # If we haven't tried Selenium yet, try with Selenium
            if not use_selenium:
                return self._get_page_content(url, use_selenium=True)
            return None
    
    def _extract_infobox_data(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract data from the infobox on a tower's page."""
        data = {}
        
        # Try different possible selectors for the infobox
        infobox_selectors = [
            'table.article-table',  # Common Fandom infobox class
            'table.infobox',        # Another common infobox class
            'table.wikitable',     # Standard wikitable class
            'table.pi-horizontal-group',  # Another possible class
            'aside.portable-infobox'      # Newer Fandom infobox
        ]
        
        # Save the first 1000 characters of the page for debugging
        with open('debug_page.html', 'w', encoding='utf-8') as f:
            f.write(str(soup)[:1000])
        
        # Try each selector until we find a match
        for selector in infobox_selectors:
            infobox = soup.select_one(selector)
            if infobox:
                print(f"  Found infobox with selector: {selector}")
                break
        
        if not infobox:
            print("  Could not find any infobox on the page")
            return data
        
        # Extract rows from the infobox
        rows = infobox.find_all(['tr', 'div.pi-item'])
        
        for row in rows:
            # Try different ways to find header and value
            header = row.find(['th', 'h3', 'div.pi-data-label'])
            value = row.find(['td', 'div.pi-data-value'])
            
            if not header or not value:
                continue
                
            # Clean up the header and value text
            header_text = header.get_text(strip=True).lower().replace(' ', '_')
            value_text = value.get_text(separator=' ', strip=True)
            
            # Skip empty values
            if header_text and value_text:
                data[header_text] = value_text
        
        # If we still don't have data, try another approach
        if not data:
            print("  Trying alternative extraction method...")
            # Look for data attributes or other patterns
            for item in soup.select('[data-source]'):
                key = item.get('data-source', '').lower().replace(' ', '_')
                value = item.get_text(separator=' ', strip=True)
                if key and value:
                    data[key] = value
        
        return data
    
    def get_tower_data(self) -> Dict[str, Dict[str, Any]]:
        """Get detailed data for all towers in BTD6, organized by category."""
        # Define all tower categories and their respective towers
        tower_categories = {
            'Primary': {
                'Dart Monkey': 'Dart_Monkey_(BTD6)',
                'Boomerang Monkey': 'Boomerang_Monkey_(BTD6)',
                'Bomb Shooter': 'Bomb_Shooter_(BTD6)',
                'Tack Shooter': 'Tack_Shooter_(BTD6)',
                'Ice Monkey': 'Ice_Monkey_(BTD6)',
                'Glue Gunner': 'Glue_Gunner_(BTD6)'
            },
            'Military': {
                'Sniper Monkey': 'Sniper_Monkey_(BTD6)',
                'Monkey Sub': 'Monkey_Sub_(BTD6)',
                'Monkey Buccaneer': 'Monkey_Buccaneer_(BTD6)',
                'Monkey Ace': 'Monkey_Ace_(BTD6)',
                'Heli Pilot': 'Heli_Pilot_(BTD6)',
                'Mortar Monkey': 'Mortar_Monkey_(BTD6)',
                'Dartling Gunner': 'Dartling_Gunner_(BTD6)'
            },
            'Magic': {
                'Wizard Monkey': 'Wizard_Monkey_(BTD6)',
                'Super Monkey': 'Super_Monkey_(BTD6)',
                'Ninja Monkey': 'Ninja_Monkey_(BTD6)',
                'Alchemist': 'Alchemist_(BTD6)',
                'Druid': 'Druid_(BTD6)'
            },
            'Support': {
                'Banana Farm': 'Banana_Farm_(BTD6)',
                'Spike Factory': 'Spike_Factory_(BTD6)',
                'Monkey Village': 'Monkey_Village_(BTD6)',
                'Engineer Monkey': 'Engineer_Monkey_(BTD6)',
                'Beast Handler': 'Beast_Handler'
            }
        }
        
        all_tower_data = {}
        
        for category, towers in tower_categories.items():
            print(f"\n=== Scraping {category} Towers ===")
            print(f"Found {len(towers)} {category} towers: {', '.join(towers.keys())}")
            
            category_data = {}
            for name, path in towers.items():
                print(f"\nScraping {name}...")
                url = f"{FANDOM_URL}/wiki/{path}"
                
                # Get the page content
                soup = self._get_page_content(url)
                if not soup:
                    print(f"  Could not fetch page for {name}")
                    continue
                
                # Extract infobox data
                data = self._extract_infobox_data(soup)
                if data:
                    data['category'] = category  # Add category to the data
                    data['wiki_url'] = url       # Add wiki URL for reference
                    category_data[name] = data
                    print(f"  ✓ Found data for {name}")
                else:
                    print(f"  ✗ No infobox data found for {name}")
            
            all_tower_data[category] = category_data
            print(f"\nCompleted scraping {len(category_data)}/{len(towers)} {category} towers")
        
        return all_tower_data
        
        # Save the collected data
        if tower_data:
            self._save_tower_data(tower_data)
        
        return tower_data
    
    def _save_tower_data(self, data: Dict[str, Any]) -> None:
        """Save tower data to a JSON file."""
        # Ensure the projects directory exists
        os.makedirs(os.path.dirname(self.output_file) or '.', exist_ok=True)
        
        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"\nTower data saved to {os.path.abspath(self.output_file)}")


def main():
    print("=== BTD6 Tower Scraper ===\n")
    
    # Create and run the scraper
    scraper = BTD6TowerScraper()
    all_tower_data = scraper.get_tower_data()
    
    # Print summary
    print("\n=== Scraping Complete ===")
    total_towers = sum(len(towers) for towers in all_tower_data.values())
    print(f"Total towers processed: {total_towers}")
    
    # Print summary by category
    for category, towers in all_tower_data.items():
        print(f"- {category}: {len(towers)} towers")
    
    # Save the data
    if all_tower_data:
        os.makedirs(os.path.dirname(JSON_FILE) or '.', exist_ok=True)
        with open(JSON_FILE, 'w', encoding='utf-8') as f:
            json.dump(all_tower_data, f, indent=2, ensure_ascii=False)
        print(f"\nData saved to {os.path.abspath(JSON_FILE)}")


if __name__ == "__main__":
    main()
