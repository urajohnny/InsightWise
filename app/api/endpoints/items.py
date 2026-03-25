import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import require_auth
from app.core.database import get_db
from app.schemas.item import ItemCreate, ItemResponse, ItemUpdate
from app.services import item_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/items", tags=["items"], dependencies=[Depends(require_auth)])


@router.post("", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
async def create_item(payload: ItemCreate, db: Session = Depends(get_db)):
    item = await item_service.create_item(db, payload)
    logger.info("POST /items → created id=%s", item.id)
    return ItemResponse.model_validate(item)


@router.get("", response_model=list[ItemResponse])
async def list_items(db: Session = Depends(get_db)):
    items = item_service.list_items(db)
    logger.info("GET /items → %d items", len(items))
    return [ItemResponse.model_validate(i) for i in items]


@router.get("/{item_id}", response_model=ItemResponse)
async def get_item(item_id: int, db: Session = Depends(get_db)):
    item = item_service.get_item(db, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return ItemResponse.model_validate(item)


@router.patch("/{item_id}", response_model=ItemResponse)
async def update_item(item_id: int, payload: ItemUpdate, db: Session = Depends(get_db)):
    item = item_service.update_item(db, item_id, payload)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    logger.info("PATCH /items/%s → updated", item_id)
    return ItemResponse.model_validate(item)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id: int, db: Session = Depends(get_db)):
    deleted = item_service.delete_item(db, item_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    logger.info("DELETE /items/%s → removed", item_id)
