import requests
from bs4 import BeautifulSoup
import json
import re

# Headers to mimic a browser request
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

def fetch_upgrade_paths(tower_url):
    """Fetch and parse upgrade paths for a given tower URL."""
    print(f"Fetching {tower_url}...")
    
    try:
        # Fetch the page
        response = requests.get(tower_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        
        # Parse the HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Save the HTML for inspection
        with open('debug_page.html', 'w', encoding='utf-8') as f:
            f.write(response.text)
        print("Saved page content to debug_page.html")
        
        # Find the upgrades section
        upgrades_heading = None
        for h in soup.find_all(['h2', 'h3']):
            if 'upgrades' in h.get_text().lower():
                upgrades_heading = h
                print("Found upgrades heading:", h.get_text(strip=True))
                break
        
        if not upgrades_heading:
            print("Could not find upgrades heading")
            return {}
        
        # Find all path sections
        paths = {}
        current_path = None
        
        # Look for all h3/h4 elements that might be path headers
        for elem in upgrades_heading.find_all_next(['h3', 'h4']):
            # Stop if we hit the next major section
            if elem.name == 'h2':
                break
                
            # Check if this is a path header
            if 'path' in elem.get_text().lower():
                current_path = elem.get_text(strip=True).replace('[edit]', '')
                paths[current_path] = []
                print(f"\nFound path: {current_path}")
                
                # Find the next ul element which should contain the upgrades
                ul = elem.find_next('ul')
                if ul:
                    for li in ul.find_all('li', recursive=False):
                        # Extract upgrade details
                        link = li.find('a')
                        if link:
                            upgrade_name = link.get_text(strip=True)
                            upgrade_url = link.get('href', '')
                            if upgrade_url.startswith('/'):
                                upgrade_url = f"https://bloons.fandom.com{upgrade_url}"
                            
                            # Extract level number if available
                            level = '?'
                            level_match = re.search(r'^(\d+)[\s:-]', li.get_text())
                            if level_match:
                                level = level_match.group(1)
                            
                            # Extract cost if available
                            cost = ''
                            cost_match = re.search(r'\$([\d,]+)', li.get_text())
                            if cost_match:
                                cost = f"${cost_match.group(1)}"
                            
                            # Get description (everything after the first colon or dash)
                            description = li.get_text(separator=' ', strip=True)
                            if ':' in description:
                                description = description.split(':', 1)[1].strip()
                            elif '-' in description:
                                description = description.split('-', 1)[1].strip()
                            
                            upgrade_data = {
                                'level': level,
                                'name': upgrade_name,
                                'url': upgrade_url,
                                'cost': cost,
                                'description': description
                            }
                            paths[current_path].append(upgrade_data)
                            
                            print(f"  Level {level}: {upgrade_name}")
                            print(f"    Cost: {cost}")
                            print(f"    Description: {description}")
                            print(f"    URL: {upgrade_url}")
        
        return paths
        
    except Exception as e:
        print(f"Error: {e}")
        return {}

if __name__ == "__main__":
    # Test with Dart Monkey
    tower_url = "https://bloons.fandom.com/wiki/Dart_Monkey_(BTD6)"
    print(f"=== Testing Upgrade Path Extraction for {tower_url} ===\n")
    
    upgrade_paths = fetch_upgrade_paths(tower_url)
    
    # Save the results
    with open('upgrade_paths.json', 'w', encoding='utf-8') as f:
        json.dump(upgrade_paths, f, indent=2, ensure_ascii=False)
    
    print("\nTest complete. Results saved to upgrade_paths.json")
