from unittest.mock import patch
from urllib.parse import quote

import pytest

from openlibrary.accounts.model import generate_hash
from openlibrary.config import LOGIN_COOKIE_NAME

COUNT = {"likes": 3, "dislikes": 1}


@pytest.mark.parametrize("url", ["/api/likes", "/api/likes?key="])
def test_missing_key(fastapi_client, url):
    response = fastapi_client.get(url)
    assert response.status_code == 400
    assert response.json() == {"detail": "key is required"}


@pytest.mark.parametrize("url", ["/api/likes", "/api/likes.json"])
def test_anonymous(fastapi_client, url):
    with patch("openlibrary.core.likes.Likes.get_count", return_value=COUNT), patch("openlibrary.core.likes.Likes.patron_liked") as patron_liked:
        response = fastapi_client.get(url, params={"key": "/works/OL1W"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {**COUNT, "patron_liked": False}
    patron_liked.assert_not_called()


@pytest.mark.parametrize("url", ["/api/likes", "/api/likes.json"])
def test_head(fastapi_client, url):
    with patch("openlibrary.core.likes.Likes.get_count", return_value=COUNT):
        response = fastapi_client.head(url, params={"key": "/works/OL1W"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.content == b""


@pytest.mark.parametrize("liked", [True, False])
def test_logged_in(fastapi_client, mock_optional_authenticated_user, liked):
    with (
        patch("openlibrary.core.likes.Likes.get_count", return_value=COUNT),
        patch("openlibrary.core.likes.Likes.patron_liked", return_value=liked) as patron_liked,
    ):
        response = fastapi_client.get("/api/likes", params={"key": "/works/OL1W"})
    assert response.json() == {**COUNT, "patron_liked": liked}
    patron_liked.assert_called_once_with(mock_optional_authenticated_user.username, "/works/OL1W")


def test_signed_session_cookie(fastapi_client):
    session = "/people/reader,2026-01-01T00:00:00"
    signature = generate_hash("test-secret", session)
    cookie = quote(f"{session},{signature}")
    with (
        patch("openlibrary.fastapi.auth.get_secret_key", return_value="test-secret"),
        patch("openlibrary.core.likes.Likes.get_count", return_value=COUNT),
        patch("openlibrary.core.likes.Likes.patron_liked", return_value=True) as patron_liked,
    ):
        response = fastapi_client.get("/api/likes.json", params={"key": "/works/OL1W"}, headers={"Cookie": f"{LOGIN_COOKIE_NAME}={cookie}"})
    assert response.json() == {**COUNT, "patron_liked": True}
    patron_liked.assert_called_once_with("reader", "/works/OL1W")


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
