from typing import List, Optional, Dict, Any
from typing_extensions import TypedDict, Annotated
from pydantic import BaseModel, Field

class Video(BaseModel):
    id: str
    uploader: str
    title: str
    description: str
    tags: Optional[List[str]]
