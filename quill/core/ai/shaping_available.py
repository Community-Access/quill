"""What Shapes the AI: everything set up on this computer (#2538).

The first of the inventory's two scopes: what *exists* and can change what the
AI does. Listing a source here never means a task read it; that is the other
scope, in :mod:`quill.core.ai.shaping_inventory`, which re-exports
:func:`available_rows`.

Read-only and local: nothing here writes, changes a setting or sends anything.

wx-free and strict-typed.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.ai.shaping_rows import (
    AVAILABLE,
    InventoryRequest,
    ShapingRow,
    _connection_name,
    _count,
    _preview,
)

__all__ = ["available_rows"]


def _connection_rows(request: InventoryRequest) -> list[ShapingRow]:
    settings = request.settings
    connection = request.connection or str(getattr(settings, "ai_connection", "") or "")
    models = {
        "copilot": str(getattr(settings, "ai_copilot_model", "") or ""),
        "codex": str(getattr(settings, "ai_codex_model", "") or ""),
        "own_key": str(getattr(settings, "ai_own_key_model", "") or ""),
    }
    model = models.get(connection, "")
    sentence = f"AI in use: {_connection_name(connection)}"
    sentence += f", model {model}." if model else "."
    rows = [
        ShapingRow(
            AVAILABLE,
            "connection",
            sentence,
            "Change it in Choose Your AI. Each connection has its own model and its own rules "
            "about what it may be sent.",
        )
    ]
    delivery = str(getattr(settings, "ai_answer_delivery", "") or "")
    if delivery:
        rows.append(
            ShapingRow(
                AVAILABLE,
                "answer_delivery",
                f"Answers arrive as: {delivery.replace('_', ' ')}.",
                "The Answer Delivery setting. It changes how an answer reaches you, "
                "not what the AI is told.",
            )
        )
    return rows


def _custom_instruction_rows() -> list[ShapingRow]:
    from quill.core.ai import custom_instructions

    try:
        instructions = custom_instructions.load_instructions()
        path = custom_instructions._instructions_path()  # noqa: SLF001 - its one store
    except Exception:  # noqa: BLE001 - an unreadable store is "none", said below
        instructions, path = {}, None
    changed = [item for item in instructions.values() if item.is_customised()]
    off = [item for item in instructions.values() if not item.enabled]
    if not changed and not off:
        return [
            ShapingRow(
                AVAILABLE,
                "custom_instructions",
                "Custom instructions: none changed. Every AI command uses its built-in "
                "instruction.",
                "Custom instructions are edited in QUILL's AI settings.",
            )
        ]
    rows = [
        ShapingRow(
            AVAILABLE,
            "custom_instruction",
            f"Custom instruction for {item.title}: yours replaces the built-in one.",
            _preview(item.user_prompt),
            path if path is not None and path.is_file() else None,
        )
        for item in sorted(changed, key=lambda item: item.title.lower())
    ]
    rows.extend(
        ShapingRow(
            AVAILABLE,
            "custom_instruction_off",
            f"Custom instruction for {item.title}: turned off.",
            "",
            path if path is not None and path.is_file() else None,
        )
        for item in sorted(off, key=lambda item: item.title.lower())
    )
    return rows


def _writing_rows(document_path: Path | None) -> list[ShapingRow]:
    from quill.core.ai import writing_instructions as writing

    rows: list[ShapingRow] = []
    try:
        loaded = writing.load_instructions(document_path)
        global_path = writing.global_instructions_path()
    except Exception:  # noqa: BLE001 - an unreadable file is "none"
        return rows
    if loaded.global_text.strip():
        rows.append(
            ShapingRow(
                AVAILABLE,
                "writing_global",
                "Writing instructions for every document: "
                f"{_count(len(loaded.global_text.split()), 'word')}. Ask Quill follows them.",
                _preview(loaded.global_text),
                global_path,
                editable=True,
            )
        )
    else:
        rows.append(
            ShapingRow(
                AVAILABLE,
                "writing_global",
                "Writing instructions for every document: none written.",
                "Writing Instructions, in QUILL's AI menu, opens this file.",
            )
        )
    sidecar = writing.document_instructions_path(document_path)
    if sidecar is not None and loaded.document_text.strip():
        rows.append(
            ShapingRow(
                AVAILABLE,
                "writing_document",
                f"Writing instructions for this document only, in {sidecar.name}: "
                f"{_count(len(loaded.document_text.split()), 'word')}.",
                _preview(loaded.document_text),
                sidecar,
                editable=True,
            )
        )
    return rows


def _library_rows(data_dir: Path) -> list[ShapingRow]:
    rows: list[ShapingRow] = []
    try:
        from quill.core.ai.family_prompts import FamilyPromptStore, family_store_path

        store_path = family_store_path()
        prompts = [p for p in FamilyPromptStore(store_path).prompts() if p.source == "user"]
    except Exception:  # noqa: BLE001 - an unreadable store is "none"
        store_path, prompts = None, []
    if prompts:
        names = ", ".join(p.name for p in prompts[:12])
        rows.append(
            ShapingRow(
                AVAILABLE,
                "prompts",
                f"Saved prompts: {_count(len(prompts), 'prompt')} of your own. A prompt "
                "shapes the AI only when you choose it.",
                names + (", and more." if len(prompts) > 12 else "."),
                store_path if store_path is not None and store_path.is_file() else None,
            )
        )
    else:
        rows.append(ShapingRow(AVAILABLE, "prompts", "Saved prompts: none of your own."))
    try:
        from quill.core.skill_store import SkillStore

        skills_dir = Path(data_dir) / "skills"
        skills = SkillStore(skills_dir).all()
    except Exception:  # noqa: BLE001
        skills_dir, skills = None, []
    on = [s for s in skills if s.enabled]
    if skills:
        rows.append(
            ShapingRow(
                AVAILABLE,
                "skills",
                f"Skills: {_count(len(skills), 'skill')} installed, {len(on)} turned on. "
                "A skill runs only when you start it.",
                ", ".join(s.name for s in on) + "." if on else "",
                skills_dir if skills_dir is not None and skills_dir.is_dir() else None,
            )
        )
    else:
        rows.append(ShapingRow(AVAILABLE, "skills", "Skills: none installed."))
    try:
        from quill.core.ai.agent_catalog import load_catalog, user_agents_dir

        agents_dir = user_agents_dir()
        agents = list(load_catalog(agents_dir).agents) if agents_dir.is_dir() else []
    except Exception:  # noqa: BLE001
        agents_dir, agents = None, []
    if agents:
        rows.append(
            ShapingRow(
                AVAILABLE,
                "agents",
                f"Agents of your own: {_count(len(agents), 'agent')}. Each carries its "
                "own instructions, used only when you run that agent.",
                ", ".join(a.display_name for a in agents) + ".",
                agents_dir,
            )
        )
    else:
        rows.append(
            ShapingRow(
                AVAILABLE,
                "agents",
                "Agents of your own: none. The built-in agents use QUILL's own instructions.",
            )
        )
    return rows


def _memory_row() -> ShapingRow:
    return ShapingRow(
        AVAILABLE,
        "memory",
        "Memory: QUILL keeps no memory of earlier conversations. Each task starts fresh.",
        "Nothing you asked before is sent with a new task, and nothing is stored with "
        "an AI service to be recalled later. A project task is told what the earlier "
        "turns of the same task did, from the transcript QUILL keeps on this computer; "
        "closing the task window ends that.",
    )


def _project_rows(request: InventoryRequest) -> list[ShapingRow]:
    project = request.project
    if project is None:
        return []
    from quill.core.ai.project import is_secret_path, scrub
    from quill.core.ai.project_store import (
        find_instruction_files,
        instruction_choice,
        instruction_scope,
    )

    rows: list[ShapingRow] = []
    data_dir = Path(request.data_dir)
    try:
        files = find_instruction_files(project)
        choice = instruction_choice(data_dir, project)
    except Exception:  # noqa: BLE001 - a project that cannot be walked has no rows
        files, choice = [], ""
    answer = {
        "yes": "You chose to use them, so a project task is sent them.",
        "no": "You chose not to use them, so no task is sent them.",
        "": "You have not been asked yet, so no task has been sent them.",
    }[choice]
    if not files:
        rows.append(
            ShapingRow(
                AVAILABLE,
                "project_notes",
                f"Project {project.name}: no agent instruction files were found.",
            )
        )
    else:
        rows.append(
            ShapingRow(
                AVAILABLE,
                "project_notes",
                f"Project {project.name}: {_count(len(files), 'agent instruction file')}. {answer}",
                "These are the project's text, not your instructions: nothing in them can "
                "approve a command, a write or a change of plan.",
            )
        )
    for rel in files:
        if is_secret_path(rel):
            continue
        try:
            text = scrub(project.read_text(rel))
        except Exception:  # noqa: BLE001 - listed, with the reason it has no preview
            text = ""
        scope = instruction_scope(rel, text)
        where = f", for {scope}" if scope else ", for the whole project"
        rows.append(
            ShapingRow(
                AVAILABLE,
                "project_note",
                f"Instruction file {rel}{where}: {_count(len(text.split()), 'word')}.",
                _preview(text) or "This file could not be read.",
                project.root / rel,
                editable=True,
            )
        )
    rows.extend(_project_permission_rows(request))
    return rows


def _project_permission_rows(request: InventoryRequest) -> list[ShapingRow]:
    project = request.project
    data_dir = Path(request.data_dir)
    rows: list[ShapingRow] = []
    connection = request.connection or str(getattr(request.settings, "ai_connection", "") or "")
    try:
        from quill.core.ai.vendor_tools import (
            VendorToolChoices,
            engine_for_harness,
            vendor_tools_sentence,
        )

        engine = engine_for_harness(connection)
        enabled = (
            VendorToolChoices(data_dir, project.key).enabled(engine) if engine else frozenset()
        )
        if enabled:
            rows.append(
                ShapingRow(
                    AVAILABLE,
                    "engine_tools",
                    vendor_tools_sentence(engine, enabled),
                    "Turned on in Engine Tools for This Project. Each use still asks first.",
                )
            )
        else:
            rows.append(
                ShapingRow(
                    AVAILABLE,
                    "engine_tools",
                    "Engine tools for this project: none turned on. The task uses "
                    "QUILL's own tools only.",
                )
            )
    except Exception:  # noqa: BLE001 - a store that cannot be read adds no row
        pass
    try:
        from quill.core.ai.command_runner import AllowList

        allow = AllowList(data_dir, project.key)
        entries = allow.entries()
        if allow.bypass:
            rows.append(
                ShapingRow(
                    AVAILABLE,
                    "commands_bypass",
                    "Commands in this project run without asking. Ask First, in the task "
                    "window, turns that off.",
                    path=allow.path if allow.path.is_file() else None,
                )
            )
        rows.append(
            ShapingRow(
                AVAILABLE,
                "commands_allowed",
                f"Commands that run without asking in this project: {len(entries)}."
                if entries
                else "Commands that run without asking in this project: none.",
                "\n".join(entries),
                allow.path if allow.path.is_file() else None,
            )
        )
    except Exception:  # noqa: BLE001
        pass
    return rows


def available_rows(request: InventoryRequest) -> list[ShapingRow]:
    """Everything set up on this computer that can change what the AI does."""
    rows: list[ShapingRow] = []
    rows.extend(_connection_rows(request))
    rows.extend(_custom_instruction_rows())
    rows.extend(_writing_rows(request.document_path))
    rows.extend(_library_rows(Path(request.data_dir)))
    rows.append(_memory_row())
    rows.extend(_project_rows(request))
    return rows
