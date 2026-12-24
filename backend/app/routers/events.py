import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select

from ..deps import CurrentUser
from ..models import Event
from ..schemas import EventOut

router = APIRouter(tags=["events"])

# ADR: docs/adr/0006-003-backend-core-sse-last-event-id-heartbeat.md
_EVENTS_PER_POLL = 50

# ADR: docs/adr/0006-003-backend-core-sse-last-event-id-heartbeat.md
_MAX_EVENT_ID_DIGITS = 19


# ADR: docs/adr/0006-003-backend-core-sse-last-event-id-heartbeat.md
def parse_last_event_id(raw: str | None) -> int | None:
    if raw is None:
        return None
    value = raw.strip()
    if (
        not value
        or len(value) > _MAX_EVENT_ID_DIGITS
        or not value.isascii()
        or not value.isdigit()
    ):
        return None
    return int(value)


# ADR: docs/adr/0006-003-backend-core-sse-last-event-id-heartbeat.md
def resolve_start_event_id(
    header_value: str | None,
    query_value: str | None,
    current_max: int,
) -> int:
    candidate = header_value if header_value is not None else query_value
    requested = parse_last_event_id(candidate)
    if requested is None:
        return current_max
    return min(requested, current_max)


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
# ADR: docs/adr/0006-003-backend-core-sse-last-event-id-heartbeat.md
@router.get("/events/stream")
async def stream_events(request: Request, _user: CurrentUser) -> StreamingResponse:
    settings = request.app.state.settings
    session_factory = request.app.state.session_factory
    header_value = request.headers.get("last-event-id")
    query_value = request.query_params.get("last_event_id")

    async def event_generator() -> AsyncIterator[str]:
        with session_factory() as session:
            current_max = int(session.scalar(select(func.max(Event.id))) or 0)
        last_id = resolve_start_event_id(header_value, query_value, current_max)
        yield (
            f"id: {last_id}\nevent: stream.connected\n"
            f"data: {json.dumps({'last_event_id': last_id})}\n\n"
        )
        loop = asyncio.get_running_loop()
        last_activity = loop.time()
        poll_seconds = settings.sse_poll_seconds
        heartbeat_seconds = settings.sse_heartbeat_seconds
        try:
            while not await request.is_disconnected():
                with session_factory() as session:
                    events = session.scalars(
                        select(Event)
                        .where(Event.id > last_id)
                        .order_by(Event.id)
                        .limit(_EVENTS_PER_POLL)
                    ).all()
                    payloads = [
                        (
                            event.id,
                            event.type,
                            EventOut.model_validate(event).model_dump_json(),
                        )
                        for event in events
                    ]
                if payloads:
                    for event_id, event_type, data in payloads:
                        last_id = event_id
                        yield f"id: {event_id}\nevent: {event_type}\ndata: {data}\n\n"
                    last_activity = loop.time()
                elif loop.time() - last_activity >= heartbeat_seconds:
                    yield ": heartbeat\n\n"
                    last_activity = loop.time()
                await asyncio.sleep(poll_seconds)
        except asyncio.CancelledError:
            return

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
