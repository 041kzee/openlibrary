import json

import web

from infogami.utils import delegate
from openlibrary.core.likes import Likes
from openlibrary.utils.request_context import site


class likes_control(delegate.page):
    path = "/api/like"

    def POST(self):
        user = site.get().get_user()
        if not user:
            raise web.unauthorized()
        data = json.loads(web.data())
        key = data.get("key")
        if not key:
            raise web.badrequest("key is required")
        value = data.get("value", 1)
        username = user.key.split("/")[-1]
        try:
            Likes.like(username, key, value)
        except ValueError as e:
            raise web.badrequest(str(e))

        return delegate.RawText(json.dumps({"key": key, "value": value}))

    def DELETE(self):
        user = site.get().get_user()
        if not user:
            raise web.unauthorized()
        data = json.loads(web.data())
        key = data.get("key")
        if not key:
            raise web.badrequest("key is required")
        username = user.key.split("/")[-1]
        Likes.unlike(username, key)
        return delegate.RawText(
            json.dumps(
                {
                    "key": key,
                }
            )
        )
