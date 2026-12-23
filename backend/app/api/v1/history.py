from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.models.records import ActivityRecord

router = APIRouter(prefix="/history", tags=["history"])


class HistoryItemCreate(BaseModel):
    kind: str = Field(..., max_length=32)
    language: str = Field(..., max_length=32)
    title: str = Field(..., max_length=200)
    status: str = Field(..., max_length=32)
    summary: str = Field(..., max_length=2000)
    metrics: Dict[str, Any] = Field(default_factory=dict)


class HistoryItemResponse(BaseModel):
    id: int
    kind: str
    language: str
    title: str
    status: str
    summary: str
    metrics: Dict[str, Any]
    created_at: str


@router.get("", response_model=List[HistoryItemResponse])
async def list_history(
    kind: Optional[str] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> List[HistoryItemResponse]:
    stmt = select(ActivityRecord).order_by(desc(ActivityRecord.created_at)).limit(min(100, max(1, limit)))
    if kind:
        stmt = stmt.where(ActivityRecord.kind == kind)
    result = await db.execute(stmt)
    rows = result.scalars().all()
    return [
        HistoryItemResponse(
            id=r.id,
            kind=r.kind,
            language=r.language,
            title=r.title,
            status=r.status,
            summary=r.summary,
            metrics=r.metrics or {},
            created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]


@router.post("", response_model=HistoryItemResponse, status_code=201)
async def create_history_item(
    payload: HistoryItemCreate,
    db: AsyncSession = Depends(get_db),
) -> HistoryItemResponse:
    rec = ActivityRecord(
        kind=payload.kind,
        language=payload.language,
        title=payload.title,
        status=payload.status,
        summary=payload.summary,
        metrics=payload.metrics,
    )
    db.add(rec)
    await db.commit()
    await db.refresh(rec)
    return HistoryItemResponse(
        id=rec.id,
        kind=rec.kind,
        language=rec.language,
        title=rec.title,
        status=rec.status,
        summary=rec.summary,
        metrics=rec.metrics or {},
        created_at=rec.created_at.isoformat(),
    )


@router.delete("/{item_id}")
async def delete_history_item(item_id: int, db: AsyncSession = Depends(get_db)) -> dict:
    rec = await db.get(ActivityRecord, item_id)
    if not rec:
        raise HTTPException(status_code=404, detail="History record not found")
    await db.delete(rec)
    await db.commit()
    return {"deleted": True, "id": item_id}
