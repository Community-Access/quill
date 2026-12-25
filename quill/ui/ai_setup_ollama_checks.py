"""The AI Setup Wizard's two questions for a local Ollama, asked off the UI thread.

Split from :mod:`quill.ui.ai_setup_wizard` (GATE-11) when both stopped being
asked on the UI thread (#3556):

* *Is the default connection a real, running Ollama?* -- asked once as the
  wizard opens, so a relaunch remembers an on-device setup. It used to run in
  the constructor, before the window existed.
* *Which models does that server have?* -- asked for the model step's "Pull a
  model" section. It used to run on every render of that step.

Each waits up to three seconds on an address that drops packets; on the UI
thread that is a frozen window and a silent screen reader. Here the wizard
opens and renders at once and the answer is filled in when it arrives. Three
rules keep that honest:

* **Close or Cancel**: a late answer finds the window gone and does nothing.
* **Latest selection**: an answer is used only if it is still the one being
  waited for (same visit to the step, same server address), and the opening
  check never overrides anything the person has already chosen.
* **Repeated visits**: the installed list is remembered per address for the
  life of the wizard, so coming back to the model step asks nothing.
"""

from __future__ import annotations

import threading
from typing import Any

import wx

from quill.core.ai import onboarding as ob
from quill.ui.spoken_name import set_spoken_name

_STEP_WELCOME = 0
_STEP_PATH = 1
_STEP_MODEL = 3

CHECKING_INSTALLED = "Checking Ollama for installed models..."


class OllamaChecksMixin:
    """Mixed into :class:`~quill.ui.ai_setup_wizard.AISetupWizard`.

    Every attribute referenced here (``_added``, ``_step``, ``_provider``,
    ``_ollama_host``, ``_body``, ``_body_sizer``, ``_alive``, ``_add_text``,
    ``_pull_selected_model``, ...) is owned by the wizard.
    """

    #: ``(host, model)`` of a default Ollama connection still to be confirmed.
    _ollama_prime: tuple[str, str] | None = None
    #: Counts model-step pull sections built; a late answer for an older one is dropped.
    _pull_check_token = 0

    def _closed_or_closing(self) -> bool:
        """True once the wizard is destroyed or queued for it (Destroy only schedules)."""
        from quill.ui.surface_lifetime import window_is_going

        return not self._alive() or window_is_going(self.dialog)

    # -- opening check ----------------------------------------------------------

    def _start_ollama_prime_check(self) -> None:
        """Ask, in the background, whether the default local connection answers."""
        prime = self._ollama_prime
        self._ollama_prime = None
        if prime is None:
            return
        host, model = prime

        def worker() -> None:
            reachable, _message, _model = ob.ollama_status(host)
            wx.CallAfter(self._on_ollama_primed, host, model, reachable)

        threading.Thread(target=worker, daemon=True).start()  # GATE-40-OK: local check.

    def _on_ollama_primed(self, host: str, model: str, reachable: bool) -> None:
        """A running Ollama at the saved address counts as already added.

        Only while the person is still on the first two steps, where nothing
        shown depends on it: once they are choosing providers the list on
        screen is theirs, and Ollama can be added there like any other.
        """
        if not reachable or self._closed_or_closing():
            return
        if self._step not in (_STEP_WELCOME, _STEP_PATH):
            return
        entry = ("ollama", ob.ONDEVICE_PROVIDER_OPTION.name)
        if entry not in self._added:
            self._added.insert(0, entry)
        self._ollama_host = host
        self._path = "cloud"
        if not self._model:
            self._model = model

    # -- model step: Pull a model -----------------------------------------------

    def _installed_cache(self) -> dict[str, list[str]]:
        cache = getattr(self, "_ollama_installed", None)
        if cache is None:
            cache = {}
            self._ollama_installed = cache
        return cache

    def _build_ollama_pull_section(self) -> None:
        """Let a local-Ollama user pull a model right here, instead of a terminal.

        Shows the curated recommendations (``recommended_model_guidance``) not yet
        installed on the server at ``self._ollama_host``; picking one and clicking Pull
        downloads it via Ollama's own streaming API (``ob.pull_ollama_model``) with live
        progress, then rebuilds the step so the Model combo above offers it directly.

        The installed list comes from the server. The first visit shows a line
        saying it is being checked and fills the section in when it is known.
        """
        self._body_sizer.Add(
            wx.StaticText(self._body, label="&Pull a model (downloads it to this computer):"),
            0,
            wx.TOP | wx.BOTTOM,
            2,
        )
        self._pull_check_token += 1
        self._pull_btn = None
        host = self._ollama_host
        known = self._installed_cache().get(host)
        if known is not None:
            self._fill_ollama_pull_section(known)
            return
        self._pull_checking = self._add_text(CHECKING_INSTALLED, name="Pull a model")
        token = self._pull_check_token

        def worker() -> None:
            installed = ob.ollama_installed_models(host)
            wx.CallAfter(self._on_ollama_installed, token, host, installed)

        threading.Thread(target=worker, daemon=True).start()  # GATE-40-OK: model list.

    def _on_ollama_installed(self, token: int, host: str, installed: list[str]) -> None:
        if self._closed_or_closing():
            return
        self._installed_cache()[host] = list(installed)
        if (
            token != self._pull_check_token
            or self._step != _STEP_MODEL
            or self._provider != "ollama"
            or self._ollama_host != host
        ):
            return  # the step was left, or rebuilt for another answer
        placeholder: Any = getattr(self, "_pull_checking", None)
        self._pull_checking = None
        had_focus = False
        if placeholder:
            had_focus = bool(placeholder.HasFocus())
            self._body_sizer.Detach(placeholder)
            placeholder.Destroy()
        first = self._fill_ollama_pull_section(installed)
        self._body.Layout()
        self.dialog.Layout()
        if had_focus and first is not None:
            first.SetFocus()  # the line being read was replaced: stay in its place

    def _fill_ollama_pull_section(self, installed_models: list[str]) -> Any:
        """Add the section's controls; returns the first one."""
        from quill.core.ai.providers import recommended_model_guidance

        installed = set(installed_models)
        pullable = [g for g in recommended_model_guidance("ollama") if g.model not in installed]
        if not pullable:
            return self._add_text(
                "Every recommended model is already installed."
                if installed
                else "Could not reach Ollama to check installed models.",
                name="Pull a model",
            )
        self._pull_models = [g.model for g in pullable]
        self._pull_choice = wx.Choice(
            self._body, choices=[f"{g.model} — {g.framing}" for g in pullable]
        )
        self._pull_choice.SetName("Model to pull")
        # Built after its caption when the list arrives late: name it for the reader.
        set_spoken_name(self._pull_choice, "Model to pull")
        self._pull_choice.SetSelection(0)
        self._body_sizer.Add(self._pull_choice, 0, wx.EXPAND | wx.BOTTOM, 4)
        self._pull_btn = wx.Button(self._body, label="P&ull model")
        self._body_sizer.Add(self._pull_btn, 0, wx.BOTTOM, 8)
        self._pull_btn.Bind(wx.EVT_BUTTON, lambda _e: self._pull_selected_model())
        return self._pull_choice

    def _note_model_pulled(self, host: str, model: str) -> None:
        """A pull just finished: the remembered list for *host* now has *model*."""
        known = self._installed_cache().get(host)
        if known is not None and model not in known:
            known.append(model)
