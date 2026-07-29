from dataclasses import dataclass
from typing import Callable, Any, Optional

Resource = dict[str, Any]

@dataclass(frozen=True)
class ResourceHandler:
    format: str
    fetch: Callable[[Optional[str]], list[Resource]]
    start: Callable[[list[Resource]], list[Resource]]
    stop: Callable[[list[Resource]], list[Resource]]
    tag: Callable[[list[Resource], str], list[Resource]]
    to_list: Callable[[list[Resource]], list[dict]]

