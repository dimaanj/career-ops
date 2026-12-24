import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select

from ..deps import CurrentUser
from ..models import Event
from ..schemas import EventOut

router = APIRouter(tags=["events"])


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
@router.get("/events/stream")
async def stream_events(request: Request, _user: CurrentUser) -> StreamingResponse:
    session_factory = request.app.state.session_factory

    async def event_generator():
        with session_factory() as session:
            last_id = int(session.scalar(select(func.max(Event.id))) or 0)
        yield f"id: {last_id}\nevent: stream.connected\ndata: {{\"last_event_id\": {last_id}}}\n\n"
        ticks = 0
        while True:
            if await request.is_disconnected():
                break
            with session_factory() as session:
                events = session.scalars(
                    select(Event).where(Event.id > last_id).order_by(Event.id).limit(50)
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
                    last_id = max(last_id, event_id)
                    yield f"id: {event_id}\nevent: {event_type}\ndata: {data}\n\n"
            else:
                ticks += 1
                if ticks % 15 == 0:
                    yield ": heartbeat\n\n"
            await asyncio.sleep(1)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
