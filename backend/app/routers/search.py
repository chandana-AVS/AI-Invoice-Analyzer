"""AI search endpoint (RAG over invoices)."""
from fastapi import APIRouter, Depends

from app.auth import get_current_user_id
from app.schemas import SearchRequest, SearchResponse
from app.services import rag

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse)
def ai_search(req: SearchRequest, user_id: str = Depends(get_current_user_id)):
    answer, ids = rag.search(user_id, req.question)
    return SearchResponse(answer=answer, matched_invoice_ids=ids)
