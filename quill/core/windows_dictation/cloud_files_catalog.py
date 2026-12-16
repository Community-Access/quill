"""The three cloud transcription services, as data: names, prices, limits, privacy.

What Set Up Cloud Transcription shows for each company and what Transcribe a
Recording asks before a recording is sent (transcription plan, sections 5 and
5a). Prices are list prices on 15 December 2026, said roughly, always with
"check the company's current price". Split out of
:mod:`quill.core.windows_dictation.cloud_files` under GATE-11.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "AZURE",
    "AZURE_FAST_MODEL",
    "AZURE_MAI_MODEL",
    "CLOUD_PREFIXES",
    "GEMINI",
    "GEMINI_MODEL",
    "OPENAI",
    "SERVICES",
    "WHOLE_FILE_PREFIXES",
    "CloudService",
]

GEMINI = "gemini"
OPENAI = "openai"
AZURE = "azure"

GEMINI_MODEL = "gemini:gemini-transcribe-1"
AZURE_MAI_MODEL = "azure_mai:MAI-Transcribe-2"
AZURE_FAST_MODEL = "azure_fast:fast"

#: Every model-id prefix that sends a recording away.
CLOUD_PREFIXES: tuple[str, ...] = ("openai:", "gemini:", "azure_mai:", "azure_fast:")
#: The engines that take the whole file in one go rather than a phrase at a time.
WHOLE_FILE_PREFIXES: tuple[str, ...] = ("gemini:", "azure_mai:", "azure_fast:")


@dataclass(frozen=True, slots=True)
class CloudService:
    """One company in Set Up Cloud Transcription."""

    id: str
    name: str
    company: str
    #: ``(model id, label)`` for each row it adds to the Speech model list.
    engines: tuple[tuple[str, str], ...]
    #: What it costs, roughly, said plainly.
    price: str
    #: Whether it names speakers.
    speakers: str
    #: The longest and largest recording it takes.
    limits: str
    #: How to get a key, in a sentence or two.
    key_help: str
    #: The page that holds the key, opened by Get a Key.
    key_url: str
    #: Shown in the window and asked again before each recording is sent.
    privacy: str
    #: Azure needs its resource's region or address as well as the key.
    needs_location: bool = False
    #: Bump if the data sent or the service disclosure changes.
    consent_version: int = 1


_GEMINI_PRIVACY = (
    "Audio leaves this computer: Google Gemini transcribes the recording on Google's "
    "servers using your Gemini key. If your key is on Google's free tier, Google may use "
    "the recording and transcript to improve its products, and people at Google may read "
    "them; Google asks that nothing sensitive, confidential or personal be sent on the "
    "free tier. With billing turned on for your key, Google does not use them to improve "
    "its products, but keeps them for a limited time to check for misuse. For private "
    "recordings, choose a model on this computer. In the EEA, Switzerland and the UK, "
    "use a paid account."
)
_OPENAI_PRIVACY = (
    "Audio leaves this computer: the speech in the recording is sent, a minute or so at "
    "a time, to OpenAI with your OpenAI key, and the words come back. By default OpenAI "
    "does not train on what is sent through its API, and may keep it for up to 30 days "
    "to watch for abuse. For private recordings, choose a model on this computer."
)
_AZURE_PRIVACY = (
    "Audio leaves this computer: the recording is sent to Microsoft, to the Azure Speech "
    "resource in the region you chose, with that resource's key, and the words come back. "
    "Microsoft does not keep the audio of a fast transcription after answering, and does "
    "not use it to improve its models. For private recordings, choose a model on this "
    "computer."
)

SERVICES: tuple[CloudService, ...] = (
    CloudService(
        id=GEMINI,
        name="Google Gemini",
        company="Google",
        engines=((GEMINI_MODEL, "Google Gemini Transcribe 1"),),
        price=(
            "About 20 cents an hour of audio on a paid key, or nothing on Google's free "
            "tier, which allows 300 requests a day. Check Google's current price."
        ),
        speakers="Names up to 8 speakers when you ask for speakers, 14 minutes at a time.",
        limits="Recordings up to 8 hours and 2 GB.",
        key_help=(
            "Get a key at Google AI Studio (aistudio.google.com, Get API key). It is the "
            "same Gemini key Choose Your AI uses, so if you saved one there, it is "
            "already here."
        ),
        key_url="https://aistudio.google.com/apikey",
        privacy=_GEMINI_PRIVACY,
    ),
    CloudService(
        id=OPENAI,
        name="OpenAI",
        company="OpenAI",
        engines=(),  # read live from OpenAI's own list, as before
        price=(
            "About 27 cents an hour of audio with gpt-transcribe, billed to your OpenAI "
            "account. Check OpenAI's current price."
        ),
        speakers="Does not name speakers.",
        limits="Any length: the recording is sent a minute at a time.",
        key_help=(
            "Get a key at platform.openai.com, API keys, and add credit to the account. "
            "It is the same key Use My Own AI Key uses, so if you saved one there, it is "
            "already here."
        ),
        key_url="https://platform.openai.com/api-keys",
        privacy=_OPENAI_PRIVACY,
    ),
    CloudService(
        id=AZURE,
        name="Microsoft Azure",
        company="Microsoft",
        engines=(
            (AZURE_MAI_MODEL, "Microsoft MAI-Transcribe-2"),
            (AZURE_FAST_MODEL, "Microsoft Azure Fast Transcription"),
        ),
        price=(
            "About 54 cents an hour of audio with MAI-Transcribe-2, or about 36 cents with "
            "Fast Transcription, billed to your Azure subscription. Check Microsoft's "
            "current price."
        ),
        speakers=(
            "Can label speakers. For longer recordings choose Fast Transcription. "
            "MAI speaker labels are limited to shorter recordings."
        ),
        limits="Recordings shorter than 2 hours and smaller than 250 MB.",
        key_help=(
            "Create a Speech resource in the Azure portal, then open its Keys and "
            "Endpoint page: copy Key 1, and the Location (the region, such as eastus) or "
            "the Endpoint address."
        ),
        key_url=(
            "https://portal.azure.com/#view/Microsoft_Azure_ProjectOxford/"
            "CognitiveServicesHub/~/SpeechServices"
        ),
        privacy=_AZURE_PRIVACY,
        needs_location=True,
    ),
)
