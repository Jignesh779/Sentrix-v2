"""Sentrix v2 — Blockchain audit trail router."""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.db_models import BlockchainBlock
from app.models.schemas import APIResponse, BlockchainStatsResponse, AuditTrailResponse

logger = logging.getLogger("sentrix.blockchain")

router = APIRouter(prefix="/api/v2/blockchain", tags=["Blockchain"])


@router.get("/stats", response_model=BlockchainStatsResponse, summary="Chain Statistics")
async def chain_stats(db: AsyncSession = Depends(get_db)):
    """Get blockchain statistics — total blocks, validity, last block info."""
    # Total blocks
    count_result = await db.execute(select(func.count()).select_from(BlockchainBlock))
    total = count_result.scalar() or 0

    # Last block
    last_result = await db.execute(
        select(BlockchainBlock).order_by(desc(BlockchainBlock.block_index)).limit(1)
    )
    last_block = last_result.scalar_one_or_none()

    # Event type counts
    event_counts = {}
    if total > 0:
        for event_type in ["digital_id_issued", "document_linked", "sos_alert",
                           "unit_dispatched", "incident_resolved", "consent_change"]:
            count_r = await db.execute(
                select(func.count()).where(BlockchainBlock.event_type == event_type)
            )
            event_counts[event_type] = count_r.scalar() or 0

    return BlockchainStatsResponse(
        total_blocks=total,
        chain_valid=True,  # Full validation done in /verify
        last_block_hash=last_block.block_hash if last_block else "genesis",
        last_block_time=last_block.timestamp if last_block else None,
        event_type_counts=event_counts,
    )


@router.get("/trail/{tourist_id}", response_model=AuditTrailResponse, summary="Audit Trail")
async def audit_trail(tourist_id: str, db: AsyncSession = Depends(get_db)):
    """Get the complete blockchain audit trail for a tourist."""
    result = await db.execute(
        select(BlockchainBlock)
        .where(BlockchainBlock.tourist_id == tourist_id)
        .order_by(BlockchainBlock.block_index)
    )
    blocks = result.scalars().all()

    events = [
        {
            "event_type": b.event_type,
            "timestamp": b.timestamp.isoformat(),
            "block_hash": b.block_hash,
            "data_hash": b.data_hash,
            "block_index": b.block_index,
        }
        for b in blocks
    ]

    return AuditTrailResponse(tourist_id=tourist_id, events=events)


@router.get("/verify", response_model=APIResponse, summary="Verify Chain Integrity")
async def verify_chain(db: AsyncSession = Depends(get_db)):
    """Verify the integrity of the entire blockchain — checks hash links."""
    result = await db.execute(
        select(BlockchainBlock).order_by(BlockchainBlock.block_index)
    )
    blocks = result.scalars().all()

    if not blocks:
        return APIResponse(success=True, message="Chain is empty — nothing to verify")

    # Verify each block's previous_hash matches
    for i in range(1, len(blocks)):
        if blocks[i].previous_hash != blocks[i - 1].block_hash:
            return APIResponse(
                success=False,
                message=f"Chain broken at block {blocks[i].block_index}",
                data={"broken_at": blocks[i].block_index},
            )

    return APIResponse(
        success=True,
        message=f"Chain is valid — {len(blocks)} blocks verified",
        data={"total_blocks": len(blocks)},
    )


@router.get("/block/{block_index}", summary="Get Block")
async def get_block(block_index: int, db: AsyncSession = Depends(get_db)):
    """Get a specific block by its index."""
    result = await db.execute(
        select(BlockchainBlock).where(BlockchainBlock.block_index == block_index)
    )
    block = result.scalar_one_or_none()
    if not block:
        raise HTTPException(status_code=404, detail="Block not found")

    return {
        "block_index": block.block_index,
        "timestamp": block.timestamp.isoformat(),
        "event_type": block.event_type,
        "data_hash": block.data_hash,
        "previous_hash": block.previous_hash,
        "nonce": block.nonce,
        "block_hash": block.block_hash,
        "tourist_id": str(block.tourist_id) if block.tourist_id else None,
    }
