import asyncio
import json
import logging
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from app.agent.genie import run_turn
from app.auth.security import bearer, current_user
from app.models import User

router = APIRouter(prefix='/api/chat', tags=['Genie'])
logger = logging.getLogger(__name__)
# Single-process development store. Never store bearer tokens in history.
conversations = {}


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: UUID | None = None


@router.post('')
async def chat(body: ChatRequest, user: User = Depends(current_user), credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    cid = str(body.conversation_id or uuid4())
    key = (str(user.id), cid)
    if body.conversation_id and key not in conversations:
        raise HTTPException(404, 'Conversation not found')
    state = conversations.setdefault(key, {'history': [], 'pending': None, 'lock': asyncio.Lock()})
    profile = {'diet': user.diet, 'allergens': user.allergens, 'city': user.city, 'budget': user.budget_paise / 100}
    token = credentials.credentials

    async def stream():
        queue = asyncio.Queue()

        async def emit(event, data):
            await queue.put((event, data))

        async def work():
            async with state['lock']:
                try:
                    pending = state['pending']
                    state['pending'] = None
                    answer, pending = await run_turn(token, profile, state['history'][-20:], pending, body.message, emit)
                    state['pending'] = pending
                    state['history'].extend([{'role': 'user', 'content': body.message}, {'role': 'assistant', 'content': answer}])
                    pending_kind = (
                        'alternatives'
                        if pending and pending.get('kind') == 'alternatives'
                        else 'confirmation' if pending else None
                    )

                    await emit('message', {
                        'content': answer,
                        'awaiting_confirmation': pending_kind == 'confirmation',
                        'pending_kind': pending_kind,
                    })
                except Exception:
                    logger.exception('Genie turn failed')
                    await emit('error', {'message': 'Genie could not finish this request. Check your cart or latest order before retrying.'})
                finally:
                    await emit('done', {})

        yield f"event: conversation\ndata: {json.dumps({'conversation_id': cid})}\n\n"
        task = asyncio.create_task(work())
        try:
            while True:
                try:
                    event, data = await asyncio.wait_for(queue.get(), timeout=15)
                except TimeoutError:
                    yield ': heartbeat\n\n'
                    continue
                yield f'event: {event}\ndata: {json.dumps(data, default=str)}\n\n'
                if event == 'done':
                    break
        finally:
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    return StreamingResponse(stream(), media_type='text/event-stream', headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})
