"""Drive Cast export worker callbacks deterministically, without a native event loop."""


class ExportJobs:
    def __init__(self):
        self.pending = []

    def submit(self, name, work, *, on_success, on_failure, **kwargs):
        self.pending.append((work, on_success, on_failure))

    def finish(self, token=None):
        from quill.stability.task_manager import CancellationToken

        work, done, failed = self.pending.pop(0)
        try:
            result = work(cancellation_token=token or CancellationToken())
        except Exception as error:
            failed("copy", error)
        else:
            done("copy", result)
