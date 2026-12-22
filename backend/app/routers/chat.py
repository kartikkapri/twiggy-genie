import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from ..auth import get_current_user
from ..agent import chat
router=APIRouter(prefix="/api")
class Msg(BaseModel): message:str; session_id:str="default"
@router.post("/chat")
async def post_chat(m:Msg,u=Depends(get_current_user)):
    async def events():
        try:
            async for event,data in chat(u.id,m.session_id,m.message):
                yield f"event: {event}\ndata: {json.dumps(data)}\n\n"
        except Exception as e:
            yield f"event: text\ndata: {json.dumps({'delta':f'Agent error: {e}'})}\n\nevent: done\ndata: {{}}\n\n"
    return StreamingResponse(events(),media_type="text/event-stream")
