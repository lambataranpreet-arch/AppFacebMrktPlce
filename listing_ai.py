# listing_ai.py
from typing import Dict, List
import io
import numpy as np
from PIL import Image, ImageStat
import pytesseract

# Try to load a lightweight image classifier if available; fall back gracefully.
_HAS_TORCH = False
try:
    import torch
    from torchvision import transforms
    from torchvision.models import resnet50, ResNet50_Weights
    _HAS_TORCH = True
except Exception:
    _HAS_TORCH = False

# Basic category/condition suggestions
CATEGORY_OPTIONS = [
    "Appliances",
    "Baby & Kids",
    "Bags & Luggage",
    "Bicycles",
    "Books, Movies & Music",
    "Clothing & Shoes",
    "Collectibles & Art",
    "Electronics",
    "Furniture",
    "Garden & Outdoors",
    "Health & Beauty",
    "Home Goods",
    "Musical Instruments",
    "Pet Supplies",
    "Sports & Outdoors",
    "Toys & Games",
    "Vehicles (Parts & Accessories)",
    "Other",
]

CONDITIONS = [
    "New",
    "Open box - Like New",
    "Used - Like New",
    "Used - Good",
    "Used - Fair",
]

IMAGENET_LABELS = None

def _load_imagenet_labels():
    # Minimal labels list to avoid shipping a large file.
    # These are representative; if torch is available with weights meta, we can get real labels.
    return [
        "sofa", "armchair", "cellular telephone", "laptop", "bicycle, bike",
        "car wheel", "microwave", "refrigerator", "television", "guitar", "camera",
        "handbag", "running shoe", "jersey", "dress", "table", "chair", "lamp",
        "printer", "keyboard", "mouse", "stove", "mug", "bottle", "helmet",
    ]

def _classify_image(img: Image.Image) -> List[str]:
    """Return up to 3 label guesses for the image."""
    if not _HAS_TORCH:
        return []
    try:
        weights = ResNet50_Weights.DEFAULT
        model = resnet50(weights=weights)
        model.eval()
        preprocess = weights.transforms()
        batch = preprocess(img).unsqueeze(0)
        with torch.no_grad():
            logits = model(batch)
            probs = torch.nn.functional.softmax(logits, dim=1)[0]
            topk = torch.topk(probs, k=3)
        categories = weights.meta.get("categories", [])
        labels = [categories[i] for i in topk.indices.tolist()] if categories else []
        return labels
    except Exception:
        # Fall back to a tiny static set of labels if something goes wrong
        return _load_imagenet_labels()[:3]

def _guess_category_from_labels(labels: List[str]) -> str:
    lbls = " ".join(labels).lower()
    mapping = [
        ("bicycle", "Bicycles"),
        ("bike", "Bicycles"),
        ("sofa", "Furniture"),
        ("couch", "Furniture"),
        ("armchair", "Furniture"),
        ("table", "Furniture"),
        ("chair", "Furniture"),
        ("cellular telephone", "Electronics"),
        ("phone", "Electronics"),
        ("laptop", "Electronics"),
        ("computer", "Electronics"),
        ("keyboard", "Electronics"),
        ("mouse", "Electronics"),
        ("television", "Electronics"),
        ("tv", "Electronics"),
        ("microwave", "Appliances"),
        ("refrigerator", "Appliances"),
        ("fridge", "Appliances"),
        ("stove", "Appliances"),
        ("camera", "Electronics"),
        ("guitar", "Musical Instruments"),
        ("shoe", "Clothing & Shoes"),
        ("dress", "Clothing & Shoes"),
        ("handbag", "Bags & Luggage"),
        ("lamp", "Home Goods"),
        ("car", "Vehicles (Parts & Accessories)"),
        ("wheel", "Vehicles (Parts & Accessories)"),
        ("helmet", "Sports & Outdoors"),
    ]
    for key, cat in mapping:
        if key in lbls:
            return cat
    return "Other"

def _dominant_color_name(img: Image.Image) -> str:
    # Simple heuristic: average color -> basic name
    img_small = img.resize((64, 64))
    stat = ImageStat.Stat(img_small)
    r, g, b = stat.mean
    # Map to rough names
    if max(r, g, b) < 50:
        return "black"
    if min(r, g, b) > 200:
        return "white"
    if r > g and r > b:
        return "red" if r - max(g, b) > 40 else "warm"
    if g > r and g > b:
        return "green"
    if b > r and b > g:
        return "blue"
    return "gray"

def _brand_guess_from_text(text: str) -> str:
    brands = ["Apple", "Samsung", "Dell", "HP", "Lenovo", "Sony", "Canon", "Nikon",
              "IKEA", "Logitech", "Bose", "Beats", "Microsoft", "Asus", "Acer",
              "Nike", "Adidas", "Trek", "Specialized"]
    low = text.lower()
    for b in brands:
        if b.lower() in low:
            return b
    return ""

def analyze_image(img: Image.Image) -> Dict:
    labels = _classify_image(img)
    ocr_text = ""
    try:
        ocr_text = pytesseract.image_to_string(img)
    except Exception:
        ocr_text = ""

    dominant_color = _dominant_color_name(img)
    category = _guess_category_from_labels(labels) if labels else "Other"
    brand = _brand_guess_from_text(ocr_text)

    item_noun = labels[0] if labels else "item"
    if "," in item_noun:
        item_noun = item_noun.split(",")[0].strip()

    suggested_title = f"{brand + ' ' if brand else ''}{item_noun.capitalize()} - {dominant_color.capitalize()}"
    suggested_desc = (
        f"{brand + ' ' if brand else ''}{item_noun.capitalize()} in {dominant_color}.\n"
        f"Condition: Used - Good (edit as needed).\n"
        f"Includes: {('see text on item: ' + ocr_text.strip()) if ocr_text.strip() else 'what you see in photos.'}\n"
        f"Pickup near you. Cash/Zelle preferred."
    )

    return {
        "labels": labels,
        "ocr_text": ocr_text,
        "dominant_color_name": dominant_color,
        "brand_guess": brand,
        "suggested_category": category,
        "suggested_condition": "Used - Good",
        "suggested_title": suggested_title[:100],
        "suggested_description": suggested_desc[:900],
    }

def make_listing_text(
    title_hint: str,
    brand: str,
    category: str,
    color: str,
    condition: str,
    ocr_text: str,
    labels: List[str],
) -> Dict[str, str]:
    label_noun = labels[0] if labels else "item"
    if "," in label_noun:
        label_noun = label_noun.split(",")[0].strip()
    parts = []
    if brand:
        parts.append(brand)
    parts.append(label_noun.capitalize())
    if color:
        parts.append(color.capitalize())
    auto_title = " ".join(parts)
    title = (title_hint or auto_title).strip()[:100]

    bullets = []
    if brand:
        bullets.append(f"Brand: {brand}")
    if color:
        bullets.append(f"Color: {color}")
    bullets.append(f"Condition: {condition}")
    if ocr_text.strip():
        # include a short snippet
        ocr_snip = ocr_text.strip().replace("\\n", " ")
        if len(ocr_snip) > 120:
            ocr_snip = ocr_snip[:117] + "..."
        bullets.append(f"Label/Text on item: {ocr_snip}")
    bullets.append("Includes: As shown in photos")
    bullets.append("Pickup preferred; can meet locally")

    description = title + "\\n\\n" + "\\n".join(f"• {b}" for b in bullets)
    return {"title": title, "description": description}
