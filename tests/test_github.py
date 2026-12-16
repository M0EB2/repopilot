from app import github


def test_sign_in(monkeypatch):
    replies = iter([
        {"device_code": "secret", "user_code": "AB-12", "verification_uri": "u"},
        {"error": "authorization_pending"},
        {"access_token": "t"},
        {"login": "octocat"},
    ])
    monkeypatch.setenv("GITHUB_CLIENT_ID", "id")
    monkeypatch.setattr(github, "call", lambda *a, **k: next(replies))
    assert "secret" not in str(github.start())
    assert github.poll() == {"login": None}
    assert github.poll() == {"login": "octocat"}
    github.session.clear()
