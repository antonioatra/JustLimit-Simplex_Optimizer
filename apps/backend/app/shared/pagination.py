from typing import Any, Dict


def page_response(items: Any, page: int, page_size: int, total: int) -> Dict[str, Any]:
    return {
        "items": items,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
        },
    }
