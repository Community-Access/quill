"""Start the standalone QUILL Scan application."""


def main():
    import sys

    if sys.argv[1:2] == ["--quill-scan-twain"]:
        from quill.io.scanning.twain_helper import main

        return main()
    if sys.argv[1:2] == ["--quill-scan-wpd-helper"]:
        from quill.io.scanning.portable_device import dispatch_helper_mode

        if dispatch_helper_mode():
            return 0
    from quill.apps.scan import main as launch_scan

    return launch_scan()


if __name__ == "__main__":
    raise SystemExit(main())
