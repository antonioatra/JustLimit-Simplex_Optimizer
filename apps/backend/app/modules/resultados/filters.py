from typing import Any, Dict, Optional


def build_client_filters(
    search: Optional[str] = None,
    decil_risco: Optional[str] = None,
    perfil_risco: Optional[str] = None,
    variacao: Optional[str] = None,
    safra: Optional[str] = None,
    score_min: Optional[int] = None,
    score_max: Optional[int] = None,
    pd_min: Optional[float] = None,
    pd_max: Optional[float] = None,
    renda_min: Optional[float] = None,
    renda_max: Optional[float] = None,
) -> Dict[str, Any]:
    return {
        "search": search,
        "decil_risco": decil_risco,
        "perfil_risco": perfil_risco,
        "variacao": variacao,
        "safra": safra,
        "score_min": score_min,
        "score_max": score_max,
        "pd_min": pd_min,
        "pd_max": pd_max,
        "renda_min": renda_min,
        "renda_max": renda_max,
    }
