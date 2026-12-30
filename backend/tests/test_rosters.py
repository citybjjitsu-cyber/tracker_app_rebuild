from datetime import date

from app import models


def _add_teacher(db_session, teacher_uuid="teacher-uuid-0000-0000-000000000004", first_name="Roster"):
    db_session.add(
        models.User(
            user_uuid=teacher_uuid,
            first_name=first_name,
            last_name="Teacher",
            email=f"{teacher_uuid}@test.com",
            rank="Black",
            is_current=True,
        )
    )
    membership = models.GymMembership(
        user_uuid=teacher_uuid,
        gym_id=1,
        status="active",
        is_primary=True,
    )
    db_session.add(membership)
    db_session.flush()
    teacher_role = db_session.query(models.Role).filter(models.Role.name == "Teacher").first()
    db_session.add(
        models.GymRoleAssignment(
            membership_id=membership.id,
            role_id=teacher_role.id,
            status="active",
        )
    )
    db_session.commit()
    return teacher_uuid


def test_create_and_list_roster(client, headers, db_session):
    teacher_uuid = _add_teacher(db_session)
    response = client.post(
        "/class-teacher-rosters/",
        headers=headers,
        json={
            "class_id": 1,
            "teacher_uuid": teacher_uuid,
            "start_date": "2026-01-01",
            "assignment_role": "primary",
            "priority": 1,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["gym_id"] == 1
    assert data["teacher_uuid"] == teacher_uuid
    assert data["teacher"]["first_name"] == "Roster"

    listed = client.get("/class-teacher-rosters/", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_roster_rejects_teacher_without_active_role(client, headers, db_session):
    teacher_uuid = "student-uuid-0000-0000-000000000002"
    response = client.post(
        "/class-teacher-rosters/",
        headers=headers,
        json={"class_id": 1, "teacher_uuid": teacher_uuid},
    )
    assert response.status_code == 400
    assert "Teacher role" in response.json()["detail"]


def test_teacher_directory_uses_active_scoped_role_not_rank(client, headers, db_session):
    teacher_uuid = _add_teacher(db_session)
    teacher = db_session.query(models.User).filter(models.User.user_uuid == teacher_uuid).first()
    teacher.rank = "White"
    db_session.commit()

    response = client.get("/users/teachers", headers=headers)

    assert response.status_code == 200
    assert [item["user_uuid"] for item in response.json()] == [teacher_uuid]


def test_weekly_schedule_resolves_roster_teacher(client, headers, db_session):
    teacher_uuid = _add_teacher(db_session)
    db_session.add(
        models.ClassTeacherRoster(
            gym_id=1,
            class_id=1,
            teacher_uuid=teacher_uuid,
            start_date=date(2026, 1, 1),
            is_current=True,
        )
    )
    db_session.commit()
    response = client.get(
        "/classes/weekly",
        headers=headers,
        params={"week_start": "2026-01-05"},
    )
    assert response.status_code == 200
    monday_class = response.json()["days"][0]["classes"][0]
    assert monday_class["effective_teacher_uuid"] == teacher_uuid
    assert monday_class["effective_teacher"]["first_name"] == "Roster"


def test_attendance_snapshots_recurring_roster_teacher(client, headers, db_session):
    teacher_uuid = _add_teacher(db_session)
    db_session.add(
        models.ClassTeacherRoster(
            gym_id=1,
            class_id=1,
            teacher_uuid=teacher_uuid,
            start_date=date(2020, 1, 1),
            is_current=True,
        )
    )
    db_session.commit()

    response = client.post(
        "/attendance/bulk-check-in",
        json={"user_uuid": "student-uuid-0000-0000-000000000002", "classes": [{"class_id": 1}]},
        headers=headers,
    )

    assert response.status_code == 200
    attendance_id = response.json()["created"][0]["id"]
    attendance = db_session.query(models.Attendance).filter(models.Attendance.id == attendance_id).one()
    assert attendance.teacher_uuid == teacher_uuid
    assert attendance.class_instance.teacher_uuid == teacher_uuid


def test_occurrence_teacher_override_wins_over_recurring_roster(client, headers, db_session):
    recurring_uuid = _add_teacher(db_session)
    override_uuid = _add_teacher(
        db_session,
        teacher_uuid="teacher-uuid-0000-0000-000000000005",
        first_name="Override",
    )
    db_session.add(
        models.ClassTeacherRoster(
            gym_id=1,
            class_id=1,
            teacher_uuid=recurring_uuid,
            start_date=date(2020, 1, 1),
            is_current=True,
        )
    )
    db_session.commit()

    occurrence_date = date(2026, 1, 5)
    db_session.add(
        models.ClassInstance(
            class_id=1,
            class_date=occurrence_date,
            teacher_uuid=override_uuid,
        )
    )
    db_session.commit()

    response = client.get(
        "/classes/weekly",
        headers=headers,
        params={"week_start": occurrence_date.isoformat()},
    )

    assert response.status_code == 200
    monday_class = response.json()["days"][0]["classes"][0]
    assert monday_class["effective_teacher_uuid"] == override_uuid


def test_roster_remove_is_scoped_to_active_gym(client, headers, db_session):
    teacher_uuid = _add_teacher(db_session)
    roster = models.ClassTeacherRoster(
        gym_id=1,
        class_id=1,
        teacher_uuid=teacher_uuid,
        is_current=True,
    )
    db_session.add(roster)
    db_session.commit()
    response = client.delete(f"/class-teacher-rosters/{roster.id}", headers=headers)
    assert response.status_code == 200
    db_session.refresh(roster)
    assert roster.is_current is False


def test_roster_update_cannot_leave_a_class_without_primary(client, headers, db_session):
    teacher_uuid = _add_teacher(db_session)
    response = client.post(
        "/class-teacher-rosters/",
        headers=headers,
        json={"class_id": 1, "teacher_uuid": teacher_uuid, "assignment_role": "primary"},
    )
    assert response.status_code == 200

    roster_id = response.json()["id"]
    update = client.put(
        f"/class-teacher-rosters/{roster_id}",
        headers=headers,
        json={"assignment_role": "secondary"},
    )

    assert update.status_code == 409
    assert "primary roster" in update.json()["detail"]


def test_primary_roster_cannot_be_removed_before_secondary_roster(client, headers, db_session):
    primary_uuid = _add_teacher(db_session)
    secondary_uuid = _add_teacher(
        db_session,
        teacher_uuid="teacher-uuid-0000-0000-000000000005",
        first_name="Secondary",
    )
    primary = client.post(
        "/class-teacher-rosters/",
        headers=headers,
        json={"class_id": 1, "teacher_uuid": primary_uuid, "assignment_role": "primary"},
    )
    assert primary.status_code == 200

    secondary = client.post(
        "/class-teacher-rosters/",
        headers=headers,
        json={"class_id": 1, "teacher_uuid": secondary_uuid, "assignment_role": "secondary"},
    )
    assert secondary.status_code == 200

    removal = client.delete(
        f"/class-teacher-rosters/{primary.json()['id']}",
        headers=headers,
    )

    assert removal.status_code == 409
    assert "secondary teachers" in removal.json()["detail"]
