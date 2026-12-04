import generate_agent_gif_search
import pytest
from agent_media_workspace import MediaRequestRefused

TIERS = ("hd", "md", "sm", "xs")
LIFELIKE_SIZES = (21_000_000, 6_000_000, 780_000, 230_000)


def gif_item(title="Cursed Cat", sizes=LIFELIKE_SIZES):
    return {
        "title": title,
        "file": {
            tier: {
                "gif": {
                    "url": f"https://cdn.klipy.test/{title}/{tier}.gif",
                    "size": size,
                }
            }
            for tier, size in zip(TIERS, sizes)
        },
    }


def stub_klipy(monkeypatch, items):
    seen = {"searched": None, "downloaded": []}

    def answer(url):
        seen["searched"] = url
        return {"result": True, "data": {"data": items}}

    def download(url):
        seen["downloaded"].append(url)
        return b"GIF89a"

    monkeypatch.setattr(generate_agent_gif_search, "get_json", answer)
    monkeypatch.setattr(generate_agent_gif_search, "fetch_bytes", download)
    return seen


@pytest.fixture
def searching_agent(media_agent_workspace, monkeypatch):
    monkeypatch.chdir(media_agent_workspace)
    return media_agent_workspace


@pytest.mark.parametrize(
    ("sizes", "ceiling", "expected_filename"),
    [
        (LIFELIKE_SIZES, 7_000_000, "md.gif"),
        ((30_000_000,) * 4, 1_000_000, None),
    ],
)
def test_takes_the_largest_tier_that_still_fits_and_refuses_when_every_tier_is_oversized(
    sizes, ceiling, expected_filename
):
    chosen = generate_agent_gif_search.choose_rendition(gif_item(sizes=sizes), ceiling)
    filename = None if chosen is None else chosen.rsplit("/", 1)[1]
    assert filename == expected_filename


def test_a_query_searches_and_an_empty_query_trends():
    searched = generate_agent_gif_search.build_url("key", "cursed cat", 3, "monster")
    trending = generate_agent_gif_search.build_url("key", "", 3, "monster")
    assert "/gifs/search?q=cursed%20cat" in searched
    assert "customer_id=monster" in searched and "per_page=3" in searched
    assert "/gifs/trending" in trending


@pytest.mark.parametrize(
    ("arguments", "sizes", "expected_file_count"),
    [
        (["--query", "cursed cat"], LIFELIKE_SIZES, 2),
        ([], (400_000,) * 4, 1),
    ],
)
def test_brings_back_a_small_file_to_judge_and_a_good_one_to_send_or_one_when_it_serves_both(
    searching_agent, monkeypatch, capsys, arguments, sizes, expected_file_count
):
    stub_klipy(monkeypatch, [gif_item(sizes=sizes)])

    assert generate_agent_gif_search.main(arguments) == 0

    reported = capsys.readouterr().out
    judged = reported.split("open this to judge it: ")[1].splitlines()[0]
    attached = reported.split("attach this one if you pick it: ")[1].splitlines()[0]
    written = sorted(path.name for path in (searching_agent / "media").glob("*.gif"))
    assert "candidate 1: Cursed Cat" in reported
    assert len(written) == expected_file_count
    assert (judged == attached) == (expected_file_count == 1)
    assert any(name.startswith("gif-look-") for name in written)


def test_asks_for_no_more_than_the_ceiling(searching_agent, monkeypatch):
    seen = stub_klipy(monkeypatch, [gif_item()])

    generate_agent_gif_search.main(["--query", "cat", "--count", "40"])

    assert f"per_page={generate_agent_gif_search.MAX_COUNT}" in seen["searched"]


def test_refuses_once_the_day_is_spent(searching_agent, monkeypatch, capsys):
    stub_klipy(monkeypatch, [gif_item()])
    monkeypatch.setattr(generate_agent_gif_search, "DAILY_LIMIT", 1)

    assert generate_agent_gif_search.main(["--query", "cat"]) == 0
    assert generate_agent_gif_search.main(["--query", "cat"]) == 1
    assert "budget is spent" in capsys.readouterr().err


def find_nothing(monkeypatch, workspace, secrets_directory):
    stub_klipy(monkeypatch, [])
    return ["--query", "asdfghjkl"]


def get_refused_by_the_provider(monkeypatch, workspace, secrets_directory):
    def refuse(url):
        raise MediaRequestRefused(f"provider refused {url}")

    monkeypatch.setattr(generate_agent_gif_search, "get_json", refuse)
    return ["--query", "cat"]


def find_only_candidates_too_big_to_send(monkeypatch, workspace, secrets_directory):
    stub_klipy(monkeypatch, [gif_item(sizes=(90_000_000,) * 4)])
    return ["--query", "cat"]


def lack_the_api_key(monkeypatch, workspace, secrets_directory):
    (secrets_directory / "klipy-api-key").unlink()
    stub_klipy(monkeypatch, [gif_item()])
    return ["--query", "cat"]


def run_outside_an_agent_workspace(monkeypatch, workspace, secrets_directory):
    monkeypatch.chdir(workspace.parent)
    return ["--query", "cat"]


@pytest.mark.parametrize(
    ("arrange", "stated_reason"),
    [
        (find_nothing, "asdfghjkl"),
        (get_refused_by_the_provider, "***"),
        (find_only_candidates_too_big_to_send, "too big to send"),
        (lack_the_api_key, "klipy-api-key"),
        (run_outside_an_agent_workspace, "only an agent workspace"),
    ],
)
def test_refuses_with_a_stated_reason_and_never_prints_the_key_back_out(
    searching_agent,
    media_secrets_directory,
    monkeypatch,
    capsys,
    arrange,
    stated_reason,
):
    arguments = arrange(monkeypatch, searching_agent, media_secrets_directory)

    assert generate_agent_gif_search.main(arguments) == 1
    reported = capsys.readouterr().err
    assert stated_reason in reported
    assert "klipy-test" not in reported
