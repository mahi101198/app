"""
app/api/v1/endpoints/plans.py
-------------------------------
Public & admin endpoints for the DairyBook pricing plans.

Plan pricing rules:
- Prices are stored in Firestore `plans/{plan_id}` and fetched by the frontend dynamically.
- Each plan has exactly ONE active `razorpay_plan_id`.
- When a price changes: create a NEW Razorpay plan, archive the old one in Firestore,
  store the new one as active.  Never mutate an existing Razorpay plan.
"""
import logging
import uuid
from datetime import datetime, timezone

import razorpay
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.security import get_current_user, require_dairy_admin
from app.db.database import get_db
from app.repositories.plan_repository import PlanRepository

logger = logging.getLogger(__name__)
router = APIRouter()

_rz = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

PLAN_FEATURES = {
    "starter": [
        "Up to 5 collectors", "500L daily tracking",
        "200 SMS alerts", "20 reports/month", "Email support",
    ],
    "growth": [
        "Up to 10 collectors", "1000L daily tracking",
        "500 SMS alerts", "50 reports/month", "Priority support", "Analytics dashboard",
    ],
    "enterprise": [
        "Unlimited collectors", "Unlimited tracking", "Unlimited SMS",
        "Unlimited reports", "24/7 dedicated support", "Custom integrations", "API access",
    ],
}


def _get_repo(db=Depends(get_db)) -> PlanRepository:
    return PlanRepository(db)


# ── Public: list all active plans ─────────────────────────────────────────────

@router.get("/", summary="List all active subscription plans with prices from Firestore")
async def list_plans(repo: PlanRepository = Depends(_get_repo)):
    """
    Returns all active plans with prices from Firestore.
    Frontend must call this endpoint to populate the plan cards — no hardcoded prices.
    """
    docs = await repo.list_active()
    # Sort by price ascending
    docs.sort(key=lambda p: int(p.get("price", 0)))
    enriched = []
    for doc in docs:
        pid = doc.get("plan_id", "")
        enriched.append({
            "plan_id": pid,
            "name": doc.get("name", pid.title() + " Plan"),
            "price": int(doc.get("price", 0)),
            "period": doc.get("period", "monthly"),
            "features": doc.get("features", PLAN_FEATURES.get(pid, [])),
            "is_active": doc.get("is_active", True),
            "razorpay_plan_id": doc.get("razorpay_plan_id", ""),
            "version": doc.get("version", 1),
        })
    return {"plans": enriched}


@router.get("/{plan_id}", summary="Get a single plan by ID")
async def get_plan(plan_id: str, repo: PlanRepository = Depends(_get_repo)):
    doc = await repo.get(plan_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
    return doc


# ── Admin: update plan price (creates new Razorpay plan) ──────────────────────

class UpdatePriceRequest(BaseModel):
    new_price: int = Field(..., ge=1, description="New monthly price in INR (minimum ₹1)")


@router.post(
    "/{plan_id}/update-price",
    summary="Update plan price — creates a NEW Razorpay plan and archives the old one",
)
async def update_plan_price(
    plan_id: str,
    body: UpdatePriceRequest,
    user: dict = Depends(require_dairy_admin),
    repo: PlanRepository = Depends(_get_repo),
):
    """
    Price update policy:
      1. Fetch the current plan doc from Firestore.
      2. Create a BRAND NEW Razorpay plan with the new price (never mutate existing).
      3. Archive the old plan (set is_active=False, store in history).
      4. Save the new razorpay_plan_id + price in Firestore.
      5. Bump version number so downstream can detect the change.

    All existing subscribers remain on their old plan until their next renewal.
    New subscribers will use the new plan.
    """
    plan = await repo.get(plan_id)
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Plan '{plan_id}' not found")

    old_price = int(plan.get("price", 0))
    old_rz_plan_id = plan.get("razorpay_plan_id", "")
    old_version = int(plan.get("version", 1))

    if old_price == body.new_price:
        return {
            "success": True,
            "message": "Price unchanged",
            "plan_id": plan_id,
            "price": old_price,
            "razorpay_plan_id": old_rz_plan_id,
        }

    plan_name = plan.get("name", plan_id.title() + " Plan")
    new_version = old_version + 1

    # Step 2: Create a new Razorpay plan with the new price
    try:
        rz_plan = _rz.plan.create({
            "period": "monthly",
            "interval": 1,
            "item": {
                "name": f"{plan_name} v{new_version}",
                "amount": body.new_price * 100,  # paise
                "currency": "INR",
                "description": f"{plan_name} monthly auto-pay (updated price)",
            },
            "notes": {
                "plan_id": plan_id,
                "version": str(new_version),
            },
        })
        new_rz_plan_id = rz_plan["id"]
        logger.info("Created new Razorpay plan %s for %s v%d @₹%d", new_rz_plan_id, plan_id, new_version, body.new_price)
    except Exception as exc:
        logger.error("Razorpay plan creation failed: %s", repr(exc))
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to create Razorpay plan: {repr(exc)}",
        )

    # Step 3 & 4: Update Firestore — save history entry and update active plan
    now_iso = datetime.now(timezone.utc).isoformat()
    price_history_entry = {
        "version": old_version,
        "price": old_price,
        "razorpay_plan_id": old_rz_plan_id,
        "archived_at": now_iso,
    }

    await repo.update(plan_id, {
        "price": body.new_price,
        "razorpay_plan_id": new_rz_plan_id,
        "version": new_version,
        "updated_at": now_iso,
        f"price_history_v{old_version}": price_history_entry,
    })

    logger.info("Plan %s price updated ₹%d→₹%d (rz: %s→%s)", plan_id, old_price, body.new_price, old_rz_plan_id, new_rz_plan_id)

    return {
        "success": True,
        "plan_id": plan_id,
        "old_price": old_price,
        "new_price": body.new_price,
        "old_razorpay_plan_id": old_rz_plan_id,
        "new_razorpay_plan_id": new_rz_plan_id,
        "version": new_version,
        "message": f"Price updated from ₹{old_price} to ₹{body.new_price}. New Razorpay plan created.",
    }
