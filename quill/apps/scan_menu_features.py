"""Scan feature menu rows, separated from the ordered menu table."""


def feature_rows(self):
    """Every row the features offer, by key: (label, handler)."""
    rows = [
        *self.session_commands(),
        *self.recovery_commands(),
        *self.alt_text_commands(),
        *self.revise_commands(),
        *self.all_pages_commands(),
        *self.scribe_file_commands(),
        *self.tray.view_commands(),
        *self.repeat_commands(),
        *self.compare_commands(),
        *self.inbox_commands(),
        *self.book_commands(),
        *self.proofread_commands(),
        *self.afterwards_commands(),
        *self.arrivals_commands(),
        *self.describe_commands(),
        *self.system_commands(),
        *self.camera_commands(),
        *self.phone_wifi_commands(),
        *self.portable_phone_commands(),
        *self.connect_commands(),
        *self.diagnose_commands(),
        *self.settings_commands(),
        *self.failed_jobs_commands(),
    ]
    return {key: (label, action) for key, label, action in rows}
