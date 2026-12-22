import asyncio, httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
BASE="http://127.0.0.1:8000"
async def main():
    token=httpx.post(BASE+"/api/eval/token",json={"diet":"nonveg","allergens":[],"city":"Bengaluru"}).json()["token"]
    async with streamablehttp_client(BASE+"/mcp",headers={"Authorization":f"Bearer {token}"}) as (r,w,_):
        async with ClientSession(r,w) as s:
            await s.initialize()
            async def call(name,**args):
                res=await s.call_tool(name,args); text=res.content[0].text
                print(name,"ERROR" if res.isError else "OK",text[:200]); return res,text
            await call("search_restaurants")
            await call("get_menu",restaurant_id="R001")
            await call("add_to_cart",dish_id="D0001")
            res,text=await call("preview_order")
            if not res.isError:
                import json
                await call("place_order",confirmation_id=json.loads(text)["confirmation_id"])
asyncio.run(main())
