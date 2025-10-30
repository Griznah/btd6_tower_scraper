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
JSON_FILE = f"projects/{FANDOM_SITE}_all_towers_final.json"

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
    
    def _get_page_content(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch and parse a web page using requests."""
        try:
            print(f"  Fetching {url}...")
            # Set a reasonable timeout and retry mechanism
            for attempt in range(3):
                try:
                    response = self.session.get(
                        url, 
                        timeout=15,
                        headers={
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                            'Accept-Language': 'en-US,en;q=0.5',
                        }
                    )
                    response.raise_for_status()
                    
                    # Check if we got a valid HTML response
                    if 'text/html' not in response.headers.get('content-type', ''):
                        raise ValueError(f"Unexpected content type: {response.headers.get('content-type')}")
                    
                    # Parse the HTML
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # Verify we have content
                    if not soup.find('div', id='content'):
                        raise ValueError("No content found in the page")
                        
                    return soup
                    
                except (requests.RequestException, ValueError) as e:
                    if attempt == 2:  # Last attempt
                        print(f"  Failed to fetch {url} after 3 attempts: {str(e)}")
                        return None
                    
                    # Wait before retrying
                    print(f"  Attempt {attempt + 1} failed, retrying...")
                    time.sleep(1)
                    
        except Exception as e:
            print(f"  Unexpected error fetching {url}: {str(e)}")
            return None
    
    def _extract_upgrade_paths(self, soup: BeautifulSoup) -> Dict[str, List[Dict[str, Any]]]:
        """
        Extract upgrade paths from the tower page.
        
        Args:
            soup: BeautifulSoup object of the tower page
            
        Returns:
            dict: Dictionary containing upgrade paths with their details
        """
        upgrade_paths = {}
        
        # Initialize paths with empty data
        for i in range(1, 4):
            path_name = f"Path {i}"
            upgrade_paths[path_name] = [{
                "name": f"Tier {j}",
                "costs": [0, 0, 0, 0],  # Easy, Medium, Hard, Impoppable
                "description": "",
                "effect": "",
                "icon": ""
            } for j in range(1, 6)]
        
        # Find the upgrades section
        upgrades_heading = None
        for h in soup.find_all(['h2', 'h3']):
            if 'upgrades' in h.get_text().lower():
                upgrades_heading = h
                break
        
        if not upgrades_heading:
            print("Could not find upgrades heading")
            return upgrade_paths
        
        print(f"Found upgrades heading")
        
        # Process each path section
        for path_num in range(1, 4):
            path_name = f"Path {path_num}"
            print(f"\nProcessing {path_name}")
            
            # Find the path heading
            path_heading = None
            for h in soup.find_all(['h3', 'h4']):
                if f'path {path_num}' in h.get_text().lower():
                    path_heading = h
                    break
            
            if not path_heading:
                print(f"  Could not find {path_name} heading")
                continue
            
            # Find all upgrade tables after this heading
            current = path_heading
            tier = 1  # Tiers start at 1
            
            while current and tier <= 5:  # Max 5 tiers per path
                current = current.find_next('table')
                if not current:
                    break
                    
                # Skip if this is not an upgrade table (check for specific class or structure)
                if 'bloons-upgradebox' not in str(current):
                    continue
                
                print(f"  Found upgrade table for {path_name} Tier {tier}")
                
                # Extract upgrade name - look for links with visible text
                name = ""
                
                # First try to find a link with visible text in the header
                header = current.find('th', class_='bloons-upgradebox-header')
                if header:
                    # Find all <a> tags and get the first one with visible text
                    for a in header.find_all('a'):
                        if a.text.strip():
                            name = a.text.strip()
                            break
                
                # If not found in header, try the entire table
                if not name:
                    for a in current.find_all('a'):
                        if a.text.strip() and not a.find('img'):  # Skip links that only contain images
                            name = a.text.strip()
                            break
                
                # If still not found, try to extract from image alt text
                if not name:
                    img = current.find('img')
                    if img and 'alt' in img.attrs:
                        name = img['alt'].replace('UpgradeIcon', '').replace('Upgrade', '').strip()
                
                # Clean up the name (remove any extra whitespace or newlines)
                if name:
                    name = ' '.join(name.split())  # Normalize whitespace
                    upgrade_paths[path_name][tier-1]["name"] = name
                    print(f"    Name: {name}")
                else:
                    print(f"    Warning: Could not extract name for {path_name} Tier {tier}")
                
                # Extract costs
                cost_text = current.get_text()
                cost_matches = re.findall(r'\$(\d[\d,]*)', cost_text)
                if cost_matches and len(cost_matches) >= 4:  # Should have 4 costs (E/M/H/I)
                    costs = [int(c.replace(',', '')) for c in cost_matches[:4]]
                    upgrade_paths[path_name][tier-1]["costs"] = costs
                    print(f"    Costs: {costs}")
                
                # Extract description and effect
                desc_elem = current.find('td', class_='bloons-upgradebox-body')
                if desc_elem:
                    # Split description and effect
                    full_text = desc_elem.get_text('\n', strip=True)
                    
                    # Handle both 'Effect:' and 'effect:' variations
                    effect_split = re.split(r'(?i)effect[\s:]*', full_text, maxsplit=1)
                    
                    if effect_split:
                        description = effect_split[0].replace('Description:', '').strip()
                        upgrade_paths[path_name][tier-1]["description"] = description
                        print(f"    Description: {description[:50]}...")
                        
                        if len(effect_split) > 1:
                            effect = effect_split[1].strip()
                            upgrade_paths[path_name][tier-1]["effect"] = effect
                            print(f"    Effect: {effect[:50]}...")
                
                # Extract icon
                icon = current.find('img')
                if icon and 'data-src' in icon.attrs:
                    icon_url = icon['data-src']
                    if icon_url.startswith('//'):
                        icon_url = 'https:' + icon_url
                    upgrade_paths[path_name][tier-1]["icon"] = icon_url
                    print(f"    Icon: {icon_url}")
                
                tier += 1
        
        # Clean up any empty paths - only remove if no upgrades were found at all
        for path in list(upgrade_paths.keys()):
            # Consider a path valid if it has any non-empty upgrades
            has_valid_upgrades = False
            for upgrade in upgrade_paths[path]:
                if upgrade.get('description') or upgrade.get('effect') or upgrade.get('costs', [0,0,0,0]) != [0,0,0,0]:
                    has_valid_upgrades = True
                    break
            
            if not has_valid_upgrades:
                upgrade_paths[path] = []
        
        return upgrade_paths
    
    def _extract_upgrade_from_table(self, row: Tag) -> Optional[Dict[str, Any]]:
        """
        Extract upgrade information from a single upgrade table row.
        
        Args:
            row: BeautifulSoup Tag representing a table row
            
        Returns:
            Optional[Dict[str, Any]]: Dictionary containing upgrade details or None if extraction fails
        """
        try:
            # This method is kept for backward compatibility but is no longer used
            # as we now handle upgrades in _extract_upgrade_paths
            return None
        except Exception as e:
            print(f"Error in _extract_upgrade_from_table: {e}")
            import traceback
            traceback.print_exc()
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
        #with open('debug_page.html', 'w', encoding='utf-8') as f:
        #    f.write(str(soup)[:1000])
        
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
        
        # Extract upgrade paths
        print("  Extracting upgrade paths...")
        upgrade_paths = self._extract_upgrade_paths(soup)
        if upgrade_paths:
            data['upgrade_paths'] = upgrade_paths
        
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


def test_upgrade_extraction():
    """
    Test the upgrade path extraction logic.
    
    This function tests the _extract_upgrade_paths method by:
    1. Creating a BTD6TowerScraper instance
    2. Fetching the Dart Monkey page
    3. Extracting upgrade paths
    4. Displaying the results in a readable format
    5. Saving the results to a JSON file
    """
    print("=== Testing Upgrade Path Extraction ===\n")
    
    try:
        # Initialize the scraper
        scraper = BTD6TowerScraper()
        
        # Test with Dart Monkey page
        test_url = "https://bloons.fandom.com/wiki/Dart_Monkey_(BTD6)"
        print(f"Fetching {test_url}...")
        
        # Get the page content using the scraper's method to handle potential redirects
        soup = scraper._get_page_content(test_url)
        if not soup:
            print("Failed to fetch the page content.")
            return
            
        # Extract upgrade paths
        print("\nExtracting upgrade paths...")
        upgrade_paths = scraper._extract_upgrade_paths(soup)
        
        # Print results
        if not upgrade_paths:
            print("No upgrade paths found!")
            return
        
        print(f"\nFound {len(upgrade_paths)} upgrade paths:")
        for path_name, upgrades in upgrade_paths.items():
            print(f"\n{path_name} (Tiers: {len(upgrades)}):")
            print("-" * 50)
            
            for i, upgrade in enumerate(upgrades, 1):
                if not upgrade.get('name') or upgrade['name'] == f"Tier {i}":
                    continue
                    
                print(f"\nTier {i}: {upgrade['name']}")
                print("-" * 30)
                
                # Print costs for each difficulty
                if upgrade.get('costs'):
                    print("\nCosts:")
                    difficulties = ['Easy', 'Medium', 'Hard', 'Impoppable']
                    for diff, cost in zip(difficulties, upgrade['costs']):
                        if cost > 0:  # Only show non-zero costs
                            print(f"  {diff}: ${cost:,}")
                
                # Print description if available
                if upgrade.get('description'):
                    print(f"\n{upgrade['description']}")
                
                # Print effect if available
                if upgrade.get('effect'):
                    print(f"\nEffect: {upgrade['effect']}")
                
                print("")
        
        # Save results to a file for inspection
        output_file = 'upgrade_paths_test.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(upgrade_paths, f, indent=2, ensure_ascii=False)
            
        print(f"\nFull upgrade paths saved to {os.path.abspath(output_file)}")
        
    except Exception as e:
        print(f"\nAn error occurred during upgrade extraction: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Test upgrade extraction
    #test_upgrade_extraction()
    main()