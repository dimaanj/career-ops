def test_summary_contract(client):
    response = client.get("/api/v1/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["counts"]["draft_ready"] == 3
    assert data["counts"]["sent"] == 1
    assert data["counts"]["interview"] == 1
    assert data["approvals_pending"] == 3
    assert data["last_run"]["status"] == "success"
    assert isinstance(data["alerts"], list) and data["alerts"]
    assert data["counts"]["found"] == 1


def test_vacancies_list_filters_and_search(client):
    all_items = client.get("/api/v1/vacancies").json()
    assert all_items["total"] == 9
    assert len(all_items["items"]) == 9

    draft = client.get("/api/v1/vacancies?status=draft_ready").json()
    assert draft["total"] == 3
    assert all(item["status"] == "draft_ready" for item in draft["items"])

    search = client.get("/api/v1/vacancies?q=kolesa").json()
    assert search["total"] == 1
    assert search["items"][0]["company"] == "Kolesa Group"

    by_source = client.get("/api/v1/vacancies?source=telegram").json()
    assert by_source["total"] == 1
    assert by_source["items"][0]["company"] == "Halyk Bank"

    page = client.get("/api/v1/vacancies?limit=2&offset=1").json()
    assert page["limit"] == 2
    assert page["offset"] == 1
    assert page["total"] == 9
    assert len(page["items"]) == 2


def test_vacancy_detail_contains_contacts_artifacts_events(client):
    detail = client.get("/api/v1/vacancies/1").json()
    assert detail["id"] == 1
    assert detail["company"] == "Kolesa Group"
    assert detail["contacts"][0]["email"] == "anna.smagulova@kolesa.group"
    assert len(detail["artifacts"]) == 3
    assert detail["approval"]["status"] == "pending"
    assert len(detail["events"]) >= 4

    events = client.get("/api/v1/vacancies/1/events").json()["items"]
    assert events == sorted(events, key=lambda item: item["created_at"], reverse=True)


def test_vacancy_not_found(client):
    assert client.get("/api/v1/vacancies/9999").status_code == 404
    assert client.get("/api/v1/vacancies/9999/events").status_code == 404


def test_agent_status_endpoints(client):
    runs = client.get("/api/v1/runs").json()["items"]
    assert len(runs) == 2
    assert runs[0]["status"] == "success"

    sources = client.get("/api/v1/sources").json()["items"]
    assert len(sources) == 4
    assert any(source["status"] == "rate_limited" for source in sources)

    channels = client.get("/api/v1/channels").json()["items"]
    assert len(channels) == 4
    telegram = next(channel for channel in channels if channel["name"] == "telegram")
    assert telegram["status"] == "limit_reached"
    assert telegram["daily_limit"] == 7


def test_settings_read_update_and_validation(client):
    settings = client.get("/api/v1/settings").json()
    assert settings["email_daily_limit"] == 25
    assert isinstance(settings["suppressions"], list)

    updated = client.put("/api/v1/settings", json={"email_daily_limit": 30, "profile_name": "Новый профиль"}).json()
    assert updated["email_daily_limit"] == 30
    assert updated["profile_name"] == "Новый профиль"

    channels = client.get("/api/v1/channels").json()["items"]
    email_channel = next(channel for channel in channels if channel["name"] == "email")
    assert email_channel["daily_limit"] == 30

    invalid = client.put("/api/v1/settings", json={"telegram_daily_limit": -1})
    assert invalid.status_code == 422
