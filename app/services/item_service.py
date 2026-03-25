"""Item business-logic layer — sits between the API and the DB."""

import json
import logging

from sqlalchemy.orm import Session

from app.core.events import event_emitter
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemUpdate
from app.services.geo_service import (
    calculate_direction,
    fetch_coordinates,
    get_ny_coordinates,
)
from app.utils.crud import CRUDRepository

logger = logging.getLogger(__name__)

item_repo = CRUDRepository(Item)


async def create_item(db: Session, payload: ItemCreate) -> Item:
    item = Item(
        name=payload.name,
        postcode=payload.postcode,
        title=payload.title,
        start_date=payload.start_date,
    )
    item.set_users_list(payload.users)

    # Geo-enrich via external API
    try:
        lat, lng = await fetch_coordinates(payload.postcode)
        ny_lat, ny_lng = await get_ny_coordinates()
        item.latitude = lat
        item.longitude = lng
        item.direction_from_new_york = calculate_direction(lat, lng, ny_lat, ny_lng)
        logger.info("Geo-enriched postcode %s → (%s, %s) %s", payload.postcode, lat, lng, item.direction_from_new_york)
    except Exception as exc:
        logger.error("Geo lookup failed for postcode %s: %s", payload.postcode, exc)
        event_emitter.emit("geo_lookup_failed", postcode=payload.postcode, error=str(exc))

    item = item_repo.create(db, item)
    event_emitter.emit("item_created", item_id=item.id, name=item.name)
    return item


def list_items(db: Session) -> list[Item]:
    return item_repo.get_all(db)


def get_item(db: Session, item_id: int) -> Item | None:
    return item_repo.get_by_id(db, item_id)


def update_item(db: Session, item_id: int, payload: ItemUpdate) -> Item | None:
    data = payload.model_dump(exclude_unset=True, by_alias=False)
    # Serialise users list to JSON for storage
    if "users" in data and data["users"] is not None:
        data["users"] = json.dumps(data["users"])
    updated = item_repo.update(db, item_id, data)
    if updated:
        event_emitter.emit("item_updated", item_id=item_id)
    return updated


def delete_item(db: Session, item_id: int) -> bool:
    deleted = item_repo.delete(db, item_id)
    if deleted:
        event_emitter.emit("item_deleted", item_id=item_id)
    return deleted
