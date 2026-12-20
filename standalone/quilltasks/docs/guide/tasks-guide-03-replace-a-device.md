# Replace a device

Moving to another computer? You can bring your synced tasks with you. Try this with a fictional workspace in the [private-sync development setup](../../private-sync/README.md). Have your workspace ID and a current test account token ready. If the old device still has offline edits, sync it when you can. Those edits stay on that device until they reach the service.

## If you still have a trusted device

1. On the replacement, open **Replace a device** in the browser or start the desktop with `python native.py --replace`. Choose **Ask a trusted device**. On desktop, choose where to save the new profile.
2. Enter the workspace ID and account token. Submit the request. Leave this screen open.
3. On the unlocked trusted device, use the **Devices** menu on desktop or **Approve another device** on the web. Read or copy the full pairing text directly from the replacement screen through a separate trusted channel. Approve only the device you recognize.
4. On the replacement, choose **Check approval**. If the request is still pending, finish the approval step. After ten minutes, an unapproved request expires. Cancel and start again with fresh pairing text.

## If the old device is gone

Choose **Use offline recovery kit** instead. Enter the workspace ID and token, then paste the kit from your offline copy. Keep the private kit on your own device. If recovery fails, check that you selected the kit for this workspace and that your account token is current. You can cancel and try again. Without a trusted device or its matching kit, account sign-in alone cannot recover the workspace key.

## When your tasks appear

The replacement can now fetch synced tasks. Desktop setup creates a new profile and leaves your old profile intact. The browser keeps its unlocked key in memory for this tab. Closing the tab ends that session. Revoking a device stops future sync. Data already stored on it may still be readable.

---

- Previous: [Try sync](tasks-guide-02-try-sync.html)
- [Contents](../userguide.html)
