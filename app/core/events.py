"""Application-wide async event emitter using pyee.

Uses AsyncIOEventEmitter so that listeners are scheduled as asyncio tasks,
running independently of the main request flow.  This satisfies the
requirement to manage asynchronous tasks via pub/sub.
"""

import asyncio
import logging

from pyee.asyncio import AsyncIOEventEmitter

logger = logging.getLogger(__name__)

event_emitter = AsyncIOEventEmitter()


# ── Built-in async listeners ────────────────────────────────────────────────
# Each listener runs as a separate asyncio task — it does NOT block the
# request that emitted the event.


@event_emitter.on("item_created")
async def _on_item_created(item_id: int, name: str) -> None:
    logger.info("Event item_created: id=%s name='%s'", item_id, name)
    # Simulate async downstream work (e.g. send welcome email, sync to CRM)
    await asyncio.sleep(0)
    # TODO: integrate real async tasks here


@event_emitter.on("item_updated")
async def _on_item_updated(item_id: int) -> None:
    logger.info("Event item_updated: id=%s", item_id)
    await asyncio.sleep(0)


@event_emitter.on("item_deleted")
async def _on_item_deleted(item_id: int) -> None:
    logger.info("Event item_deleted: id=%s", item_id)
    await asyncio.sleep(0)


@event_emitter.on("geo_lookup_failed")
async def _on_geo_lookup_failed(postcode: str, error: str) -> None:
    logger.warning("Event geo_lookup_failed: postcode=%s error='%s'", postcode, error)
    await asyncio.sleep(0)
