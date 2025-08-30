# Listing Builder for Facebook Marketplace (Python + Streamlit)

This app scans an item photo to **draft a Facebook Marketplace listing** (title, description, category, condition, color, brand guess). You can then **copy/export** the listing. Optionally, if you run a **Facebook Shop with a Product Catalog**, you can publish the product **via the official Graph API**.

> **Important:** This tool **does not** automate logging into or posting on Facebook Marketplace. Using bots or scripts to post directly to Marketplace may violate Facebook's Terms of Service. Instead, use this tool to draft your listing text and then post manually — or publish to a **Shop Catalog** if you have proper access.

## Features
- Upload a photo → get **AI-assisted** suggestions (brand from OCR text, rough category, color).
- Edit and refine title & description with one click.
- Export listing as **JSON or CSV**.
- Optional: publish to **Facebook Product Catalog** (requires Business Account, app, permissions, Catalog ID, and a **public image URL**).

## Setup
1. **Install system dependency (OCR):**
   - macOS: `brew install tesseract`
   - Ubuntu/Debian: `sudo apt-get install tesseract-ocr`
   - Windows: install Tesseract from UB Mannheim builds and ensure it's in PATH.

2. **Create and activate a virtual environment (recommended).**
3. **Install Python deps:**
   ```bash
   pip install -r requirements.txt
   ```
   > If you prefer not to install PyTorch, you can comment out the last two lines. The app will still run without image classification; OCR & color detection will still work.

4. **Run the app:**
   ```bash
   streamlit run app.py
   ```

## Optional: Publish to Facebook Product Catalog
- In the app's "Publish via Graph API" section, paste your **Access Token**, **Catalog ID**, **Retailer ID** (your SKU), and a **public image URL**. Facebook fetches images via URL.
- The endpoint used is `/{catalog_id}/products` on Graph API (version set in `fb_catalog.py`). Ensure your token includes the required permissions for Catalog management.

## Notes
- Category and brand guesses are **heuristics**. Please review and edit before posting.
- Price guidance is not included; set a price you feel is fair based on local comps.
- This project is not affiliated with or endorsed by Meta/Facebook.
