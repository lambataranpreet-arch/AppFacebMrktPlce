# fb_catalog.py
import requests

GRAPH_VERSION = "v19.0"  # adjust if your app uses a different version

def publish_to_facebook_catalog(
    access_token: str,
    catalog_id: str,
    retailer_id: str,
    name: str,
    description: str,
    price_amount: float,
    currency: str,
    availability: str,
    condition: str,
    image_url: str,
    url: str = "",
):
    """
    Create a product in a Facebook Product Catalog.
    NOTE: This is for **Shops/Catalogs**, not personal Marketplace listings.
    Required:
      - A valid access token with catalog permissions
      - Catalog ID
      - Publicly accessible image_url
      - retailer_id must be unique (your own SKU)
    """
    endpoint = f"https://graph.facebook.com/{GRAPH_VERSION}/{catalog_id}/products"
    payload = {
        "access_token": access_token,
        "retailer_id": retailer_id,
        "name": name[:150],
        "description": description[:5000],
        "availability": availability,
        "condition": condition,  # new / used / refurbished
        "price": f"{price_amount:.2f} {currency}",
        "image_url": image_url,
    }
    if url:
        payload["url"] = url

    try:
        resp = requests.post(endpoint, data=payload, timeout=30)
        try:
            data = resp.json()
        except Exception:
            data = {"text": resp.text}
        return {"status_code": resp.status_code, "data": data}
    except Exception as e:
        return {"error": str(e)}
