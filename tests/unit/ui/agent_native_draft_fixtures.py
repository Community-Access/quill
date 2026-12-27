"""Native composer contract for explicitly headless task-window adapter tests."""

from quill.core.ai.conversation_model import ConversationModel
from quill.ui.agent_native_draft import NativeDraftLease


class DraftControl:
    def __init__(self, text=""):
        self.text = text
        self.selection = (0, 0)
        self.caret = 0
        self.draft_revision = 0
        self.dead = False
        self.editable = True

    def GetValue(self):
        return self.text

    def GetSelection(self):
        return self.selection

    def GetInsertionPoint(self):
        return self.caret

    def IsBeingDeleted(self):
        return self.dead

    def IsEditable(self):
        return self.editable

    def IsEnabled(self):
        return True

    def ChangeValue(self, text):
        self.draft_revision += 1
        self.text = text
        self.caret = 0
        self.selection = (0, 0)

    SetValue = ChangeValue

    def Clear(self):
        self.ChangeValue("")

    def SetSelection(self, start, end):
        self.draft_revision += 1
        self.selection = (start, end)
        self.caret = end

    def SetInsertionPoint(self, caret):
        self.SetSelection(caret, caret)

    def SetInsertionPointEnd(self):
        self.SetInsertionPoint(len(self.text))


def bind_draft(window):
    """Bind a fake controller to the same lease contract as its native peer."""
    control = window.instruction
    if not isinstance(control, DraftControl):
        control.draft_revision = 0
        control.GetSelection = lambda: (0, 0)
        control.GetInsertionPoint = lambda: 0
        control.IsBeingDeleted = lambda: False
        control.IsEditable = lambda: True
        control.IsEnabled = lambda: True
    if not hasattr(window, "_model"):
        window._model = ConversationModel()
    window._draft_lease = NativeDraftLease(window)
    return window._draft_lease
