import base64
import wave
from datetime import date

import generate_agent_voice_note
import pytest
from agent_media_workspace import MediaRequestRefused

TODAY = date(2026, 8, 15)
PCM_SILENCE = b"\x00\x01" * 240


def spoken_answer(sample_rate=24000):
    return {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "inlineData": {
                                "mimeType": f"audio/L16;codec=pcm;rate={sample_rate}",
                                "data": base64.b64encode(PCM_SILENCE).decode(),
                            }
                        }
                    ]
                }
            }
        ]
    }


def stub_provider(monkeypatch, recorder, reported=None):
    answered = spoken_answer() if reported is None else reported

    def answer(*call, **_):
        recorder.append(call)
        return answered

    monkeypatch.setattr(generate_agent_voice_note, "post_json", answer)


def voice_arguments(**overrides):
    flags = [item for pair in overrides.items() for item in pair]
    return generate_agent_voice_note.parse_command_line_arguments(
        ["--text", "some daqui, verme", *flags]
    )


def speak(workspace, **overrides):
    return generate_agent_voice_note.generate_agent_voice_note(
        workspace, voice_arguments(**overrides), TODAY
    )


@pytest.mark.parametrize("sample_rate", [24000, 16000])
def test_a_voice_note_is_written_as_a_playable_wave_at_the_rate_the_provider_reports(
    media_agent_workspace, monkeypatch, sample_rate
):
    stub_provider(monkeypatch, [], reported=spoken_answer(sample_rate=sample_rate))

    media_file = speak(media_agent_workspace)

    with wave.open(str(media_file), "rb") as container:
        assert container.getnchannels() == 1
        assert container.getsampwidth() == 2
        assert container.getframerate() == sample_rate
        assert container.readframes(container.getnframes()) == PCM_SILENCE


def test_the_delivery_note_steers_the_line_without_being_spoken_and_the_chosen_voice_reaches_the_provider(
    media_agent_workspace, monkeypatch
):
    calls = []
    stub_provider(monkeypatch, calls)

    speak(
        media_agent_workspace,
        **{"--delivery": "irritada e arrastada", "--voice": "Kore"},
    )

    request = calls[0][2]
    speech_config = request["generationConfig"]["speechConfig"]
    assert request["contents"][0]["parts"][0]["text"] == (
        "irritada e arrastada: some daqui, verme"
    )
    assert speech_config["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] == "Kore"


@pytest.mark.parametrize(
    ("spoken_text", "reported", "refusal", "provider_calls"),
    [
        ("some daqui, verme", {"candidates": []}, "no audio", 1),
        ("a " * 400, None, "keep it under", 0),
    ],
)
def test_a_provider_answering_with_no_audio_is_reported_and_an_oversized_line_never_reaches_it(
    media_agent_workspace, monkeypatch, spoken_text, reported, refusal, provider_calls
):
    calls = []
    stub_provider(monkeypatch, calls, reported=reported)

    with pytest.raises(MediaRequestRefused, match=refusal):
        generate_agent_voice_note.generate_agent_voice_note(
            media_agent_workspace,
            generate_agent_voice_note.parse_command_line_arguments(
                ["--text", spoken_text]
            ),
            TODAY,
        )

    assert len(calls) == provider_calls
