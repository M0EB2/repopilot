"""GitHub sign-in using the device flow, which needs no client secret."""
import json
import os
import urllib.parse
import urllib.request

# One local user: the token stays in memory and is gone when the server stops.
session: dict = {}
# A Client ID is public. Forks can override it with their own.
CLIENT_ID = os.getenv("GITHUB_CLIENT_ID") or "Ov23liF8rVUWH7HA5T1a"


def call(url: str, data: dict | None = None, token: str | None = None):
    headers = {"Accept": "application/json", "User-Agent": "RepoPilot"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = urllib.parse.urlencode(data).encode() if data else None
    with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=20) as response:
        return json.load(response)


def start() -> dict:
    client_id = CLIENT_ID
    reply = call("https://github.com/login/device/code", {"client_id": client_id, "scope": "public_repo"})
    if "device_code" not in reply:
        raise RuntimeError(reply.get("error_description", "GitHub refused the sign-in."))
    session.clear()
    session["device_code"] = reply["device_code"]  # never sent to the browser
    return {"code": reply["user_code"], "url": reply["verification_uri"], "interval": reply.get("interval", 5)}


def poll() -> dict:
    if "device_code" not in session:
        raise RuntimeError("Start the sign-in again.")
    reply = call("https://github.com/login/oauth/access_token", {
        "client_id": CLIENT_ID, "device_code": session["device_code"],
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code"})
    if "access_token" in reply:
        token = reply["access_token"]
        session.clear()
        user = call("https://api.github.com/user", token=token)
        avatar = user.get("avatar_url") or ""
        session.update(token=token, login=user["login"], name=user.get("name"),
                       avatar=avatar if avatar.startswith("https://avatars.githubusercontent.com/") else "",
                       url=f"https://github.com/{user['login']}")
    elif reply.get("error") == "slow_down":
        return {"login": None, "interval": reply.get("interval", 10)}
    elif reply.get("error") != "authorization_pending":
        session.clear()
        raise RuntimeError(reply.get("error_description", "Sign-in failed."))
    return {"login": session.get("login")}


def repos() -> list[dict]:
    if "token" not in session:
        raise RuntimeError("Sign in with GitHub first.")
    found = call("https://api.github.com/user/repos?visibility=public&sort=updated&per_page=50",
                 token=session["token"])
    return [{"name": r["full_name"], "url": r["html_url"]} for r in found]
