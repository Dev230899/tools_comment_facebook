from enum import Enum
from pydantic import BaseModel, Field
from typing import Any, List
from datetime import datetime, timezone

class BaseData(BaseModel):
    class Config:
        allow_population_by_field_name = True

class CommentedPost(BaseData):
    commented_at: datetime = Field(default_factory=datetime.now(timezone.utc).date().isoformat() )
    comment_text: str

class FbCommentHistory(BaseData):
    post_url: str
    commented: List[CommentedPost]