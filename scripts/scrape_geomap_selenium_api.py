from flask import Flask, request, jsonify
import subprocess, os, time

app = Flask(__name__)

@app.route("/")
def index():
    return "✅ GeoMap Scraper API läuft."

@app.route("/scrape", methods=["POST"])
def scrape():
    start_url = request.json.get("url", "https://geomap.immo/objekte")
    pages = int(request.json.get("pages", 5))
    outfile = "data/scraped_offers.csv"

    cmd = [
        "python", "scripts/scrape_geomap_selenium.py",
        "--start-url", start_url,
        "--pages", str(pages),
        "--outfile", outfile,
        "--headless", "true"
    ]
    start = time.time()
    subprocess.run(cmd, check=False)
    end = time.time()

    if os.path.exists(outfile):
        with open(outfile, "r", encoding="utf-8") as f:
            content = f.read()
        return jsonify({
            "status": "ok",
            "duration_sec": round(end-start, 1),
            "lines": len(content.splitlines()) - 1,
            "csv_preview": content[:1000]
        })
    else:
        return jsonify({"status": "error", "msg": "Datei nicht gefunden"}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
