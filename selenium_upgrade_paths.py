from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import time
import json
import re

# Configure Chrome options
chrome_options = Options()
chrome_options.add_argument('--headless')  # Run in headless mode
chrome_options.add_argument('--no-sandbox')
chrome_options.add_argument('--disable-dev-shm-usage')

# Initialize the Chrome driver
driver = webdriver.Chrome(options=chrome_options)

# URL to scrape
url = "https://bloons.fandom.com/wiki/Dart_Monkey_(BTD6)"

try:
    print(f"Fetching {url}...")
    driver.get(url)
    
    # Wait for the page to load
    time.sleep(5)  # Adjust this delay as needed
    
    # Get the page source after JavaScript has executed
    page_source = driver.page_source
    
    # Save the rendered HTML for inspection
    with open('rendered_page.html', 'w', encoding='utf-8') as f:
        f.write(page_source)
    print("Saved rendered page to rendered_page.html")
    
    # Parse the rendered HTML
    soup = BeautifulSoup(page_source, 'html.parser')
    
    # Find the upgrades section
    upgrades_heading = None
    for h in soup.find_all(['h2', 'h3']):
        if 'upgrades' in h.get_text().lower():
            upgrades_heading = h
            print("\nFound upgrades section:", h.get_text(strip=True))
            break
    
    if not upgrades_heading:
        print("Could not find upgrades section")
    else:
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
                            if upgrade_url and upgrade_url.startswith('/'):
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
        
        # Save the results
        with open('upgrade_paths.json', 'w', encoding='utf-8') as f:
            json.dump(paths, f, indent=2, ensure_ascii=False)
        print("\nResults saved to upgrade_paths.json")

except Exception as e:
    print(f"An error occurred: {e}")
    import traceback
    traceback.print_exc()

finally:
    # Close the browser
    driver.quit()
    print("\nBrowser closed.")