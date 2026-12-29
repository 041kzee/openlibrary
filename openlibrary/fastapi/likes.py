"""
FastAPI endpoints for likes.
"""

from __future__ import annotations

import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from openlibrary.core.likes import Likes
from openlibrary.fastapi.auth import AuthenticatedUser, get_authenticated_user, require_authenticated_user

router = APIRouter()

MAX_LIMIT = 200


class LikesResponse(BaseModel):
    likes: int
    dislikes: int
    patron_liked: bool


@router.get("/api/likes", response_model=LikesResponse)
@router.get("/api/likes.json", response_model=LikesResponse)
@router.head("/api/likes", include_in_schema=False)
@router.head("/api/likes.json", include_in_schema=False)
def get_likes(
    user: Annotated[AuthenticatedUser | None, Depends(get_authenticated_user)],
    key: str = "",
) -> LikesResponse:
    """Get the like and dislike counts for a key."""
    if not key:
        raise HTTPException(status_code=400, detail="key is required")
    count = Likes.get_count(key)
    patron_liked = Likes.patron_liked(user.username, key) if user else False
    return LikesResponse(likes=count["likes"], dislikes=count["dislikes"], patron_liked=patron_liked)


@router.get("/api/patron/likes")
def get_patron_likes(
    user: Annotated[AuthenticatedUser, Depends(require_authenticated_user)],
    limit: str = "50",
    offset: str = "0",
) -> Response:
    """Get the logged-in patron's likes."""
    try:
        limit_number = int(limit)
        offset_number = int(offset)
    except ValueError:
        raise HTTPException(status_code=400, detail="limit and offset must be integers")
    if limit_number < 0 or offset_number < 0:
        raise HTTPException(status_code=400, detail="limit and offset must not be negative")
    likes = Likes.get_for_patron(user.username, min(limit_number, MAX_LIMIT), offset_number)
    # default=str keeps dates in the same format as the web.py response
    return Response(json.dumps(list(likes), default=str), media_type="application/json")
