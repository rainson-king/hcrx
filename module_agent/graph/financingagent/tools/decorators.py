from typing import Callable, Any, Dict


def tools(func=None, *, name: str = None, description: str = None, schema: Any = None, metadata: Dict = None):
    def decorator(f):
        f.tool_metadata = {
            'name': name or f.__name__,
            'description': description or f.__doc__,
            'schema': schema,
            'metadata': metadata or {}
        }
        return f

    if func is None:
        return decorator
    return decorator(func)


class Tools:
    def __init__(self, func, name: str, description: str, schema: Any, metadata: Dict):
        self.func = func
        self.name = name
        self.description = description
        self.schema = schema
        self.metadata = metadata

    async def invoke(self, input_data: Any, options: Any) -> Any:
        return await self.func(input_data, options)