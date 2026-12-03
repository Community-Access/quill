"""Start the standalone QUILL Scan application."""


def main():
    from quill.apps.scan import main as launch_scan

    return launch_scan()


if __name__ == "__main__":
    raise SystemExit(main())
