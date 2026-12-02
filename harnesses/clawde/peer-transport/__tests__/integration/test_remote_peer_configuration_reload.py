from remote_peer_daemon_requests import (
    WEBHOOK_SECRET,
    read_task,
    request_json,
    send_task,
)


def listed_peer_names(fleet):
    return sorted(
        entry["name"]
        for entry in request_json(fleet.endpoint, "GET", "/agents")[1]["agents"]
    )


def test_a_new_entry_is_served_on_the_next_pass_without_a_restart(remote_fleet):
    remote_fleet.declare(
        remote_fleet.gardas_entry(), remote_fleet.gardas_entry(name="Vigil")
    )
    assert listed_peer_names(remote_fleet) == ["Gardas", "Gawain", "Vigil"]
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


def test_an_edited_entry_keeps_the_tasks_already_in_flight(remote_fleet):
    _, task = send_task(remote_fleet, "pending — Gawain")
    remote_fleet.declare(remote_fleet.gardas_entry(description="renamed bot"))
    entries = request_json(remote_fleet.endpoint, "GET", "/agents")[1]["agents"]
    assert {entry["name"]: entry for entry in entries}["Gardas"][
        "description"
    ] == "renamed bot"
    assert read_task(remote_fleet, task["id"])["state"] == "working"


def test_invalid_configuration_keeps_the_previous_peers_and_every_herdr_peer(
    remote_fleet,
):
    remote_fleet.configuration_path.write_text("{broken", encoding="utf-8")
    remote_fleet.observe()
    assert listed_peer_names(remote_fleet) == ["Gardas", "Gawain"]
    assert any(
        "keeping the previous remote peers" in report for report in remote_fleet.reports
    )
    assert all(WEBHOOK_SECRET not in report for report in remote_fleet.reports)


def test_an_invalid_entry_is_reported_and_its_valid_siblings_still_load(remote_fleet):
    remote_fleet.declare(
        remote_fleet.gardas_entry(name="bad name"), remote_fleet.gardas_entry()
    )
    assert listed_peer_names(remote_fleet) == ["Gardas", "Gawain"]
    assert any("remotePeers[0]" in report for report in remote_fleet.reports)


def test_a_deleted_configuration_file_leaves_only_herdr_peers(remote_fleet):
    remote_fleet.configuration_path.unlink()
    remote_fleet.observe()
    assert listed_peer_names(remote_fleet) == ["Gawain"]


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
