import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

def main():
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1280,1600")

    # Initialize the driver
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        print("Loading application with autoplay...")
        driver.get("http://127.0.0.1:5000/?autoplay=true")
        
        # Wait for autoplay simulation to run and update UI
        print("Waiting for simulation to run...")
        time.sleep(5)
        
        # Disable smooth scroll to avoid transition delays in screenshot capture
        driver.execute_script("document.documentElement.style.scrollBehavior = 'auto';")
        
        # Scroll to top to ensure accurate coordinates for top-level panels
        print("Scrolling to top...")
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(1)
        
        # 1. Item Catalog Panel Screenshot
        items_panel = driver.find_element(By.CSS_SELECTOR, ".app-grid > .panel:nth-of-type(1)")
        items_path = os.path.join("app", "static", "screenshot_items.png")
        items_panel.screenshot(items_path)
        print(f"Items catalog screenshot saved to {items_path}")
        
        # 2. Simulation Configuration Panel Screenshot
        config_panel = driver.find_element(By.CSS_SELECTOR, ".app-grid > .panel:nth-of-type(2)")
        config_path = os.path.join("app", "static", "screenshot_config.png")
        config_panel.screenshot(config_path)
        print(f"Simulation config screenshot saved to {config_path}")
        
        # Scroll to results panel
        print("Scrolling to results...")
        results_panel = driver.find_element(By.ID, "results-panel")
        driver.execute_script("arguments[0].scrollIntoView();", results_panel)
        time.sleep(1)
        
        # 3. Results Panel Screenshot
        results_path = os.path.join("app", "static", "screenshot_results.png")
        results_panel.screenshot(results_path)
        print(f"Results panel screenshot saved to {results_path}")
        
        # 4. Full Page Screenshot
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(1)
        full_path = os.path.join("app", "static", "ui_screenshot.png")
        driver.save_screenshot(full_path)
        print(f"Full page screenshot saved to {full_path}")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    main()
