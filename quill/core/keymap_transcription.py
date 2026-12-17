"""Editor commands for recording transcripts. Reader navigation stays local to its window."""


def default_bindings() -> dict[str, str]:
    """Keep the editor chords in sync with Lite and leave Read Transcript assignable."""
    return {
        "tools.windows_dictation_transcribe_file": "Shift+F5",
        "tools.read_transcript": "",
        "tools.windows_dictation_transcriptions": "Ctrl+Shift+PageUp",
    }
