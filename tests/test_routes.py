import pytest

from spec_generator.exceptions import ValidationError
from spec_generator.routes import parse_test_case_id


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}


def test_index_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"/static/js/main.js" in response.data


def test_create_spec_returns_201_with_ui_payload(client):
    response = client.post("/api/specs", json={"test_case_id": "183444"})
    assert response.status_code == 201
    assert response.get_json() == {
        "id": 183444,
        "title": "Login works",
        "filename": "TC-183444-login-works.spec.ts",
        "spec": "// generated",
        "project": "Demo",
    }


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"test_case_id": ""},
        {"test_case_id": "abc"},
        {"test_case_id": "0"},
        {"test_case_id": True},
        {"test_case_id": "²"},
        {"test_case_id": "1" * 12},
    ],
)
def test_create_spec_rejects_invalid_ids(client, body):
    response = client.post("/api/specs", json=body)
    assert response.status_code == 400
    assert "numeric" in response.get_json()["error"]


def test_create_spec_maps_not_found_to_404(client):
    response = client.post("/api/specs", json={"test_case_id": 404})
    assert response.status_code == 404
    assert "404" in response.get_json()["error"]


def test_create_spec_with_non_json_body(client):
    assert client.post("/api/specs", data="nope").status_code == 400


def test_update_spec_saves_reviewed_code(client, fake_service):
    response = client.put("/api/specs/TC-1-login.spec.ts", json={"spec": "// edited"})
    assert response.status_code == 200
    assert fake_service.saved == [("TC-1-login.spec.ts", "// edited")]


def test_update_spec_requires_string_body(client):
    assert client.put("/api/specs/TC-1-login.spec.ts", json={"spec": 5}).status_code == 400


def test_update_spec_unknown_file_is_404(client):
    assert client.put("/api/specs/TC-1-missing.spec.ts", json={"spec": "x"}).status_code == 404


def test_unknown_api_route_returns_json_404(client):
    response = client.get("/api/nope")
    assert response.status_code == 404
    assert "error" in response.get_json()


def test_wrong_method_returns_json_405(client):
    assert client.get("/api/specs").status_code == 405


def test_oversized_request_is_rejected(client):
    assert client.put("/api/specs/TC-1-x.spec.ts", json={"spec": "x" * (600 * 1024)}).status_code == 413


def test_unexpected_errors_do_not_leak_details(client, fake_service):
    def boom(_):
        raise RuntimeError("secret internal detail")

    fake_service.generate_from_test_case = boom
    response = client.post("/api/specs", json={"test_case_id": 1})
    assert response.status_code == 500
    assert "secret" not in response.get_json()["error"]


@pytest.mark.parametrize(("value", "expected"), [(5, 5), ("  77 ", 77)])
def test_parse_test_case_id_accepts(value, expected):
    assert parse_test_case_id(value) == expected


def test_parse_test_case_id_rejects_floats():
    with pytest.raises(ValidationError):
        parse_test_case_id(1.5)
