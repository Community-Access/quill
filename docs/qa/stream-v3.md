# Stream V3 card reader automated checks

Run `python -m pytest tests/unit/core/test_vr_stream.py` with synthetic audio,
temporary directories and mocked Windows volume and eject operations.
Never write to a physical card or format media in these tests.

- Exercise Cast’s Edit menu command (Alt+Shift+J). Keep Alt+Shift+V for
  Favorites. Test download preparation, review, Send and eject handling.
- Check the destination under `$VRPodcasts/podcasts/Show`, date ordering,
  filename limits, collisions, available space and FAT32 limits.
- Simulate cancellation, a changed volume, an interrupted copy and a failed
  eject. Keep existing files intact and check retry behavior.
- Check the audio codec and conversion path using synthetic inputs.

## Scope

The reader path does not enable sync, removal, cable transfers or other
models. Keep ownership and confirmation checks separate from copying.
