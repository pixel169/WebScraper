# Supreme Court of India Judgment Downloader

An automated tool to download judgments from the Supreme Court of India website with offline captcha solving capabilities.

## Features

- ✅ **Automatic Date Range Downloads**: Downloads judgments from the last 10 days by default
- ✅ **Offline Math Captcha Solver**: Solves mathematical captchas (addition, subtraction) using local ML models
- ✅ **Duplicate Detection**: Tracks downloaded files in JSON to avoid re-downloading
- ✅ **CSV Export**: Exports judgment metadata to CSV with session tracking
- ✅ **Session Management**: Maintains session history with markers in both JSON and CSV
- ✅ **Smart Re-run**: Only downloads new judgments on subsequent runs
- ✅ **100% Offline Processing**: No API calls for captcha solving

## Installation

### Prerequisites

1. **Python 3.8+**
2. **Google Chrome Browser**
3. **Tesseract OCR** (for captcha solving)
   - Download from: https://github.com/UB-Mannheim/tesseract/wiki
   - Add to PATH after installation

### Setup

1. Clone the repository:
```bash
git clone https://github.com/pixel169/WebScraper.git >
cd law/SCI
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Run the downloader:
```bash
python sci_judgment_downloader_production.py
```

## Usage

### Basic Usage

Run the script to download judgments from the last 10 days:
```bash
python sci_judgment_downloader_production.py
```

### Custom Date Range

Modify the script to use custom date ranges:
```python
# In main() function, replace:
downloader.download_last_n_days(10)

# With:
downloader.download_date_range("01-09-2024", "13-09-2024")
```

## Output Files

### 1. PDFs
- Location: `judgments/` folder
- Naming: `{CASE_DETAILS}_{JUDGMENT_ID}.pdf`

### 2. JSON Tracking File (`downloaded_judgments.json`)
```json
{
  "ce78c423486abaa8e00b6a8c179c2f00": {
    "sr_no": "1",
    "case_details": "CRLAS / 734 / 2023VINOD KUMARI Vs. STATE AND ORS",
    "honorable_justice": "FARJAND ALI",
    "order_judgment_date": "03-Sep-2024",
    "pdf_name": "CRLAS__734__2023VINOD_KUMARI_Vs_STATE_AND_ORS_ce78c423.pdf",
    "download_date": "2024-09-13T23:17:35.790824",
    "judgment_id": "ce78c423486abaa8e00b6a8c179c2f00"
  },
  "_session_20240913_231735": {
    "type": "session_marker",
    "date": "2024-09-13T23:17:35",
    "from_date": "03-09-2024",
    "to_date": "13-09-2024",
    "new_downloads": 48,
    "skipped": 0
  }
}
```

### 3. CSV Export (`judgments.csv`)
Contains columns:
- `sl_no`: Serial number
- `case_details`: Case type, number, and parties
- `honorable_justice`: Judge name
- `order_judg.pdf_name`: PDF filename
- `download_date`: Download timestamp
- `judgment_id`: Unique identifier

## How It Works

1. **Date Entry**: Uses JavaScript injection to avoid double-dash issues
2. **Captcha Solving**: 
   - Downloads captcha image
   - Preprocesses using OpenCV
   - OCR using EasyOCR and Tesseract
   - Solves mathematical expression
   - Submits answer
3. **Data Extraction**: Parses HTML tables for judgment metadata
4. **Download Management**: 
   - Checks JSON for existing downloads
   - Downloads new PDFs only
   - Updates tracking files

## Captcha Solving (100% Offline)

The tool uses:
- **EasyOCR**: Local deep learning model for text recognition
- **Tesseract OCR**: Local OCR engine as fallback
- **OpenCV**: Image preprocessing
- **Python eval()**: Mathematical expression evaluation

No external APIs or online services are used for captcha solving.

## Troubleshooting

### Captcha Not Solving
- Ensure Tesseract is installed and in PATH
- Check `last_captcha.png` to verify image quality
- The solver handles: addition (+), subtraction (-), multiplication (*), division (/)

### Date Entry Issues
- The script uses JavaScript to set dates to avoid double-dash issues
- If problems persist, check browser console for errors

### Download Failures
- Check internet connection
- Verify Chrome and ChromeDriver compatibility
- Some PDFs may be temporarily unavailable on the server

## File Structure

```
SCI/
├── sci_judgment_downloader_production.py  # Main script
├── captcha_solver_math.py                 # Math captcha solver
├── requirements.txt                        # Python dependencies
├── README.md                              # Documentation
├── judgments/                             # Downloaded PDFs
├── downloaded_judgments.json              # Tracking file
├── judgments.csv                          # Export file
└── last_captcha.png                       # Debug: Last captcha image
```

## Requirements

See `requirements.txt` for complete list.

## License

This tool is for educational and research purposes only. Ensure compliance with the Supreme Court of India website's terms of service.

## Support

For issues or questions, please open an issue on the repository.
