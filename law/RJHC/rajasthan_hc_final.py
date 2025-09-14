"""
Final Working Rajasthan High Court Judgment Scraper
Handles JavaScript-based downloads using onclick events
"""

import os
import json
import time
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import logging
from pathlib import Path
from bs4 import BeautifulSoup
import glob
import shutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class FinalRajasthanHCScraper:
    """Final working scraper that handles JavaScript downloads"""
    
    BASE_URL = "https://hcraj.nic.in/cishcraj-jdp/JudgementFilters/"
    
    def __init__(self, download_dir: str = "judgments"):
        self.download_dir = Path(download_dir).absolute()
        self.download_dir.mkdir(exist_ok=True)
        self.db_file = "downloaded_records.json"
        self.downloaded_records = self.load_database()
        self.driver = None
        # Track downloads folder
        self.default_download_dir = Path.home() / "Downloads"
        
    def load_database(self) -> Dict:
        """Load the database of downloaded records"""
        if os.path.exists(self.db_file):
            try:
                with open(self.db_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def save_database(self):
        """Save the database of downloaded records"""
        with open(self.db_file, 'w', encoding='utf-8') as f:
            json.dump(self.downloaded_records, f, indent=2, default=str, ensure_ascii=False)
    
    def setup_driver(self):
        """Setup Chrome WebDriver with download preferences"""
        chrome_options = Options()
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        
        # Set download directory
        prefs = {
            "download.default_directory": str(self.download_dir),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "plugins.always_open_pdf_externally": True,
            "safebrowsing.enabled": True
        }
        chrome_options.add_experimental_option("prefs", prefs)
        
        self.driver = webdriver.Chrome(options=chrome_options)
        
        # Enable downloads in headless mode
        self.driver.execute_cdp_cmd("Page.setDownloadBehavior", {
            "behavior": "allow",
            "downloadPath": str(self.download_dir)
        })
        
        logger.info("Chrome WebDriver initialized")
    
    def wait_for_download(self, timeout=30):
        """Wait for a download to complete"""
        seconds = 0
        dl_wait = True
        while dl_wait and seconds < timeout:
            time.sleep(1)
            dl_wait = False
            # Check Chrome downloads
            for fname in os.listdir(self.download_dir):
                if fname.endswith('.crdownload') or fname.endswith('.tmp'):
                    dl_wait = True
            # Also check default Downloads folder
            for fname in os.listdir(self.default_download_dir):
                if fname.endswith('.crdownload') or fname.endswith('.tmp'):
                    dl_wait = True
            seconds += 1
        return seconds < timeout
    
    def extract_judgments_from_table(self) -> List[Dict]:
        """Extract judgment data from the results table"""
        judgments = []
        
        try:
            # Wait for table to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "sample_1"))
            )
            time.sleep(2)
            
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Find the specific table with ID sample_1
            table = soup.find('table', {'id': 'sample_1'})
            
            if not table:
                logger.error("Results table not found")
                return judgments
            
            # Find all rows in tbody
            tbody = table.find('tbody')
            if not tbody:
                rows = table.find_all('tr')[1:]  # Skip header
            else:
                rows = tbody.find_all('tr')
            
            logger.info(f"Found {len(rows)} rows in table")
            
            for row in rows:
                cells = row.find_all('td')
                
                if len(cells) >= 5:  # Should have 5 columns
                    # Extract data
                    sr_no = cells[0].get_text(strip=True)
                    case_details = cells[1].get_text(strip=True).replace('\t', '').replace('\n', ' ')
                    justice = cells[2].get_text(strip=True).replace('\n', ', ')
                    date = cells[3].get_text(strip=True)
                    
                    # Extract download button info
                    action_cell = cells[4]
                    buttons = action_cell.find_all('button')
                    
                    download_info = {}
                    for button in buttons:
                        onclick = button.get('onclick', '')
                        if "DownloadOrdJud(this,'D')" in onclick:
                            # This is the download button
                            download_info = {
                                'caseno': button.get('data-caseno', ''),
                                'cyear': button.get('data-cyear', ''),
                                'orderno': button.get('data-orderno', ''),
                                'ftype': button.get('data-ftype', 'PDF'),
                                'has_download': True
                            }
                            break
                    
                    if not download_info:
                        download_info = {'has_download': False}
                    
                    judgment = {
                        'sr_no': sr_no,
                        'case_details': case_details,
                        'honorable_justice': justice,
                        'order_judgment_date': date,
                        'download_info': download_info
                    }
                    
                    # Generate unique ID
                    id_string = f"{case_details}_{date}_{justice}"
                    judgment['id'] = hashlib.md5(id_string.encode()).hexdigest()
                    
                    judgments.append(judgment)
                    logger.debug(f"Extracted: {sr_no}. {case_details[:50]}...")
            
        except Exception as e:
            logger.error(f"Error extracting judgments: {e}")
            import traceback
            logger.error(traceback.format_exc())
        
        return judgments
    
    def click_download_button(self, sr_no: str) -> bool:
        """Click the download button for a specific row"""
        try:
            # Find the row with this sr_no
            row_xpath = f"//td[text()='{sr_no}']/parent::tr"
            row = self.driver.find_element(By.XPATH, row_xpath)
            
            # Find download button in this row
            download_button = row.find_element(By.XPATH, ".//button[contains(@onclick, \"DownloadOrdJud(this,'D')\")]")
            
            # Scroll to element
            self.driver.execute_script("arguments[0].scrollIntoView(true);", download_button)
            time.sleep(0.5)
            
            # Get current PDF count in directories
            before_pdfs = set(glob.glob(str(self.download_dir / "*.pdf")))
            before_pdfs.update(glob.glob(str(self.default_download_dir / "*.pdf")))
            
            # Click the download button
            download_button.click()
            logger.info(f"Clicked download button for row {sr_no}")
            
            # Wait for download to start and complete
            time.sleep(2)
            self.wait_for_download()
            
            # Check for new PDF files
            after_pdfs = set(glob.glob(str(self.download_dir / "*.pdf")))
            after_pdfs.update(glob.glob(str(self.default_download_dir / "*.pdf")))
            
            new_pdfs = after_pdfs - before_pdfs
            
            if new_pdfs:
                logger.info(f"Download successful for row {sr_no}")
                return True
            else:
                logger.warning(f"No new PDF found for row {sr_no}")
                return False
            
        except Exception as e:
            logger.error(f"Error clicking download for row {sr_no}: {e}")
            return False
    
    def move_downloaded_pdf(self, judgment: Dict) -> Optional[str]:
        """Move the most recently downloaded PDF to our directory with proper name"""
        try:
            # Generate target filename
            safe_case = "".join(c for c in judgment['case_details'] 
                              if c.isalnum() or c in ' -_')[:80]
            safe_case = safe_case.replace(' ', '_')
            pdf_filename = f"{safe_case}_{judgment['id'][:8]}.pdf"
            target_path = self.download_dir / pdf_filename
            
            # Look for PDFs in both download directories
            pdf_files = []
            
            # Check our download directory
            pdf_files.extend(glob.glob(str(self.download_dir / "*.pdf")))
            
            # Check default Downloads folder
            pdf_files.extend(glob.glob(str(self.default_download_dir / "*.pdf")))
            
            if not pdf_files:
                logger.warning("No PDF files found")
                return None
            
            # Get the most recent PDF file
            latest_pdf = max(pdf_files, key=os.path.getmtime)
            
            # Check if it was downloaded in last 60 seconds
            if time.time() - os.path.getmtime(latest_pdf) < 60:
                # This is likely our file
                if Path(latest_pdf).parent != self.download_dir:
                    # Move from Downloads to our directory
                    shutil.move(latest_pdf, target_path)
                    logger.info(f"Moved PDF to: {pdf_filename}")
                else:
                    # Rename in place
                    if Path(latest_pdf) != target_path:
                        shutil.move(latest_pdf, target_path)
                        logger.info(f"Renamed PDF to: {pdf_filename}")
                
                return pdf_filename
            else:
                logger.warning("No recently downloaded PDF found")
                return None
            
        except Exception as e:
            logger.error(f"Error moving PDF: {e}")
            return None
    
    def scrape_with_manual_form(self, days_back: int = 10):
        """Main scraping method"""
        
        # Calculate dates
        to_date = datetime.now()
        from_date = to_date - timedelta(days=days_back)
        
        from_date_str = from_date.strftime("%d/%m/%Y")
        to_date_str = to_date.strftime("%d/%m/%Y")
        
        print("\n" + "="*70)
        print("RAJASTHAN HIGH COURT JUDGMENT SCRAPER - FINAL VERSION")
        print("="*70)
        print(f"Date Range: {from_date_str} to {to_date_str}")
        print("="*70)
        
        # Setup and open browser
        self.setup_driver()
        self.driver.get(self.BASE_URL)
        
        print("\n📝 MANUAL STEPS REQUIRED:")
        print("-"*40)
        print(f"1. Enter From Date: {from_date_str}")
        print(f"2. Enter To Date: {to_date_str}")
        print("3. Select 'Yes' for Reportable Judgement (if needed)")
        print("4. Enter the CAPTCHA")
        print("5. Click SEARCH button")
        print("-"*40)
        
        input("\n✅ Press ENTER after clicking SEARCH and results are loaded...")
        
        # Extract all judgments
        print("\n📊 Extracting judgment data...")
        judgments = self.extract_judgments_from_table()
        
        if not judgments:
            print("\n⚠️ No judgments found!")
            self.driver.quit()
            return pd.DataFrame()
        
        print(f"✅ Found {len(judgments)} judgments")
        
        # Process each judgment
        results = []
        new_downloads = 0
        skipped = 0
        failed = 0
        
        print("\n" + "="*70)
        print("DOWNLOADING PDFS")
        print("="*70)
        
        for judgment in judgments:
            print(f"\n[{judgment['sr_no']}/{len(judgments)}] {judgment['case_details'][:60]}...")
            
            if judgment['id'] in self.downloaded_records:
                print("  ⏭️  Skipped (already downloaded)")
                results.append(self.downloaded_records[judgment['id']])
                skipped += 1
            else:
                # Check if download button is available
                if not judgment['download_info'].get('has_download', False):
                    print("  ⚠️  No download button available")
                    record = {
                        'sr_no': judgment['sr_no'],
                        'case_details': judgment['case_details'],
                        'honorable_justice': judgment['honorable_justice'],
                        'order_judgment_date': judgment['order_judgment_date'],
                        'pdf_name': 'Not Available',
                        'download_date': datetime.now().isoformat(),
                        'judgment_id': judgment['id']
                    }
                    results.append(record)
                    failed += 1
                else:
                    # Try to download
                    print("  ⬇️  Downloading...")
                    success = self.click_download_button(judgment['sr_no'])
                    
                    if success:
                        # Move/rename the downloaded file
                        pdf_filename = self.move_downloaded_pdf(judgment)
                        
                        if pdf_filename:
                            print("  ✅ Downloaded successfully")
                            record = {
                                'sr_no': judgment['sr_no'],
                                'case_details': judgment['case_details'],
                                'honorable_justice': judgment['honorable_justice'],
                                'order_judgment_date': judgment['order_judgment_date'],
                                'pdf_name': pdf_filename,
                                'download_date': datetime.now().isoformat(),
                                'judgment_id': judgment['id']
                            }
                            self.downloaded_records[judgment['id']] = record
                            new_downloads += 1
                            self.save_database()
                        else:
                            print("  ❌ Download failed (file not found)")
                            record = {
                                'sr_no': judgment['sr_no'],
                                'case_details': judgment['case_details'],
                                'honorable_justice': judgment['honorable_justice'],
                                'order_judgment_date': judgment['order_judgment_date'],
                                'pdf_name': 'Download Failed',
                                'download_date': datetime.now().isoformat(),
                                'judgment_id': judgment['id']
                            }
                            failed += 1
                    else:
                        print("  ❌ Download failed")
                        record = {
                            'sr_no': judgment['sr_no'],
                            'case_details': judgment['case_details'],
                            'honorable_justice': judgment['honorable_justice'],
                            'order_judgment_date': judgment['order_judgment_date'],
                            'pdf_name': 'Download Failed',
                            'download_date': datetime.now().isoformat(),
                            'judgment_id': judgment['id']
                        }
                        failed += 1
                    
                    results.append(record)
                    time.sleep(2)  # Rate limiting
        
        # Create DataFrame and save CSV
        df = pd.DataFrame(results)
        csv_filename = f"judgments_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        df.to_csv(csv_filename, index=False)
        
        print("\n" + "="*70)
        print("SCRAPING COMPLETE!")
        print("="*70)
        print(f"📊 Total processed: {len(results)}")
        print(f"✅ New downloads: {new_downloads}")
        print(f"⏭️  Skipped (existing): {skipped}")
        print(f"❌ Failed/Not Available: {failed}")
        print(f"📁 CSV saved: {csv_filename}")
        print(f"📂 PDFs saved in: {self.download_dir}")
        print("="*70)
        
        # Don't close immediately
        input("\nPress ENTER to close the browser...")
        self.driver.quit()
        return df

def main():
    scraper = FinalRajasthanHCScraper()
    
    # Get days input
    days_input = input("\nHow many days back to search? (default: 10): ").strip()
    days_back = int(days_input) if days_input else 10
    
    # Run scraper
    df = scraper.scrape_with_manual_form(days_back=days_back)
    
    if not df.empty:
        print("\n📋 First 5 records from CSV:")
        print(df[['sr_no', 'case_details', 'pdf_name']].head())

if __name__ == "__main__":
    main()