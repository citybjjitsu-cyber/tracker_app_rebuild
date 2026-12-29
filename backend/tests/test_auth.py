from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from passlib.context import CryptContext

from tests.conftest import STAFF_UUID, PINLESS_UUID, STAFF_PASSWORD
from app import models
from app.auth.config import COOKIE_SECURE
from app.auth.jwt_utils import hash_token

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def test_login_valid_staff(client):
    response = client.post(
        "/auth/login",
        json={"email": "staff@test.com", "password": STAFF_PASSWORD},
    )
    assert response.status_code == 200
    data = response.json()
    assert "user" in data
    assert "roles" in data
    assert "csrf_token" in data
    assert data["user"]["email"] == "staff@test.com"


def test_native_login_returns_bearer_tokens_without_changing_cookie_flow(client):
    response = client.post(
        "/auth/login",
        json={"email": "staff@test.com", "password": STAFF_PASSWORD},
        headers={"X-Client-Platform": "capacitor"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["token_type"] == "bearer"
    assert "set-cookie" not in response.headers


def test_login_sets_scoped_secure_auth_cookies(client):
    response = client.post(
        "/auth/login",
        json={"email": "staff@test.com", "password": STAFF_PASSWORD},
    )

    assert response.status_code == 200
    cookies = response.headers["set-cookie"]
    assert "access_token=" in cookies
    assert "refresh_token=" in cookies
    assert "csrf_token=" in cookies
    assert "access_token=" in cookies and "Path=/" in cookies
    assert "refresh_token=" in cookies and "Path=/auth/refresh" in cookies
    assert "HttpOnly" in cookies
    assert "SameSite=Lax" in cookies
    if COOKIE_SECURE:
        assert "Secure" in cookies
    else:
        assert "Secure" not in cookies


def test_login_invalid_password(client):
    response = client.post(
        "/auth/login",
        json={"email": "staff@test.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials"


def test_login_nonexistent_email(client):
    response = client.post(
        "/auth/login",
        json={"email": "nobody@test.com", "password": "password123"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials"


def test_teacher_login_with_teacher_credentials(client, db_session):
    teacher_role = db_session.query(models.Role).filter(models.Role.name == "Teacher").first()
    db_session.add(models.UserRole(user_uuid=STAFF_UUID, role_id=teacher_role.id, is_current=True))
    db_session.commit()

    response = client.post(
        "/auth/teacher-login",
        json={"email": "staff@test.com", "password": STAFF_PASSWORD},
    )
    assert response.status_code == 200
    data = response.json()
    assert "user" in data
    assert "csrf_token" in data


def test_teacher_login_with_student_credentials(client):
    response = client.post(
        "/auth/teacher-login",
        json={"email": "student@test.com", "password": "password123"},
    )
    assert response.status_code == 403
    assert "Teacher role required" in response.json()["detail"]


def test_teacher_login_invalid_password(client):
    response = client.post(
        "/auth/teacher-login",
        json={"email": "staff@test.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials"


def test_me_authenticated(client, headers):
    response = client.get("/auth/me", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "user" in data
    assert "roles" in data


def test_me_unauthenticated(client):
    response = client.get("/auth/me")
    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


def test_csrf_token(client):
    response = client.get("/auth/csrf-token")
    assert response.status_code == 200
    assert "csrf_token" in response.json()


def test_logout_authenticated(client, headers):
    response = client.post("/auth/logout", headers=headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Logged out successfully"


def test_logout_clears_cookies(client):
    login_resp = client.post(
        "/auth/login",
        json={"email": "staff@test.com", "password": STAFF_PASSWORD},
    )
    assert login_resp.status_code == 200
    csrf_token = login_resp.json()["csrf_token"]

    response = client.post("/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert response.status_code == 200
    assert response.json()["message"] == "Logged out successfully"


def test_logout_all(client):
    login_resp = client.post(
        "/auth/login",
        json={"email": "staff@test.com", "password": STAFF_PASSWORD},
    )
    assert login_resp.status_code == 200
    csrf_token = login_resp.json()["csrf_token"]

    response = client.post("/auth/logout-all", headers={"X-CSRF-Token": csrf_token})
    assert response.status_code == 200
    assert response.json()["message"] == "Logged out from all devices"


def test_refresh_token(client):
    login_resp = client.post(
        "/auth/login",
        json={"email": "staff@test.com", "password": STAFF_PASSWORD},
    )
    assert login_resp.status_code == 200
    csrf_token = login_resp.json()["csrf_token"]

    response = client.post("/auth/refresh", headers={"X-CSRF-Token": csrf_token})
    assert response.status_code == 200
    data = response.json()
    assert "user" in data
    assert "csrf_token" in data


def test_native_refresh_rotates_and_returns_both_tokens(client):
    login_response = client.post(
        "/auth/login",
        json={"email": "staff@test.com", "password": STAFF_PASSWORD},
        headers={"X-Client-Platform": "capacitor"},
    )
    tokens = login_response.json()

    response = client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
        headers={"X-Client-Platform": "capacitor"},
    )
    assert response.status_code == 200
    refreshed = response.json()
    assert refreshed["access_token"] != tokens["access_token"]
    assert refreshed["refresh_token"] != tokens["refresh_token"]

    old_token_response = client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
        headers={"X-Client-Platform": "capacitor"},
    )
    assert old_token_response.status_code == 401


def test_native_logout_revokes_bearer_access_token(client):
    login_response = client.post(
        "/auth/login",
        json={"email": "staff@test.com", "password": STAFF_PASSWORD},
        headers={"X-Client-Platform": "capacitor"},
    )
    tokens = login_response.json()
    bearer_headers = {
        "Authorization": f"Bearer {tokens['access_token']}",
        "X-Client-Platform": "capacitor",
    }

    assert client.get("/auth/me", headers=bearer_headers).status_code == 200
    assert client.post("/auth/logout", headers=bearer_headers).status_code == 200
    assert client.get("/auth/me", headers=bearer_headers).status_code == 401


def test_send_invite(client, headers):
    with patch("app.routers.auth.send_invite_email", return_value=True):
        response = client.post(
            "/auth/send-invite",
            json={
                "email": "newuser@test.com",
                "first_name": "New",
                "last_name": "User",
            },
            headers=headers,
        )
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "expires_at" in data


def test_send_invite_is_persisted_when_email_delivery_fails(client, headers, db_session):
    with patch("app.routers.auth.send_invite_email", return_value=False):
        response = client.post(
            "/auth/send-invite",
            json={
                "email": "delivery-failed@test.com",
                "first_name": "Delivery",
                "last_name": "Failed",
            },
            headers=headers,
        )

    assert response.status_code == 200
    assert response.json()["message"] == "Invite created but email delivery failed"
    invite = db_session.query(models.InviteToken).one()
    user = db_session.query(models.User).filter(models.User.user_uuid == invite.user_uuid).one()
    assert user.email == "delivery-failed@test.com"
    assert invite.consumed_at is None


def test_list_invites_returns_pending_invites(client, headers, db_session):
    with patch("app.routers.auth.send_invite_email", return_value=False):
        client.post(
            "/auth/send-invite",
            json={
                "email": "pending@test.com",
                "first_name": "Pending",
                "last_name": "User",
            },
            headers=headers,
        )

    response = client.get("/admin/invites", headers=headers)

    assert response.status_code == 200
    assert response.json()[0]["user_email"] == "pending@test.com"


def test_list_invites_hides_expired_and_consumed_invites(client, headers, db_session):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    expired_user = models.User(
        user_uuid="expired-invite-user-0000-0000-000000000001",
        email="expired@test.com",
        first_name="Expired",
        last_name="User",
        is_current=True,
    )
    consumed_user = models.User(
        user_uuid="consumed-invite-user-0000-0000-000000000002",
        email="consumed@test.com",
        first_name="Consumed",
        last_name="User",
        is_current=True,
    )
    db_session.add_all([expired_user, consumed_user])
    db_session.flush()
    db_session.add_all(
        [
            models.InviteToken(
                token_hash="expired-token-hash",
                user_uuid=expired_user.user_uuid,
                expires_at=now - timedelta(minutes=1),
            ),
            models.InviteToken(
                token_hash="consumed-token-hash",
                user_uuid=consumed_user.user_uuid,
                expires_at=now + timedelta(hours=1),
                consumed_at=now,
            ),
        ]
    )
    db_session.commit()

    response = client.get("/admin/invites", headers=headers)

    assert response.status_code == 200
    assert response.json() == []


def test_test_email_returns_gateway_error_when_delivery_fails(client, headers):
    with patch("app.routers.admin.send_test_email", return_value=False):
        response = client.post(
            "/admin/test-email",
            json={"email": "recipient@test.com"},
            headers=headers,
        )

    assert response.status_code == 502
    assert "SMTP not configured or failed" in response.json()["detail"]


def test_send_invite_requires_admin(client):
    login_resp = client.post(
        "/auth/login",
        json={"email": "student@test.com", "password": "password123"},
    )
    assert login_resp.status_code == 200
    csrf_token = login_resp.json()["csrf_token"]

    response = client.post(
        "/auth/send-invite",
        json={
            "email": "newuser@test.com",
            "first_name": "New",
            "last_name": "User",
        },
        headers={"X-CSRF-Token": csrf_token},
    )
    assert response.status_code == 403
    assert "Admin or Lite-Admin" in response.json()["detail"]


def test_validate_invite(client, db_session):
    raw_token = "test-validate-token-123"
    token_hash_val = hash_token(raw_token)

    invite = models.InviteToken(
        token_hash=token_hash_val,
        user_uuid=PINLESS_UUID,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=7),
        sent_count=1,
    )
    db_session.add(invite)
    db_session.commit()

    response = client.get(f"/auth/invite?token={raw_token}")
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
    assert data["email"] == "pinless@test.com"
    assert data["first_name"] == "Pinless"


def test_validate_invite_invalid_token(client):
    response = client.get("/auth/invite?token=nonexistent-token")
    assert response.status_code == 404
    assert "Invalid invite token" in response.json()["detail"]


def test_validate_invite_consumed(client, db_session):
    raw_token = "test-consumed-token-123"
    token_hash_val = hash_token(raw_token)

    invite = models.InviteToken(
        token_hash=token_hash_val,
        user_uuid=PINLESS_UUID,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=7),
        consumed_at=datetime.now(timezone.utc).replace(tzinfo=None),
        sent_count=1,
    )
    db_session.add(invite)
    db_session.commit()

    response = client.get(f"/auth/invite?token={raw_token}")
    assert response.status_code == 400
    assert "already used" in response.json()["detail"]


def test_validate_invite_expired(client, db_session):
    raw_token = "test-expired-token-123"
    token_hash_val = hash_token(raw_token)

    invite = models.InviteToken(
        token_hash=token_hash_val,
        user_uuid=PINLESS_UUID,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1),
        sent_count=1,
    )
    db_session.add(invite)
    db_session.commit()

    response = client.get(f"/auth/invite?token={raw_token}")
    assert response.status_code == 400
    assert "expired" in response.json()["detail"]


def test_accept_invite(client, db_session):
    raw_token = "test-accept-token-456"
    token_hash_val = hash_token(raw_token)

    invite = models.InviteToken(
        token_hash=token_hash_val,
        user_uuid=PINLESS_UUID,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=7),
        sent_count=1,
    )
    db_session.add(invite)
    db_session.commit()

    response = client.post(
        "/auth/accept-invite",
        json={
            "token": raw_token,
            "password": "NewPass1!",
            "pin": "5678",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Account set up successfully"

    user = db_session.query(models.User).filter(models.User.user_uuid == PINLESS_UUID).first()
    assert user.password_hash is not None
    assert user.pin_hash is not None
    assert pwd_context.verify("NewPass1!", user.password_hash)
    assert pwd_context.verify("5678", user.pin_hash)

    db_session.refresh(invite)
    assert invite.consumed_at is not None


def test_accept_invite_then_login(client, db_session):
    raw_token = "test-accept-then-login-token"
    token_hash_val = hash_token(raw_token)

    invite = models.InviteToken(
        token_hash=token_hash_val,
        user_uuid=PINLESS_UUID,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=7),
        sent_count=1,
    )
    db_session.add(invite)
    db_session.commit()

    accept_resp = client.post(
        "/auth/accept-invite",
        json={
            "token": raw_token,
            "password": "LoginTest1!",
            "pin": "1234",
        },
    )
    assert accept_resp.status_code == 200

    user = db_session.query(models.User).filter(models.User.user_uuid == PINLESS_UUID).first()
    assert pwd_context.verify("LoginTest1!", user.password_hash)

    login_resp = client.post(
        "/auth/login",
        json={"email": user.email, "password": "LoginTest1!"},
    )
    assert login_resp.status_code == 200
    data = login_resp.json()
    assert "user" in data
    assert "roles" in data
    assert data["user"]["user_uuid"] == PINLESS_UUID


def test_accept_invite_consumed(client, db_session):
    raw_token = "test-accept-consumed-456"
    token_hash_val = hash_token(raw_token)

    invite = models.InviteToken(
        token_hash=token_hash_val,
        user_uuid=PINLESS_UUID,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=7),
        consumed_at=datetime.now(timezone.utc).replace(tzinfo=None),
        sent_count=1,
    )
    db_session.add(invite)
    db_session.commit()

    response = client.post(
        "/auth/accept-invite",
        json={
            "token": raw_token,
            "password": "NewPass1!",
            "pin": "5678",
        },
    )
    assert response.status_code == 400
    assert "already used" in response.json()["detail"]


def test_accept_invite_expired(client, db_session):
    raw_token = "test-accept-expired-456"
    token_hash_val = hash_token(raw_token)

    invite = models.InviteToken(
        token_hash=token_hash_val,
        user_uuid=PINLESS_UUID,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1),
        sent_count=1,
    )
    db_session.add(invite)
    db_session.commit()

    response = client.post(
        "/auth/accept-invite",
        json={
            "token": raw_token,
            "password": "NewPass1!",
            "pin": "5678",
        },
    )
    assert response.status_code == 400
    assert "expired" in response.json()["detail"]


def test_forgot_password(client, db_session):
    with patch("app.routers.auth.send_password_reset_email"):
        response = client.post(
            "/auth/forgot-password",
            json={"email": "staff@test.com"},
        )
    assert response.status_code == 200
    assert "reset link has been sent" in response.json()["message"]


def test_forgot_password_nonexistent_email(client):
    response = client.post(
        "/auth/forgot-password",
        json={"email": "nonexistent@test.com"},
    )
    assert response.status_code == 200
    assert "reset link has been sent" in response.json()["message"]


def test_forgot_pin(client, db_session):
    with patch("app.routers.auth.send_pin_reset_email"):
        response = client.post(
            "/auth/forgot-pin",
            json={"email": "staff@test.com"},
        )
    assert response.status_code == 200
    assert "reset link has been sent" in response.json()["message"]


def test_forgot_pin_nonexistent_email(client):
    response = client.post(
        "/auth/forgot-pin",
        json={"email": "nonexistent@test.com"},
    )
    assert response.status_code == 200
    assert "reset link has been sent" in response.json()["message"]


def test_reset_password(client, db_session):
    raw_token = "test-reset-password-token"
    token_hash_val = hash_token(raw_token)

    reset = models.ResetToken(
        token_hash=token_hash_val,
        user_uuid=STAFF_UUID,
        purpose="password",
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=1),
    )
    db_session.add(reset)
    db_session.commit()

    response = client.post(
        "/auth/reset-password",
        json={
            "token": raw_token,
            "password": "NewPassword1!",
        },
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Password reset successfully"

    user = db_session.query(models.User).filter(models.User.user_uuid == STAFF_UUID).first()
    assert pwd_context.verify("NewPassword1!", user.password_hash)


def test_reset_password_invalid_token(client):
    response = client.post(
        "/auth/reset-password",
        json={
            "token": "invalid-token",
            "password": "NewPassword1!",
        },
    )
    assert response.status_code == 400
    assert "Invalid or expired reset token" in response.json()["detail"]


def test_reset_pin(client, db_session):
    raw_token = "test-reset-pin-token"
    token_hash_val = hash_token(raw_token)

    reset = models.ResetToken(
        token_hash=token_hash_val,
        user_uuid=STAFF_UUID,
        purpose="pin",
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=1),
    )
    db_session.add(reset)
    db_session.commit()

    response = client.post(
        "/auth/reset-pin",
        json={
            "token": raw_token,
            "pin": "9999",
        },
    )
    assert response.status_code == 200
    assert response.json()["message"] == "PIN reset successfully"

    user = db_session.query(models.User).filter(models.User.user_uuid == STAFF_UUID).first()
    assert pwd_context.verify("9999", user.pin_hash)


def test_reset_pin_invalid_token(client):
    response = client.post(
        "/auth/reset-pin",
        json={
            "token": "invalid-token",
            "pin": "9999",
        },
    )
    assert response.status_code == 400
    assert "Invalid or expired reset token" in response.json()["detail"]
