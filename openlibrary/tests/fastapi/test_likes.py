from unittest.mock import patch

import pytest

from openlibrary.fastapi.auth import AuthenticatedUser, get_authenticated_user

COUNT = {"likes": 3, "dislikes": 1}


@pytest.mark.parametrize("url", ["/api/likes", "/api/likes?key="])
def test_missing_key(fastapi_client, url):
    assert fastapi_client.get(url).status_code == 400


def test_anonymous(fastapi_client):
    with patch("openlibrary.core.likes.Likes.get_count", return_value=COUNT), patch("openlibrary.core.likes.Likes.patron_liked") as patron_liked:
        response = fastapi_client.get("/api/likes", params={"key": "/works/OL1W"})
    assert response.json() == {**COUNT, "patron_liked": False}
    patron_liked.assert_not_called()


def test_logged_in(fastapi_client, monkeypatch):
    user = AuthenticatedUser(username="testuser", user_key="/people/testuser", timestamp="2026-01-01T00:00:00")
    monkeypatch.setitem(fastapi_client.app.dependency_overrides, get_authenticated_user, lambda: user)
    with (
        patch("openlibrary.core.likes.Likes.get_count", return_value=COUNT),
        patch("openlibrary.core.likes.Likes.patron_liked", return_value=True) as patron_liked,
    ):
        response = fastapi_client.get("/api/likes", params={"key": "/works/OL1W"})
    assert response.json() == {**COUNT, "patron_liked": True}
    patron_liked.assert_called_once_with("testuser", "/works/OL1W")


def test_patron_likes_logged_out(fastapi_client):
    assert fastapi_client.get("/api/patron/likes").status_code == 401


def test_patron_likes_ignores_username(fastapi_client, mock_authenticated_user):
    with patch("openlibrary.core.likes.Likes.get_for_patron", return_value=[]) as get_for_patron:
        response = fastapi_client.get("/api/patron/likes?username=someone_else")
    assert response.status_code == 200
    get_for_patron.assert_called_once_with(mock_authenticated_user.username, 50, 0)


@pytest.mark.parametrize("query", ["limit=abc", "offset=-1"])
def test_patron_likes_bad_input(fastapi_client, mock_authenticated_user, query):
    assert fastapi_client.get(f"/api/patron/likes?{query}").status_code == 400


def test_patron_likes_limit_is_capped(fastapi_client, mock_authenticated_user):
    with patch("openlibrary.core.likes.Likes.get_for_patron", return_value=[]) as get_for_patron:
        response = fastapi_client.get("/api/patron/likes?limit=999")
    assert response.json() == []
    get_for_patron.assert_called_once_with("testuser", 200, 0)
