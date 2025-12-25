import os
import time
import json
import logging # <--- พระเอกของเรา
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.edge.options import Options as EdgeOptions 
from selenium.webdriver.edge.service import Service as EdgeService
from datetime import datetime
import requests

# ================= ⚙️ Setup Zone =================
# ตั้งค่าระบบ Log: ให้เขียนลงไฟล์ และโชว์หน้าจอด้วย
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler("watchdog.log", encoding='utf-8'), # เขียนลงไฟล์
        logging.StreamHandler() # แสดงผลหน้าจอ
    ]
)

load_dotenv()
DISCORD_URL = os.getenv("WEBHOOK_URL")

# ⚠️ Path ของ Edge Profile (แก้ให้ตรงกับเครื่อง VM หรือเครื่องที่รัน)
EDGE_USER_DATA = r"C:\Users\IT\AppData\Local\Microsoft\Edge\User Data"
EDGE_PROFILE = "Default" 

# ⚠️ Path ของ Driver
DRIVER_PATH = r"D:\DevOps\automation-mastery\01-hello-world\msedgedriver.exe"

# =================================================

def load_config():
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        config_path = os.path.join(script_dir, 'config.json')
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"❌ อ่าน Config ไม่ได้: {e}")
        return None

def send_discord_alert(title, message, color):
    if not DISCORD_URL: return
    data = {
        "username": "Watchdog Log",
        "embeds": [{
            "title": title, "description": message, "color": color,
            "timestamp": datetime.now().isoformat()
        }]
    }
    try:
        requests.post(DISCORD_URL, json=data)
    except Exception as e:
        logging.error(f"Failed to send Discord: {e}")

def run_watchdog():
    logging.info("🚀 Starting Watchdog Sequence...")
    
    config = load_config()
    if not config:
        return

    options = EdgeOptions()
    options.add_argument(f"user-data-dir={EDGE_USER_DATA}")
    options.add_argument(f"profile-directory={EDGE_PROFILE}")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--remote-debugging-port=9222")

    driver = None
    try:
        service = EdgeService(executable_path=DRIVER_PATH)
        driver = webdriver.Edge(service=service, options=options)
        
        # วนลูปตรวจสอบทีละเว็บ
        for site in config.get('websites', []):
            name = site['name']
            url = site['url']
            keywords = site.get('keywords', [])
            
            logging.info(f"🔍 Checking: {name} ({url})")
            
            try:
                driver.get(url)
                time.sleep(5) 
                
                page_title = driver.title
                page_source = driver.page_source
                
                # Manual Bypass Logic (เผื่อเจอ Cloudflare)
                if "Just a moment" in page_title or "Cloudflare" in page_title:
                    logging.warning(f"🛡️ Cloudflare Detected on {name}!")
                    # (ใส่ Logic แจ้งเตือน หรือรอคนมาช่วยกดตรงนี้ได้)

                is_online = False
                found_word = ""
                
                for word in keywords:
                    if word in page_title or word in page_source:
                        is_online = True
                        found_word = word
                        break
                
                if is_online:
                    logging.info(f"✅ ONLINE: Found keyword '{found_word}'")
                elif "Sign in" in page_title or "Login" in page_title:
                    logging.warning(f"⚠️ Login Required for {name}")
                    send_discord_alert(f"⚠️ Login Required: {name}", "Session หลุด", 16776960)
                else:
                    logging.error(f"🔴 OFFLINE: {name} - Title: {page_title}")
                    send_discord_alert(f"🔥 Site Down: {name}", f"Title: {page_title}", 15158332)
                    
            except Exception as e:
                logging.error(f"💀 Error checking {name}: {e}")
                send_discord_alert(f"💀 Check Error: {name}", str(e), 15158332)

    except Exception as e:
        logging.critical(f"💀 Browser Critical Error: {e}")
    
    finally:
        logging.info("💤 Finished checks. Closing...")
        time.sleep(2)
        if driver:
            try:
                driver.quit()
            except: pass

if __name__ == "__main__":
    run_watchdog()