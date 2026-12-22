from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import JSONResponse, FileResponse
from .db import Base, engine
from . import models
from .mcp_server import mcp, BearerAuth
from .routers import auth, commerce, chat
mcp_app=mcp.streamable_http_app()
@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    async with mcp.session_manager.run(): yield
app=FastAPI(title="Twiggy Genie",lifespan=lifespan)
app.add_middleware(BearerAuth)
for m in (auth,commerce,chat): app.include_router(m.router)
@app.exception_handler(ValueError)
async def bad(_,e): return JSONResponse({"detail":str(e)},400)
@app.get("/")
def home(): return FileResponse(Path(__file__).resolve().parents[1]/"static/index.html")
app.mount("/",mcp_app)
