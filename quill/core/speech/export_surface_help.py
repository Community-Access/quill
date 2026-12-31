"""Context help for the editors’ speech export surfaces."""

SPEECH_EXPORT_PURPOSES: dict[str, str] = {
    "Export to Speech Audio": (
        "Save the selected text or document as speech. Choose an engine, voice and output "
        "format; preview a neutral voice sample or a short part of your document. "
        "Offline voices keep text on this "
        "computer. Online voices require your own key and explicit approval for each "
        "preview or export. Missing local components can be downloaded on request."
    ),
    "Speech audio progress": "Wait for the current speech operation. Cancel requests a safe stop.",
    "Save speech audio": "Choose the output audio file. The source document is never changed.",
    "Speech API key": "Enter the chosen provider's key. Save it securely only if you choose to.",
    "Choose installed speech component": "Select your licensed DECtalk DLL or custom Piper model.",
    "Load ElevenLabs voices": (
        "Retrieve the voice list from your selected account without sending document text."
    ),
    "Download speech component": (
        "Download the selected optional voice or encoder. Cancel requests a safe stop."
    ),
    "Preview speech voice": "Listen to a neutral sample; Cancel stops at a safe boundary.",
    "Generating speech audio": (
        "Export speech in the background. Cancel requests a safe stop; no partial audio "
        "replaces a previous file."
    ),
}
