"""Exercise the two browser replacement routes on the live disposable API."""

import json

from enrolled import b64


def browser_replacement(browser, trusted, owner, store, kit, port, expire_candidate):
    root = f"http://127.0.0.1:{port}"
    secret_posts = []

    def opened(mode):
        p = browser.new_page()
        p.on("request", lambda r: secret_posts.append(r.post_data or ""))
        p.goto(root)
        p.get_by_role("button", name=mode).press("Enter")
        p.get_by_label("Workspace ID", exact=True).fill(store.vault)
        p.get_by_label("Account access token", exact=True).fill(owner.token)
        return p

    page = opened("Ask a trusted device")
    page.get_by_role("button", name="Request approval").press("Enter")
    field = page.get_by_label("Pairing text")
    field.wait_for()
    text = field.input_value()
    page.get_by_role("button", name="Check approval").press("Enter")
    page.get_by_text("Still pending.", exact=False).wait_for()
    trusted.get_by_role("button", name="Approve another device").press("Enter")
    trusted.get_by_label("Pairing text").fill(text.split(".")[0] + "." + b64(bytes(32)))
    trusted.get_by_role("button", name="Approve matched device").press("Enter")
    trusted.get_by_text("Public keys differ.", exact=False).wait_for()
    trusted.get_by_label("Pairing text").fill(text)
    trusted.get_by_role("button", name="Approve matched device").press("Enter")
    trusted.get_by_text("Device approved.", exact=False).wait_for()
    page.get_by_role("button", name="Check approval").press("Enter")
    page.get_by_text("Replacement device unlocked. Inbox ready.").wait_for()
    assert page.get_by_role("listitem").count() == 1
    owner.request("POST", "/devices/" + text.split(".")[0] + "/revoke")
    page.get_by_role("button", name="Refresh tasks").press("Enter")
    page.get_by_text("Unable to unlock or sync.", exact=False).wait_for()
    page.close()

    page = opened("Ask a trusted device")
    page.get_by_role("button", name="Request approval").press("Enter")
    page.get_by_label("Pairing text").wait_for()
    expire_candidate(page.get_by_label("Pairing text").input_value().split(".")[0])
    page.get_by_role("button", name="Check approval").press("Enter")
    page.get_by_text("Pairing expired.", exact=False).wait_for()
    page.get_by_role("button", name="Cancel").press("Enter")
    assert page.get_by_role("button", name="Ask a trusted device").evaluate(
        "e=>e===document.activeElement"
    )
    page.close()

    page = opened("Use offline recovery kit")
    submit = page.get_by_role("button", name="Recover workspace")
    submit.press("Enter")
    page.get_by_text("Paste the complete offline kit for this workspace.").wait_for()
    full = dict(vault=store.vault, **kit)
    page.get_by_label("Offline kit JSON").fill(json.dumps({**full, "private": b64(bytes(32))}))
    submit.press("Enter")
    page.get_by_text("This kit cannot unlock the workspace.", exact=False).wait_for()
    page.get_by_label("Offline kit JSON").fill(json.dumps(full))
    submit.press("Enter")
    page.get_by_text("Replacement device unlocked. Inbox ready.").wait_for()
    assert page.get_by_role("listitem").count() == 1
    assert page.evaluate("localStorage.length===0 && sessionStorage.length===0")
    assert all(kit["private"] not in body and b64(store.key) not in body for body in secret_posts)
    page.close()
    print(
        "PASS Chromium approval, independent key comparison, pending/expired/cancel/revoked, "
        "missing and wrong kit, recovery and request privacy"
    )
