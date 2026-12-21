def test_a_stream_servers_login_is_cut_from_an_argument_and_a_report_4715():
    """icecast:// userinfo and the Authorization header never reach a report (#4715 E1-8)."""
    import base64

    from quill.stability.redaction import (
        format_args_for_log,
        redact_text_for_bundle,
    )

    logged = format_args_for_log([
        "ffmpeg",
        "-i",
        "x",
        "icecast://source:hunter22@radio.example:8000/live",
    ])
    assert "hunter22" not in logged and "source:" not in logged
    token = base64.b64encode(b"source:hunter22").decode()
    bundle = redact_text_for_bundle(f"PUT /live HTTP/1.1\nAuthorization: Basic {token}\n")
    assert token not in bundle and "hunter22" not in bundle
