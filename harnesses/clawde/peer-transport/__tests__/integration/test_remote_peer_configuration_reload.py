import pytest
from remote_peer_daemon_requests import (
    LEAK_CANARY,
    read_task,
    request_json,
    send_task,
)


def listed_peer_names(fleet):
    return sorted(
        entry["name"]
        for entry in request_json(fleet.endpoint, "GET", "/agents")[1]["agents"]
    )


def entry_with_a_bad_name(fleet):
    return fleet.gardas_entry(name="bad name")


def entry_with_a_non_finite_reply_timeout(fleet):
    return fleet.gardas_entry(replyTimeoutSeconds=float("nan"))


def entry_with_an_unsafe_secret_prefix(fleet):
    return fleet.gardas_entry(
        delivery={
            "type": "webhook",
            "urlFile": str(fleet.url_file),
            "secretFile": str(fleet.secret_file),
            "secretHeader": "Authorization",
            "secretPrefix": "Bearer leaked\r\nX-Injected: 1 ",
        }
    )


def break_the_configuration_file(fleet):
    fleet.configuration_path.write_text("{broken", encoding="utf-8")


def delete_the_configuration_file(fleet):
    fleet.configuration_path.unlink()


def test_an_edited_and_a_new_entry_are_served_on_the_next_pass_keeping_tasks_in_flight(
    remote_fleet,
):
    _, task = send_task(remote_fleet, "pending — Gawain")
    remote_fleet.declare(
        remote_fleet.gardas_entry(description="renamed bot"),
        remote_fleet.gardas_entry(name="Vigil"),
    )
    entries = request_json(remote_fleet.endpoint, "GET", "/agents")[1]["agents"]
    assert listed_peer_names(remote_fleet) == ["Gardas", "Gawain", "Vigil"]
    assert {entry["name"]: entry for entry in entries}["Gardas"][
        "description"
    ] == "renamed bot"
    assert read_task(remote_fleet, task["id"])["state"] == "working"
    assert send_task(remote_fleet, "hi — Gawain", peer="Vigil")[0] == 201


def test_removing_an_entry_retires_the_peer_and_fails_its_open_tasks(remote_fleet):
    _, task = send_task(remote_fleet, "pending — Gawain")
    retired_session = remote_fleet.registry.session_named("Gardas")
    remote_fleet.declare()
    assert listed_peer_names(remote_fleet) == ["Gawain"]
    retired_task = retired_session.task_store.get_task(task["id"])
    assert retired_task.state == "failed"
    assert retired_task.error_message == (
        "remote peer Gardas was removed from the configuration"
    )
    status, unknown = send_task(remote_fleet, "hi — Gawain")
    assert status == 404
    assert unknown["attached"] == ["Gawain"]


@pytest.mark.parametrize(
    ("damage", "listed_names", "reported_fragments"),
    [
        (
            break_the_configuration_file,
            ["Gardas", "Gawain"],
            ("keeping the previous remote peers",),
        ),
        (delete_the_configuration_file, ["Gawain"], ()),
    ],
)
def test_an_unreadable_file_keeps_the_previous_peers_and_a_deleted_one_leaves_only_herdr(
    remote_fleet, damage, listed_names, reported_fragments
):
    damage(remote_fleet)
    remote_fleet.observe()
    assert listed_peer_names(remote_fleet) == listed_names
    reports = "\n".join(remote_fleet.reports)
    assert all(fragment in reports for fragment in reported_fragments)
    assert LEAK_CANARY not in reports


@pytest.mark.parametrize(
    ("build_invalid_entry", "reported_field", "leaked_fragments"),
    [
        (entry_with_a_bad_name, "name", ()),
        (entry_with_a_non_finite_reply_timeout, "replyTimeoutSeconds", ()),
        (entry_with_an_unsafe_secret_prefix, "secretPrefix", ("leaked", "X-Injected")),
    ],
)
def test_an_invalid_entry_is_reported_without_its_values_and_its_valid_siblings_load(
    remote_fleet, build_invalid_entry, reported_field, leaked_fragments
):
    remote_fleet.declare(
        build_invalid_entry(remote_fleet), remote_fleet.gardas_entry(name="Vigil")
    )
    reports = "\n".join(remote_fleet.reports)
    assert listed_peer_names(remote_fleet) == ["Gawain", "Vigil"]
    assert "remotePeers[0]" in reports
    assert reported_field in reports
    assert all(fragment not in reports for fragment in leaked_fragments)
    assert send_task(remote_fleet, "hello — Gawain")[0] == 404
    assert remote_fleet.webhook.deliveries == []


def test_an_unchanged_file_is_not_parsed_again(remote_fleet, monkeypatch):
    reads = []
    original_read_text = type(remote_fleet.configuration_path).read_text

    def counting_read_text(path, *arguments, **keywords):
        reads.append(path)
        return original_read_text(path, *arguments, **keywords)

    monkeypatch.setattr(
        type(remote_fleet.configuration_path), "read_text", counting_read_text
    )
    for _ in range(3):
        remote_fleet.observe()
    assert remote_fleet.configuration_path not in reads
