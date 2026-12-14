import pytest

from app.routers.gym_settings import get_db as gym_settings_get_db


@pytest.fixture(autouse=True)
def override_deps(client, db_session):
    from app.main import app

    def override():
        yield db_session

    app.dependency_overrides[gym_settings_get_db] = override
    yield
    app.dependency_overrides.clear()


def test_teacher_dashboard_visibility_defaults_to_all_gym_teachers(client, headers):
    response = client.get("/gym-settings/teacher-dashboard-visibility", headers=headers)

    assert response.status_code == 200
    assert response.json()["teacher_dashboard_visibility"] == "all_gym_teachers"


def test_admin_can_update_teacher_dashboard_visibility(client, headers):
    response = client.put(
        "/gym-settings/teacher-dashboard-visibility",
        headers=headers,
        json={"teacher_dashboard_visibility": "rostered_teachers_only"},
    )

    assert response.status_code == 200
    assert response.json()["teacher_dashboard_visibility"] == "rostered_teachers_only"


def test_branding_rejects_unapproved_logo_url(client, headers):
    response = client.put(
        "/gym-settings/branding/active",
        headers=headers,
        json={
            "primary_color": "#111827",
            "secondary_color": "#374151",
            "accent_color": "#f59e0b",
            "background_color": "#f8fafc",
            "foreground_color": "#111827",
            "logo_asset_url": "http://unsafe.example/logo.png",
        },
    )

    assert response.status_code == 422
