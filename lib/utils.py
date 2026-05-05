import json
from urllib import parse


def decode_response(response_text):
    """Parse JSON response dari string."""
    try:
        return json.loads(response_text)
    except Exception:
        return {}


def is_valid_url(url):
    try:
        result = parse.urlparse(url)
        return all([result.scheme, result.netloc, result.path])
    except Exception:
        return False


def parse_shopee_url(url):
    """
    Ekstrak shop_id dan item_id dari URL Shopee.
    Format URL: https://shopee.co.id/Nama-Produk-i.{shop_id}.{item_id}
    """
    import re
    match = re.search(r'i\.(\d+)\.(\d+)', url)
    if match:
        return match.group(1), match.group(2)
    return None, None
