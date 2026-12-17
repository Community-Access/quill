"""Bind Quill's existing app tool factories to lazily opened wx hosts."""

from importlib import import_module
from types import SimpleNamespace

from quill.core.ai.approvals import UiThreadBridge
from quill.core.ai.tool_gateway import ToolError
from quill.core.command_catalogue import agent_ok_ids, row
from quill.core.lite.parity import COMMAND_EQUIVALENTS

# No app is constructed at discovery. The tool factories close over a stable
# proxy so their per-task search results and queue IDs survive multiple calls.
APPS = (
    ("apps.inkwell_ai_task", "inkwell_task_tools", "apps.inkwell", "QuillInkwellFrame"),
    ("apps.converter_ai_task", "converter_task_tools", "apps.converter", "QuillConverterFrame"),
    ("apps.player_ai_task", "player_task_tools", "apps.player", "QuillMediaPlayerFrame"),
    ("apps.transcribe_ai_task", "transcribe_task_tools", "apps.transcribe", "QuillTranscribeFrame"),
    ("apps.beacon.ai_task", "beacon_task_tools", "apps.beacon.app", "BeaconFrame"),
    ("ui.audio_studio.studio_ai_task", "studio_preflight_tools", "apps.studio", "StudioAppFrame"),
    (
        "ui.audio_studio.studio_ai_narrative",
        "studio_narrative_tools",
        "apps.studio",
        "StudioAppFrame",
    ),
    ("ui.podcasts.cast_ai_task", "cast_task_tools", "apps.podcasts", "PodcastsAppFrame"),
    ("ui.radio.radio_ai_task", "radio_task_tools", "apps.radio", "RadioAppFrame"),
)


class App:
    def __init__(self, module, frame):
        self.module = module
        self.frame_type = frame
        self.instance = None

    def open(self):
        if self.instance is None:
            cls = getattr(import_module("quill." + self.module), self.frame_type)
            self.instance = cls()
            window = getattr(self.instance, "frame", self.instance)
            window.Show()

    def _ai_service(self):
        # The calling MCP client supplies vision. Never start another AI service.
        return SimpleNamespace(connection_in_use="mcp", can_do=lambda cap: True)

    def __getattr__(self, name):
        if self.instance is None:
            raise ToolError("The desktop host is not open.")
        return getattr(self.instance, name)

    def __setattr__(self, name, value):
        if name in {"module", "frame_type", "instance"}:
            object.__setattr__(self, name, value)
        else:
            setattr(self.instance, name, value)


class Desktop:
    def __init__(self, post, review):
        self.bridge = UiThreadBridge(post)
        self.review = review
        self.apps = {}
        self.editor = App("ui.main_frame", "MainFrame")
        self.discovering = True

    def tools(self):
        hosts = {}
        for module, factory, source, frame in APPS:
            host = hosts.setdefault(source, App(source, frame))
            build = getattr(import_module("quill." + module), factory)
            tools = build(host, self)
            for tool in tools:
                self.apps[tool.wire_name] = host
                yield tool
        self.discovering = False

    def prepare(self, name):
        app = self.apps[name]
        if app.instance is None:
            if not self.review.confirm(f"Open {app.frame_type} for the connected MCP agent?"):
                raise ToolError("Opening this desktop app was declined.")
            self.on_ui(app.open)

    def preview(self, title, text):
        return self.review.confirm(title + "\n" + text)

    def note(self, text):
        self.review.note(text)

    def on_ui(self, fn, default=None):
        if self.discovering:
            return fn()
        return self.bridge.call(fn, default=default)

    def desktop_commands(self):
        """List all Quill agent-approved desktop command IDs, including Lite aliases."""
        return {key: row(key, app).title for app in ("quill", "lite") for key in agent_ok_ids(app)}

    def desktop_run(self, command_id: str):
        """Request a listed action on the desktop Quill editor, separate from the doc buffer."""
        if command_id in agent_ok_ids("lite"):
            command_id = COMMAND_EQUIVALENTS[command_id.removeprefix("lite.")]
        if command_id not in agent_ok_ids("quill"):
            raise ToolError("Use a command from desktop_commands.")
        if not self.review.confirm(f"Run {row(command_id).title} in the desktop Quill editor?"):
            raise ToolError("Desktop command declined.")

        def invoke():
            self.editor.open()
            commands = self.editor.commands
            if not commands.get(command_id):
                raise ToolError("This command is unavailable in this editor.")
            reason = commands.unavailable_reason(command_id)
            if reason:
                raise ToolError(reason)
            commands.run(command_id)
            return "Dispatched " + command_id

        return self.on_ui(invoke)
