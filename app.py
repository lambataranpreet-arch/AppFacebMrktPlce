# app.py
import json
from datetime import datetime
from io import BytesIO

import streamlit as st
from PIL import Image

from listing_ai import analyze_image, make_listing_text, CATEGORY_OPTIONS, CONDITIONS
from fb_catalog import publish_to_facebook_catalog

st.set_page_config(page_title="Listing Builder for Facebook Marketplace", layout="centered")

st.title("📸 → 🏷️ Listing Builder")
st.caption("Upload an image, get a draft title/description, then copy or export. Optional: publish to Facebook **Product Catalog** (for Shops).")

with st.expander("⚠️ Important notes", expanded=False):
    st.markdown(
        """
- This app **does not** automate logging into or posting directly on Facebook Marketplace. Automating Marketplace with bots or scripts may violate Facebook's Terms of Service.
- The optional publish step uses the **official Facebook Graph API** for **Product Catalogs/Shop**, which requires a Business account, an approved app, and a Catalog ID.
- Images for Catalog publishing must be **publicly accessible URLs** (Facebook fetches the image from a URL). If your photo is only local, upload it somewhere first (e.g., your own HTTPS server or a CDN) and paste the URL here.
        """
    )

st.subheader("1) Upload photos")
files = st.file_uploader("Drop one or more photos", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)

analysis = None
if files:
    try:
        img = Image.open(files[0]).convert("RGB")
        st.image(img, caption="First image (used for analysis)", use_column_width=True)
        with st.spinner("Analyzing image..."):
            analysis = analyze_image(img)
        st.success("Analysis complete.")
        with st.expander("See raw analysis details"):
            st.json(analysis)
    except Exception as e:
        st.error(f"Could not read/analyze image: {e}")

st.subheader("2) Listing details")

default_title = analysis["suggested_title"] if analysis else ""
default_desc = analysis["suggested_description"] if analysis else ""
default_category = analysis["suggested_category"] if analysis else CATEGORY_OPTIONS[0]
default_condition = analysis["suggested_condition"] if analysis else CONDITIONS[2]
default_color = analysis["dominant_color_name"] if analysis else ""

col1, col2 = st.columns(2)
with col1:
    title = st.text_input("Title", value=default_title, max_chars=100)
with col2:
    price = st.number_input("Price (USD)", min_value=0.0, value=0.0, step=1.0)

category = st.selectbox("Category", CATEGORY_OPTIONS, index=CATEGORY_OPTIONS.index(default_category) if default_category in CATEGORY_OPTIONS else 0)
condition = st.selectbox("Condition", CONDITIONS, index=CONDITIONS.index(default_condition) if default_condition in CONDITIONS else 2)
color = st.text_input("Color (optional)", value=default_color)
brand = st.text_input("Brand (optional)", value=(analysis.get("brand_guess") if analysis else ""))
location = st.text_input("Location (city/state) - optional", value="")

if st.button("✍️ Generate/refine title & description"):
    assembled = make_listing_text(
        title_hint=title,
        brand=brand or None,
        category=category,
        color=color or None,
        condition=condition,
        ocr_text=(analysis.get("ocr_text") if analysis else ""),
        labels=(analysis.get("labels") if analysis else []),
    )
    title = assembled["title"]
    default_desc = assembled["description"]

description = st.text_area("Description", value=default_desc, height=240)

st.subheader("3) Export")
listing = {
    "title": title.strip(),
    "description": description.strip(),
    "price_usd": float(price),
    "category": category,
    "condition": condition,
    "color": color.strip(),
    "brand": brand.strip(),
    "location": location.strip(),
    "created_at": datetime.utcnow().isoformat() + "Z",
}

st.code(json.dumps(listing, indent=2), language="json")

colA, colB = st.columns(2)
with colA:
    st.download_button("⬇️ Download JSON", data=json.dumps(listing, indent=2).encode("utf-8"),
                       file_name="listing.json", mime="application/json")
with colB:
    csv_line = "title,description,price_usd,category,condition,color,brand,location\\n"
    def _csv_escape(s): 
        return '"' + (s or "").replace('"','""') + '"'
    csv_line += ",".join([
        _csv_escape(listing["title"]),
        _csv_escape(listing["description"]),
        str(listing["price_usd"]),
        _csv_escape(listing["category"]),
        _csv_escape(listing["condition"]),
        _csv_escape(listing["color"]),
        _csv_escape(listing["brand"]),
        _csv_escape(listing["location"]),
    ]) + "\\n"
    st.download_button("⬇️ Download CSV", data=csv_line.encode("utf-8"),
                       file_name="listing.csv", mime="text/csv")

st.divider()
st.subheader("4) Optional: Publish to Facebook **Product Catalog** (for Shops)")
with st.expander("Publish via Graph API"):
    st.markdown(
        "You need: **Access Token** with Catalog permissions, **Catalog ID**, a **Retailer ID** (your unique SKU), and a **public image URL**."
    )
    access_token = st.text_input("Access Token", type="password")
    catalog_id = st.text_input("Catalog ID")
    retailer_id = st.text_input("Retailer ID (your SKU/unique ID)")
    image_url = st.text_input("PUBLIC Image URL (https://...)")
    product_url = st.text_input("Product landing page URL (https://...) - optional")
    availability = st.selectbox("Availability", ["in stock", "out of stock", "available for order", "preorder"], index=0)
    currency = st.text_input("Currency (ISO 4217)", value="USD")

    if st.button("🚀 Publish to Catalog"):
        if not all([access_token, catalog_id, retailer_id, image_url, title]):
            st.error("Missing required fields.")
        else:
            with st.spinner("Calling Facebook Graph API..."):
                fb_resp = publish_to_facebook_catalog(
                    access_token=access_token,
                    catalog_id=catalog_id,
                    retailer_id=retailer_id,
                    name=title,
                    description=description,
                    price_amount=price or 0.0,
                    currency=currency,
                    availability=availability,
                    condition=condition.split(" - ")[0].lower() if condition else "used",
                    image_url=image_url,
                    url=product_url or "",
                )
            st.write("Response:")
            st.json(fb_resp)

st.caption("Built with ❤️ in Python + Streamlit. This tool is not affiliated with or endorsed by Meta/Facebook.")
