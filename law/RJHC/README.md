# Rajasthan High Court Judgment Scraper

An automated Python solution for downloading judgments from the Rajasthan High Court website with incremental daily update capability.

## 📋 Features

- **Automated PDF Downloads**: Automatically downloads judgment PDFs from Rajasthan High Court
- **Incremental Updates**: Only downloads new judgments not already in the database
- **Smart Deduplication**: Uses MD5 hashing to identify and skip already downloaded judgments
- **CSV Export**: Exports all judgment metadata to CSV format
- **Pagination Support**: Handles multi-page results automatically
- **Error Recovery**: Includes retry logic and error handling
- **Manual Captcha Entry**: Prompts for manual captcha entry (with infrastructure for OCR integration)
- **Logging**: Comprehensive logging for debugging and monitoring
- **Database Persistence**: JSON-based database to track downloaded records

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- Google Chrome browser
- ChromeDriver (automatically managed via webdriver-manager)

### Installation

1. Clone or download the repository:
```bash
git clone <repository-url>
cd law
```

2. Install required packages:
```bash
pip install -r requirements.txt
```

### Basic Usage

Run the basic scraper:
```bash
python rajasthan_hc_scraper.py
```

Run the advanced scraper with command-line options:
```bash
python rajasthan_hc_scraper_advanced.py --days 10 --headless --output-dir judgments
```

### Google Colab

For easy testing without local setup, use the provided Colab notebook:
1. Open `rajasthan_hc_scraper_colab.ipynb` in Google Colab
2. Run all cells sequentially
3. Enter captcha when prompted
4. Download results as CSV and ZIP archive

## 📁 Project Structure

```
law/
├── rajasthan_hc_scraper.py          # Basic scraper implementation
├── rajasthan_hc_scraper_advanced.py # Advanced scraper with more features
├── rajasthan_hc_scraper_colab.ipynb # Google Colab notebook
├── requirements.txt                  # Python dependencies
├── README.md                         # This file
├── judgments/                        # Downloaded PDFs (created automatically)
├── downloaded_records.json           # Database of downloaded records
└── *.csv                            # Generated CSV files with judgment data
```

## 🔧 Configuration

### Date Range
By default, the scraper fetches judgments from the last 10 days. Modify the `days_back` parameter:
```python
scraper.scrape_judgments(days_back=30)  # Last 30 days
```

### Reportable Judgments
The scraper filters for reportable judgments by default. Change this in the `fill_search_form` method:
```python
self.fill_search_form(from_date, to_date, reportable=False)  # All judgments
```

### Download Directory
Specify a custom directory for PDFs:
```python
scraper = RajasthanHCJudgmentScraper(download_dir="my_judgments")
```

## 📊 Output Format

### CSV Columns
- `case_details`: Case number and party names
- `honorable_justice`: Name of the presiding judge
- `order_judgment_date`: Date of the judgment
- `pdf_name`: Filename of the downloaded PDF
- `download_date`: Timestamp when the judgment was downloaded
- `judgment_id`: Unique MD5 hash identifier

### Sample CSV Output
```csv
case_details,honorable_justice,order_judgment_date,pdf_name,download_date
"ARBAP / 4 / 2025 NEELKANTH FERTILITY...",YOGENDRA KUMAR PUROHIT,01-Sep-2025,ARBAP_4_2025_a1b2c3d4.pdf,2025-09-13T10:30:00
```

## 🔄 Incremental Updates

The scraper maintains a `downloaded_records.json` file to track already downloaded judgments. When you run the scraper again:

1. **First Run** (e.g., September 13): Downloads all judgments from September 3-13
2. **Second Run** (e.g., September 14): 
   - Date range: September 4-14
   - Only downloads new judgments not in the database
   - Includes September 14 judgments and any late uploads from September 4-13

This ensures you never miss judgments that are uploaded late while avoiding duplicate downloads.

## 🤖 Automation

### Daily Scheduled Runs (Linux/Mac)
Add to crontab for daily execution at 2 AM:
```bash
0 2 * * * /usr/bin/python3 /path/to/rajasthan_hc_scraper.py
```

### Daily Scheduled Runs (Windows)
Use Task Scheduler to run the script daily.

## ⚠️ Important Notes

1. **Captcha Handling**: Currently requires manual captcha entry. The infrastructure for OCR-based solving is included but not active.
2. **Rate Limiting**: The scraper includes delays between downloads to be respectful to the server.
3. **Legal Compliance**: Ensure you comply with the website's terms of service and robots.txt.
4. **Network Errors**: The scraper includes retry logic but may fail on unstable connections.

## 🎯 Bonus: Supreme Court Captcha Solver

The project includes a basic OCR-based captcha solver for the Supreme Court website:

```python
from rajasthan_hc_scraper_advanced import SCICaptchaSolver

solver = SCICaptchaSolver()
captcha_text = solver.solve_captcha("captcha_image.png")
```

**Note**: This is a basic implementation using Tesseract OCR. Accuracy depends on captcha complexity and requires local ML models only (no API calls).

## 🐛 Troubleshooting

### Common Issues

1. **ChromeDriver not found**
   - Solution: The scraper uses webdriver-manager to auto-download ChromeDriver
   - Alternative: Download manually from [ChromeDriver Downloads](https://chromedriver.chromium.org/)

2. **Captcha verification failed**
   - Solution: Ensure you're entering the captcha correctly
   - Try refreshing the page and entering a new captcha

3. **No judgments found**
   - Check if the date range contains any judgments
   - Verify the website is accessible
   - Check scraper.log for detailed error messages

4. **PDF download failures**
   - Ensure the download directory has write permissions
   - Check available disk space
   - Some PDFs may be temporarily unavailable on the server

## 📝 Logging

The scraper creates detailed logs in:
- `scraper.log` (basic version)
- `scraper_advanced.log` (advanced version)

Log levels:
- INFO: Normal operation
- WARNING: Non-critical issues
- ERROR: Failures that need attention

## 🤝 Contributing

Improvements are welcome! Areas for enhancement:
- Automated captcha solving with better OCR models
- Support for other High Court websites
- GUI interface for non-technical users
- Database migration to SQLite for better performance
- Parallel download support

## 📄 License

This project is for educational purposes. Ensure you have permission to scrape and download content from the Rajasthan High Court website.

## 📧 Support

For issues or questions, please create an issue in the repository or contact the maintainer.

---

**Disclaimer**: This tool is provided as-is for legitimate research and legal purposes. Users are responsible for complying with all applicable laws and website terms of service.