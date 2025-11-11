
# GeoMap Scraper + Streamlit Viewer

## Setup lokal
```bash
python -m venv .venv
# Windows:
# .\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
```

## Scrapen (mehrere Seiten + Detailansichten)
```bash
python scripts/scrape_geomap_selenium.py   --start-url "https://geomap.immo/objekte"   --pages 5   --outfile data/scraped_offers.csv   --headless false   --chrome-user-data-dir "C:/Users/DEINNAME/AppData/Local/Google/Chrome/User Data"   --chrome-profile "Default"
```

## Daten ansehen
```bash
streamlit run app/streamlit_app.py -- --csv data/scraped_offers.csv
```

## GitHub Push
```bash
git init
git add .
git commit -m "init: geomap scraper + streamlit viewer"
git branch -M main
git remote add origin https://github.com/DEINUSER/geomap-scraper-streamlit.git
git push -u origin main
```
