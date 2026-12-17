# Quill for MCP clients

Use the Windows desktop session for scanning, editing, project work and Quill
apps. The calling agent performs language and vision tasks. Quill supplies the
instructions through MCP prompts or the quill_prompts and quill_prompt tools.
No extra model credentials, periodic calls or background AI jobs are required.
Document content returned to the calling agent may reach its model provider.

## Windows setup

From a checkout with Quill's UI and OCR dependencies installed in .venv, run
the following in PowerShell. Install a matching native PageScan wheel from the
quillscan-pagescan build for hardware scanning. Individual apps also need their
usual runtime dependencies, devices and accounts.

```powershell
.\.venv\Scripts\python.exe -m pip install -r quill/mcp_server/requirements.txt
codex mcp add quill -- "$PWD\.venv\Scripts\python.exe" -u "$PWD\scripts\quill_mcp.py" --desktop --root "$HOME\Quill"
```

Other stdio clients can use the same executable and arguments. Omit --desktop
for headless use or replace it with --scan-only for just the scan tools.

## Connecting from another computer

For a client on a Mac, register the relay instead of the direct command above.
Keep Windows signed in to the same account used for SSH. The remote command
below assumes cmd.exe, a checkout named quill in the Windows home folder, and
an existing key-based SSH alias named windows-pc. Adjust those names as needed.
Run from a local checkout in zsh or bash.

```sh
python3 -m venv .venv-relay
py="$PWD/.venv-relay/bin/python"
"$py" -m pip install mcp==1.30.0
relay="$PWD/scripts/quill_ssh_mcp.py"
args=(--cache "$PWD/.venv-relay/catalog.json" -- /usr/bin/ssh -T -oBatchMode=yes -oConnectTimeout=7 -oServerAliveInterval=15 -oServerAliveCountMax=2 windows-pc 'cd quill && .venv\Scripts\python.exe -u scripts\quill_windows_stdio.py')
"$py" "$relay" --refresh "${args[@]}"
codex mcp add quill -- "$py" -u "$relay" "${args[@]}"
```

Refresh once with Windows online and again after tool or prompt definitions
change. Keep the relay, interpreter and cache at their registered paths.
Restart the client if it already loaded its server list.

Discovery reads cached schemas and prompt descriptions locally. A tool call
or prompt request starts SSH automatically. Windows uses a temporary on-demand
Task Scheduler entry to launch Quill in the signed-in desktop and communicates
over local user-restricted pipes. There is no network listener for MCP.
An unavailable PC leaves discovery working. The next call tries to connect
again. A dropped call is never automatically replayed. Check for side effects
before retrying and reopen saved documents after a session loss.

## Using the tools

* Start with scan_status and project_list. Use paths relative to the Windows
  Quill folder. Try scan_import on an image or PDF, then scan_text on page 1.
  Save work with scan_export or doc_save_as before disconnecting. In-memory
  pages and editor buffers belong to a single connection.
* Use project_review to review staged file edits. Project commands are disabled
  unless a direct launch explicitly supplies --allow-commands. Use the calling
  agent's web tools when no Quill search provider is configured.
* Desktop tools launch their own app windows on demand. Some workflows require
  interaction on the PC. Use desktop_commands to discover supported commands.
  The file workspace applies to document and project tools. Desktop apps
  retain their own access to user files, accounts and devices.
* Use a client supporting MCP form elicitation for protected actions. Missing
  or declined approval prevents the action.

## Approvals depend on your MCP client

Every protected action -- a document or project write, a project command, a
camera, scanner or clipboard capture, sharing a page picture, or opening a
desktop app -- asks for approval through the MCP client's form elicitation.
Quill cannot see who answered that form. **If your client is set to accept
elicitation requests automatically, every write and every command is approved
without you seeing it.** Turn off any auto-accept, "yolo" or always-allow mode
for elicitation in the client before connecting it to Quill, and do not pass
--allow-commands to a server whose client you have not checked.

## Safe Mode and the activity log

The server does not start in Safe Mode (QUILL_SAFE_MODE=1 or --safe-mode). It
prints the reason on standard error and exits, offering no tools.

Tool calls, approvals and applied edits are recorded in mcp-activity.json in
the logs folder of the Quill data folder. Free text is redacted the same way
as Quill's other logs, and only the newest 1,000 entries are kept.

## Optional Granite Docling OCR on Windows

In QUILL Scan on Windows x64, open **Read > Reading models and settings**.
Choose **Granite Docling 258M**, then **Install Granite Docling** and confirm.
Setup includes a private Python runtime and an offline test with a generated
image. Every package is installed from a hashed lock (CPU-only PyTorch), so a
package that does not match its recorded SHA-256 is refused. Allow 12 GB of free space. The server finds the managed installation
automatically when it runs as the same user with the same model folder. A
Docling executable chosen in Scan's settings, or QUILL_DOCLING_PATH, is used
before the managed installation, which is used before docling on PATH.

For manual setup, install Docling in a separate environment and cache
the ibm-granite/granite-docling-258M model before use. Set QUILL_DOCLING_PATH
to the absolute path to docling.exe for the signed-in user. On Windows with
Transformers 5.27.1, USE_HUB_KERNELS=0 in that environment allows standard
PyTorch GPU inference without optional Triton kernels.

Start a fresh session. Look for granite-docling-258m in scan_status, then test
one page with scan_recognize and that engine. Check the returned problem field
and inspect the text. Discovery verifies the executable only. Quill runs the
model offline. Allow time for model startup and generation, up to 600 seconds
per page. Use single-page requests for technical material and check formulas
and indentation against the source.

## Reading a selection from a large PDF

Pass a single PDF and a list of one-based page numbers to scan_import.

```json
{"paths": ["reference.pdf"], "pages": [1, 2000, 4213]}
```

The file stays intact. Only selected pages enter the session, in request order.
For an empty session, scan_text page 2 now reads source page 2000. The result
maps each session page to its source page. With ocr set to false, the two lists
are pages and source_pages. Existing PDF text is preserved. Use scan_recognize
to run a different engine on a session page. Export and clear before exceeding
500 session pages. Refresh the relay catalog after updating the server.
