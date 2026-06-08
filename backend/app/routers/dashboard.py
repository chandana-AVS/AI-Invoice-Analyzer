"""Dashboard analytics: totals, monthly spend, vendor-wise spend."""
from collections import defaultdict

from fastapi import APIRouter, Depends

from app.auth import get_current_user_id
from app.db import get_supabase

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats")
def stats(user_id: str = Depends(get_current_user_id)):
    rows = (
        get_supabase()
        .table("invoices")
        .select("vendor_name, invoice_date, total_amount, is_duplicate")
        .eq("user_id", user_id)
        .execute()
        .data
        or []
    )

    total_spend = 0.0
    duplicate_count = 0
    by_month: dict[str, float] = defaultdict(float)
    by_vendor: dict[str, float] = defaultdict(float)

    for r in rows:
        amount = r.get("total_amount") or 0.0
        total_spend += amount
        if r.get("is_duplicate"):
            duplicate_count += 1
        if r.get("invoice_date"):
            month = str(r["invoice_date"])[:7]  # YYYY-MM
            by_month[month] += amount
        if r.get("vendor_name"):
            by_vendor[r["vendor_name"]] += amount

    return {
        "total_invoices": len(rows),
        "total_spend": round(total_spend, 2),
        "duplicate_count": duplicate_count,
        "monthly_spend": [
            {"month": m, "amount": round(a, 2)} for m, a in sorted(by_month.items())
        ],
        "vendor_spend": [
            {"vendor": v, "amount": round(a, 2)}
            for v, a in sorted(by_vendor.items(), key=lambda x: -x[1])
        ],
    }
