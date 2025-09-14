#!/usr/bin/env python3
"""
Supreme Court of India Judgment Downloader - Production Version
- Downloads judgments with duplicate tracking via JSON
- Exports to CSV with all required fields
- Handles math captchas offline
- Maintains session history
"""

import os
import json
import time
import logging
import hashlib
import requests
import csv
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from io import BytesIO

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

from PIL import Image
from bs4 import BeautifulSoup
from captcha_solver_math import MathCaptchaSolver

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SCIJudgmentDownloader:
    """Production version with JSON tracking and CSV export"""
    
    def __init__(self, download_dir: str = "judgments", 
                 json_file: str = "downloaded_judgments.json",
                 csv_file: str = "judgments.csv"):
        self.base_url = "https://www.sci.gov.in/judgements-judgement-date/"
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(exist_ok=True)
        self.json_file = Path(json_file)
        self.csv_file = Path(csv_file)
        self.driver = None
        self.captcha_solver = MathCaptchaSolver()
        self.downloaded_data = self.load_json_data()
        self.session_downloads = []
        
        # Setup Chrome driver
        self.setup_driver()
        
    def load_json_data(self) -> Dict:
        """Load existing download data from JSON"""
        if self.json_file.exists():
            with open(self.json_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
        
    def save_json_data(self):
        """Save download data to JSON with session markers"""
        with open(self.json_file, 'w', encoding='utf-8') as f:
            json.dump(self.downloaded_data, f, indent=2, ensure_ascii=False)
            
    def setup_driver(self):
        """Setup Chrome driver with appropriate options"""
        chrome_options = Options()
        
        prefs = {
            "download.default_directory": str(self.download_dir.absolute()),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
            "plugins.always_open_pdf_externally": True
        }
        chrome_options.add_experimental_option("prefs", prefs)
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--window-size=1920,1080")
        
        # Optional: Run headless after testing
        # chrome_options.add_argument("--headless")
        
        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            logger.info("Chrome driver initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Chrome driver: {e}")
            raise
            
    def get_captcha_image(self) -> Optional[Image.Image]:
        """Extract captcha image from the page"""
        try:
            captcha_element = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "siwp_captcha_image_0"))
            )
            
            captcha_src = captcha_element.get_attribute("src")
            logger.info(f"Found captcha at: {captcha_src}")
            
            response = requests.get(captcha_src)
            image = Image.open(BytesIO(response.content))
            
            image.save("last_captcha.png")
            return image
                
        except Exception as e:
            logger.error(f"Failed to get captcha image: {e}")
            return None
            
    def solve_and_submit_captcha(self, max_attempts: int = 3) -> bool:
        """Solve and submit captcha using offline ML models"""
        for attempt in range(max_attempts):
            try:
                logger.info(f"Captcha solving attempt {attempt + 1}/{max_attempts}")
                
                captcha_image = self.get_captcha_image()
                if not captcha_image:
                    logger.error("Could not get captcha image")
                    try:
                        refresh_btn = self.driver.find_element(By.CLASS_NAME, "captcha-refresh-btn")
                        refresh_btn.click()
                        time.sleep(2)
                    except:
                        pass
                    continue
                    
                captcha_text = self.captcha_solver.solve(captcha_image)
                if not captcha_text:
                    logger.error("Could not solve captcha")
                    try:
                        refresh_btn = self.driver.find_element(By.CLASS_NAME, "captcha-refresh-btn")
                        refresh_btn.click()
                        time.sleep(2)
                    except:
                        pass
                    continue
                    
                logger.info(f"Captcha solution: {captcha_text}")
                
                captcha_input = self.driver.find_element(By.ID, "siwp_captcha_value_0")
                captcha_input.clear()
                captcha_input.send_keys(captcha_text)
                
                return True
                
            except Exception as e:
                logger.error(f"Error in captcha solving: {e}")
                
        return False
    
    def enter_date_properly(self, input_element, date_str: str):
        """Enter date character by character to avoid double dashes"""
        input_element.clear()
        time.sleep(0.5)
        
        # Click on the input to focus it
        input_element.click()
        time.sleep(0.2)
        
        # Clear using keyboard shortcut
        input_element.send_keys(Keys.CONTROL + "a")
        input_element.send_keys(Keys.DELETE)
        time.sleep(0.2)
        
        # Use JavaScript as primary method to avoid double dashes
        self.driver.execute_script(f"arguments[0].value = '{date_str}'", input_element)
        
        # Trigger change event
        self.driver.execute_script("""
            arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
            arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
        """, input_element)
        
        # Verify the entered value
        entered_value = input_element.get_attribute('value')
        if entered_value != date_str:
            logger.warning(f"Date entry mismatch. Expected: {date_str}, Got: {entered_value}")
            # Try typing character by character as fallback
            input_element.clear()
            for char in date_str:
                input_element.send_keys(char)
                time.sleep(0.05)
                
    def fill_search_form(self, from_date: str, to_date: str) -> bool:
        """Fill the search form with date range and captcha"""
        try:
            self.driver.get(self.base_url)
            time.sleep(3)
            
            # Fill from date
            from_date_input = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "from_date"))
            )
            self.enter_date_properly(from_date_input, from_date)
            logger.info(f"Entered from date: {from_date}")
            
            # Fill to date
            to_date_input = self.driver.find_element(By.ID, "to_date")
            self.enter_date_properly(to_date_input, to_date)
            logger.info(f"Entered to date: {to_date}")
            
            # Verify dates
            time.sleep(1)
            from_value = from_date_input.get_attribute('value')
            to_value = to_date_input.get_attribute('value')
            logger.info(f"Verification - From: {from_value}, To: {to_value}")
            
            # Solve and submit captcha
            if not self.solve_and_submit_captcha():
                logger.error("Failed to solve captcha after multiple attempts")
                return False
                
            # Submit form
            try:
                submit_button = self.driver.find_element(By.CSS_SELECTOR, "input[type='submit'][value='Search']")
                submit_button.click()
                logger.info("Form submitted")
            except:
                try:
                    submit_button = self.driver.find_element(By.CSS_SELECTOR, "input[name='submit']")
                    submit_button.click()
                    logger.info("Form submitted (alternative selector)")
                except Exception as e:
                    logger.error(f"Could not find submit button: {e}")
                    return False
            
            # Wait for results to load
            time.sleep(5)
            return True
            
        except Exception as e:
            logger.error(f"Error filling search form: {e}")
            return False
            
    def extract_judgment_data(self) -> List[Dict]:
        """Extract detailed judgment information from search results"""
        judgments = []
        
        try:
            time.sleep(3)
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Find the results table
            tables = soup.find_all('table')
            
            for table in tables:
                rows = table.find_all('tr')
                
                for idx, row in enumerate(rows):
                    try:
                        # Look for PDF links in the row
                        pdf_link = row.find('a', href=lambda x: x and '.pdf' in str(x).lower())
                        if not pdf_link:
                            continue
                            
                        pdf_url = pdf_link['href']
                        if not pdf_url.startswith('http'):
                            pdf_url = f"https://api.sci.gov.in{pdf_url}"
                            
                        # Extract all cell texts
                        cells = row.find_all(['td', 'th'])
                        cell_texts = [cell.get_text(strip=True) for cell in cells]
                        
                        # Parse the judgment data based on column positions
                        judgment = {
                            'sr_no': str(len(judgments) + 1),
                            'case_details': '',
                            'honorable_justice': '',
                            'order_judgment_date': '',
                            'pdf_url': pdf_url,
                            'judgment_id': ''
                        }
                        
                        # Extract case details (usually contains case type, number, and parties)
                        for text in cell_texts:
                            if '/' in text and any(keyword in text.upper() for keyword in ['CRLA', 'CW', 'SAW', 'CRLAO', 'CW', 'HC']):
                                # This is likely the case details
                                judgment['case_details'] = text.replace('\n', ' ').strip()
                            elif 'JUSTICE' in text.upper() or 'HON' in text.upper():
                                # This is likely the judge name
                                judgment['honorable_justice'] = text.replace('HON\'BLE', '').replace('JUSTICE', '').strip()
                            elif '-' in text and len(text) <= 11:  # Date format check
                                try:
                                    # Verify it's a date
                                    datetime.strptime(text, '%d-%b-%Y')
                                    judgment['order_judgment_date'] = text
                                except:
                                    pass
                                    
                        # Generate judgment ID from URL
                        judgment['judgment_id'] = hashlib.md5(pdf_url.encode()).hexdigest()
                        
                        judgments.append(judgment)
                        
                    except Exception as e:
                        logger.error(f"Error extracting row {idx}: {e}")
                        continue
                        
            logger.info(f"Extracted {len(judgments)} judgments")
            return judgments
            
        except Exception as e:
            logger.error(f"Error extracting judgment data: {e}")
            return judgments
            
    def download_judgment(self, judgment: Dict) -> bool:
        """Download a single judgment PDF if not already downloaded"""
        judgment_id = judgment['judgment_id']
        
        # Check if already downloaded
        if judgment_id in self.downloaded_data:
            logger.info(f"Already downloaded: {judgment['case_details']}")
            return False
            
        try:
            # Download PDF
            response = requests.get(judgment['pdf_url'], timeout=30, verify=False)
            response.raise_for_status()
            
            # Generate filename from case details
            case_details = judgment['case_details'].replace('/', '_').replace(' ', '_').replace('\\', '_')
            case_details = ''.join(c for c in case_details if c.isalnum() or c in ['_', '-'])[:100]
            filename = f"{case_details}_{judgment_id[:8]}.pdf"
            
            # Save PDF
            pdf_path = self.download_dir / filename
            with open(pdf_path, 'wb') as f:
                f.write(response.content)
                
            # Update judgment data
            judgment['pdf_name'] = filename
            judgment['download_date'] = datetime.now().isoformat()
            
            # Save to tracking data
            self.downloaded_data[judgment_id] = judgment
            self.session_downloads.append(judgment)
            
            logger.info(f"Downloaded: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download {judgment['pdf_url']}: {e}")
            return False
            
    def export_to_csv(self):
        """Export all downloaded judgments to CSV"""
        # Prepare data for CSV
        csv_data = []
        for judgment_id, judgment in self.downloaded_data.items():
            csv_data.append([
                judgment.get('sr_no', ''),
                judgment.get('case_details', ''),
                judgment.get('honorable_justice', ''),
                judgment.get('order_judgment_date', ''),
                judgment.get('pdf_name', ''),
                judgment.get('download_date', ''),
                judgment_id
            ])
            
        # Write to CSV
        file_exists = self.csv_file.exists()
        
        with open(self.csv_file, 'a' if file_exists else 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write header if new file
            if not file_exists:
                writer.writerow([
                    'sl_no', 'case_details', 'honorable_justice', 
                    'order_judg.pdf_name', 'download_date', 'judgment_id'
                ])
            
            # Add session separator if appending
            if file_exists and self.session_downloads:
                writer.writerow([])  # Empty row as separator
                writer.writerow([f'# Session: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'])
                
            # Write session data
            for judgment in self.session_downloads:
                writer.writerow([
                    judgment.get('sr_no', ''),
                    judgment.get('case_details', ''),
                    judgment.get('honorable_justice', ''),
                    judgment.get('order_judgment_date', ''),
                    judgment.get('pdf_name', ''),
                    judgment.get('download_date', ''),
                    judgment.get('judgment_id', '')
                ])
                
        logger.info(f"Exported {len(self.session_downloads)} new judgments to {self.csv_file}")
        
    def download_date_range(self, from_date: str, to_date: str):
        """Download judgments for a date range"""
        logger.info(f"Downloading judgments from {from_date} to {to_date}")
        
        if not self.fill_search_form(from_date, to_date):
            logger.error("Failed to submit search form")
            return
            
        judgments = self.extract_judgment_data()
        
        if not judgments:
            logger.info("No judgments found for this date range")
            return
            
        # Download judgments
        new_downloads = 0
        skipped = 0
        
        for judgment in judgments:
            if self.download_judgment(judgment):
                new_downloads += 1
            else:
                skipped += 1
            time.sleep(1)  # Be polite to the server
            
        # Save JSON data with session comment
        if new_downloads > 0:
            # Add session marker to JSON
            session_key = f"_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            self.downloaded_data[session_key] = {
                "type": "session_marker",
                "date": datetime.now().isoformat(),
                "from_date": from_date,
                "to_date": to_date,
                "new_downloads": new_downloads,
                "skipped": skipped
            }
            self.save_json_data()
            
            # Export to CSV
            self.export_to_csv()
            
        logger.info(f"Session complete: {new_downloads} new downloads, {skipped} already existed")
        
    def download_last_n_days(self, days: int = 10):
        """Download judgments from last N days"""
        today = datetime.now()
        from_date = today - timedelta(days=days)
        
        from_date_str = from_date.strftime('%d-%m-%Y')
        to_date_str = today.strftime('%d-%m-%Y')
        
        self.download_date_range(from_date_str, to_date_str)
        
    def cleanup(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()
            logger.info("Driver closed")


def main():
    """Main execution"""
    downloader = None
    
    try:
        downloader = SCIJudgmentDownloader(
            download_dir="judgments",
            json_file="downloaded_judgments.json",
            csv_file="judgments.csv"
        )
        
        # Download last 10 days of judgments
        downloader.download_last_n_days(10)
        
        logger.info("=" * 50)
        logger.info("Download Complete!")
        logger.info(f"PDFs saved in: judgments/")
        logger.info(f"Tracking data: downloaded_judgments.json")
        logger.info(f"CSV export: judgments.csv")
        logger.info("=" * 50)
        
    except KeyboardInterrupt:
        logger.info("Download interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if downloader:
            downloader.cleanup()


if __name__ == "__main__":
    main()