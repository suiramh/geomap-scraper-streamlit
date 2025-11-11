
import streamlit as st
import pandas as pd
import argparse
import requests

st.sidebar.header("Live-Scraping starten")

api_url = st.sidebar.text_input("API-Endpoint (Render.com)", 
    value="https://geomap-scraper-api.onrender.com/scrape")

if st.sidebar.button("🔄 Jetzt scrapen"):
    with st.spinner("Scraping läuft... bitte warten (ca. 1–2 Minuten)"):
        res = requests.post(api_url, json={
            "url": "https://geomap.immo/objekte?postcodeAreas=46414&objectSubtypes=Einfamilienhaus,Grundstück&offerTypes=Kauf",
            "pages": 5
        })
        if res.status_code == 200:
            st.success(f"Scraping abgeschlossen ({res.json().get('lines')} Zeilen).")
            st.json(res.json())
        else:
            st.error(f"Fehler: {res.status_code}")

st.set_page_config(page_title="GeoMap Inserate", layout="wide")

@st.cache_data
def load_df(path):
    return pd.read_csv(path)

def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--csv", default="data/scraped_offers.csv")
    known, _ = parser.parse_known_args()
    path = known.csv

    st.sidebar.header("Datenquelle")
    st.sidebar.code(path)
    try:
        df = load_df(path)
    except Exception as e:
        st.error(f"Konnte CSV nicht laden: {e}")
        st.stop()

    st.metric("Anzahl Inserate", len(df))
    cols = [c for c in [
        "title","price","price_per_sqm","living_space",
        "property_space","rooms","construction_year",
        "address","vendor","vendor_phone","url"
    ] if c in df.columns]
    st.dataframe(df[cols])

    st.markdown("---")
    if len(df):
        idx = st.number_input("Detail Nr.", 0, len(df)-1, 0)
        r = df.iloc[int(idx)]
        st.subheader(r.get("title","(ohne Titel)"))
        c1, c2 = st.columns(2)
        with c1:
            st.write("**Preis:**", r.get("price"))
            st.write("**Wohnfläche:**", r.get("living_space"))
            st.write("**Zimmer:**", r.get("rooms"))
        with c2:
            img = r.get("image")
            if isinstance(img,str) and img.startswith("http"):
                st.image(img, use_column_width=True)
        st.write("**Adresse:**", r.get("address"))
        st.write("**Anbieter:**", r.get("vendor"), "☎", r.get("vendor_phone"))
        st.write("**URL:**", r.get("url"))

if __name__ == "__main__":
    main()
