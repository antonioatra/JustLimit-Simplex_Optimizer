from typing import Any, Dict


def normalize_pagination(page: int, page_size: int) -> Dict[str, int]:
    safe_page = max(1, page)
    safe_page_size = min(max(1, page_size), 200)
    return {
        "page": safe_page,
        "page_size": safe_page_size,
        "offset": (safe_page - 1) * safe_page_size,
    }


def page_response(items: Any, page: int, page_size: int, total: int) -> Dict[str, Any]:
    return {
        "items": items,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
        },
    }
