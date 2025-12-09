import json

from utils.websokct_utils import datetime_serializer


async def sse_data(msg:str|dict,event:str=None):
    if isinstance(msg, dict):
        msg=json.dumps(msg, default=datetime_serializer)
    return f"data: {msg}\n\n" if not event else f"event: {event}\ndata: {msg}\n\n"
