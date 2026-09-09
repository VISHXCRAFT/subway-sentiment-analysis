from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import time

options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
options.add_argument("--lang=en-US")
options.add_argument("--disable-notifications")

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)

driver.get("https://maps.google.com/maps?cid=7973256900182525655&hl=en")
time.sleep(3)

for sel in [
    "button[aria-label='Accept all']",
    "button[aria-label='Alle akzeptieren']",
    "button.tHlp8d"
]:
    try:
        driver.find_element(By.CSS_SELECTOR, sel).click()
        time.sleep(2)
        break
    except NoSuchElementException:
        pass

tabs = driver.find_elements(By.CSS_SELECTOR, "button[role='tab']")
for t in tabs:
    label = (t.get_attribute("aria-label") or "").lower()
    if "review" in label or "rezens" in label:
        driver.execute_script("arguments[0].click();", t)
        print("Clicked tab:", t.get_attribute("aria-label"))
        time.sleep(3)
        break

panels = driver.find_elements(By.CSS_SELECTOR, "div.m6QErb")
print(f"\nFound {len(panels)} divs with class m6QErb:")
for i, p in enumerate(panels):
    classes = p.get_attribute("class")
    scroll_h = driver.execute_script("return arguments[0].scrollHeight", p)
    client_h = driver.execute_script("return arguments[0].clientHeight", p)
    overflow = driver.execute_script(
        "return window.getComputedStyle(arguments[0]).overflow +' '+ window.getComputedStyle(arguments[0]).overflowY", p
    )
    print(f"  Panel {i}: scrollH={scroll_h} clientH={client_h} overflow={overflow}")
    print(f"    classes: {classes[:100]}")

print("\nNow scrolling panel with highest scrollHeight...")
best_panel = max(
    panels,
    key=lambda p: driver.execute_script("return arguments[0].scrollHeight", p)
)
print("Best panel classes:", best_panel.get_attribute("class"))

for i in range(5):
    driver.execute_script(
        "arguments[0].scrollTop = arguments[0].scrollHeight", best_panel
    )
    time.sleep(2)
    cards = driver.find_elements(By.CSS_SELECTOR, "div.jftiEf")
    print(f"  Scroll {i+1} — reviews visible: {len(cards)}")

driver.quit()