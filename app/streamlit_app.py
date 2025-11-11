
import streamlit as st
import pandas as pd
import argparse
import requests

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
