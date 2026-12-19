"""SQLite + FTS5 persistence for QUILL Social (PRD 30, 31).

WAL mode, foreign keys on, transactional writes, and an FTS5 index over posts
and drafts for fast local search (PRD 26, 35). The store is the single source
of truth for the local-first experience (PRD 6.6): reading, drafting,
organizing, and reviewing schedules all work with no network.

Two rules from the PRD are enforced here:

- Cache eviction never removes drafts, notes, schedules, folders, campaigns, or
  delivery history (PRD 30). Only ``SocialItem`` rows are disposable cache.
- Re-fetching a post preserves local-only state -- read, flagged, folders,
  tags -- so a background refresh never marks a read post unread or drops the
  folder a user filed it in (PRD 12.5).

The class is wx-free so it can be unit-tested headlessly, following the
``quill_beacon.db`` precedent.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from quill.apps.social.model import (
    Account,
    Campaign,
    Draft,
    Folder,
    Note,
    PublicationPlan,
    ReadingPosition,
    SavedSearch,
    SocialItem,
    Workspace,
    now_ms,
)
from quill.apps.social.timeline_store import SCHEMA as SCHEMA
from quill.apps.social.timeline_store import SCHEMA_VERSION as SCHEMA_VERSION
from quill.apps.social.timeline_store import TimelineStoreMixin as TimelineStoreMixin
from quill.apps.social.timeline_store import _fts_query as _fts_query


class SocialStore(TimelineStoreMixin):
    """Local-first persistence. All writes are transactional."""

    def __init__(self, path: str | Path, *, check_same_thread: bool = True) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.path), check_same_thread=check_same_thread)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("PRAGMA busy_timeout=5000")
        self._migrate()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> SocialStore:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- schema ---------------------------------------------------------------

    def _migrate(self) -> None:
        self.conn.executescript(SCHEMA)
        self.conn.execute(
            "INSERT OR IGNORE INTO schema_meta(key, value) VALUES('version', ?)",
            (str(SCHEMA_VERSION),),
        )
        self.conn.commit()
        row = self.conn.execute("SELECT value FROM schema_meta WHERE key='version'").fetchone()
        current = int(row["value"]) if row else 1
        if current > SCHEMA_VERSION:
            raise RuntimeError(f"store schema v{current} is newer than engine v{SCHEMA_VERSION}")
        # Future additive migrations land here, mirroring quill_beacon.db.

    # -- workspaces -----------------------------------------------------------

    def put_workspace(self, ws: Workspace) -> Workspace:
        with self.conn:
            self.conn.execute(
                """INSERT INTO workspaces (workspace_id, name, position, created)
                   VALUES (:workspace_id, :name, :position, :created)
                   ON CONFLICT(workspace_id) DO UPDATE SET
                   name=excluded.name, position=excluded.position""",
                ws.to_row(),
            )
        return ws

    def list_workspaces(self) -> list[Workspace]:
        rows = self.conn.execute("SELECT * FROM workspaces ORDER BY position, created").fetchall()
        return [Workspace.from_row(dict(r)) for r in rows]

    # -- accounts -------------------------------------------------------------

    def put_account(self, account: Account) -> Account:
        with self.conn:
            self.conn.execute(
                """INSERT INTO accounts (account_id, network, handle, display_name,
                   instance, did, local_alias, workspace_id, is_default, paused,
                   color, signature, created)
                   VALUES (:account_id, :network, :handle, :display_name, :instance,
                   :did, :local_alias, :workspace_id, :is_default, :paused, :color,
                   :signature, :created)
                   ON CONFLICT(account_id) DO UPDATE SET
                   network=excluded.network, handle=excluded.handle,
                   display_name=excluded.display_name, instance=excluded.instance,
                   did=excluded.did, local_alias=excluded.local_alias,
                   workspace_id=excluded.workspace_id, is_default=excluded.is_default,
                   paused=excluded.paused, color=excluded.color,
                   signature=excluded.signature""",
                account.to_row(),
            )
        return account

    def get_account(self, account_id: str) -> Account | None:
        row = self.conn.execute(
            "SELECT * FROM accounts WHERE account_id=?", (account_id,)
        ).fetchone()
        return Account.from_row(dict(row)) if row else None

    def list_accounts(self, *, include_paused: bool = True) -> list[Account]:
        where = "" if include_paused else "WHERE paused=0"
        rows = self.conn.execute(f"SELECT * FROM accounts {where} ORDER BY created").fetchall()
        return [Account.from_row(dict(r)) for r in rows]

    def delete_account(self, account_id: str) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM accounts WHERE account_id=?", (account_id,))
            self.conn.execute(
                "DELETE FROM item_fts WHERE item_id IN "
                "(SELECT item_id FROM items WHERE account_id=?)",
                (account_id,),
            )
            self.conn.execute("DELETE FROM items WHERE account_id=?", (account_id,))

    # -- drafts ---------------------------------------------------------------

    def put_draft(self, draft: Draft) -> Draft:
        draft.updated = now_ms()
        with self.conn:
            self.conn.execute(
                """INSERT INTO drafts (draft_id, text, targets, visibility,
                   content_warning, lang, in_reply_to, quote_of, thread_mode, media,
                   poll, variants, campaign_id, name, local_only, created, updated,
                   version)
                   VALUES (:draft_id, :text, :targets, :visibility, :content_warning,
                   :lang, :in_reply_to, :quote_of, :thread_mode, :media, :poll,
                   :variants, :campaign_id, :name, :local_only, :created, :updated,
                   :version)
                   ON CONFLICT(draft_id) DO UPDATE SET
                   text=excluded.text, targets=excluded.targets,
                   visibility=excluded.visibility,
                   content_warning=excluded.content_warning, lang=excluded.lang,
                   in_reply_to=excluded.in_reply_to, quote_of=excluded.quote_of,
                   thread_mode=excluded.thread_mode, media=excluded.media,
                   poll=excluded.poll, variants=excluded.variants,
                   campaign_id=excluded.campaign_id, name=excluded.name,
                   local_only=excluded.local_only, updated=excluded.updated,
                   version=excluded.version""",
                draft.to_row(),
            )
        return draft

    def get_draft(self, draft_id: str) -> Draft | None:
        row = self.conn.execute("SELECT * FROM drafts WHERE draft_id=?", (draft_id,)).fetchone()
        return Draft.from_row(dict(row)) if row else None

    def list_drafts(self, *, campaign_id: str | None = None) -> list[Draft]:
        if campaign_id:
            rows = self.conn.execute(
                "SELECT * FROM drafts WHERE campaign_id=? ORDER BY updated DESC",
                (campaign_id,),
            ).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM drafts ORDER BY updated DESC").fetchall()
        return [Draft.from_row(dict(r)) for r in rows]

    def delete_draft(self, draft_id: str) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM drafts WHERE draft_id=?", (draft_id,))

    # -- folders --------------------------------------------------------------

    def put_folder(self, folder: Folder) -> Folder:
        with self.conn:
            self.conn.execute(
                """INSERT INTO folders (folder_id, name, parent_id, kind, rule,
                   position, created)
                   VALUES (:folder_id, :name, :parent_id, :kind, :rule, :position,
                   :created)
                   ON CONFLICT(folder_id) DO UPDATE SET
                   name=excluded.name, parent_id=excluded.parent_id,
                   kind=excluded.kind, rule=excluded.rule,
                   position=excluded.position""",
                folder.to_row(),
            )
        return folder

    def list_folders(self, *, kind: str | None = None) -> list[Folder]:
        if kind:
            rows = self.conn.execute(
                "SELECT * FROM folders WHERE kind=? ORDER BY position, name", (kind,)
            ).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM folders ORDER BY position, name").fetchall()
        return [Folder.from_row(dict(r)) for r in rows]

    def delete_folder(self, folder_id: str) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM folders WHERE folder_id=?", (folder_id,))
            self.conn.execute("DELETE FROM folder_members WHERE folder_id=?", (folder_id,))

    def add_to_folder(self, folder_id: str, item_id: str) -> None:
        with self.conn:
            pos = self.conn.execute(
                "SELECT COALESCE(MAX(position), -1) + 1 AS p FROM folder_members WHERE folder_id=?",
                (folder_id,),
            ).fetchone()["p"]
            self.conn.execute(
                "INSERT OR IGNORE INTO folder_members(folder_id, item_id, position) "
                "VALUES(?, ?, ?)",
                (folder_id, item_id, pos),
            )

    def remove_from_folder(self, folder_id: str, item_id: str) -> None:
        with self.conn:
            self.conn.execute(
                "DELETE FROM folder_members WHERE folder_id=? AND item_id=?",
                (folder_id, item_id),
            )

    def list_folder_items(self, folder_id: str) -> list[SocialItem]:
        rows = self.conn.execute(
            """SELECT i.* FROM folder_members m JOIN items i ON i.item_id = m.item_id
               WHERE m.folder_id=? ORDER BY m.position""",
            (folder_id,),
        ).fetchall()
        return [SocialItem.from_row(dict(r)) for r in rows]

    # -- notes ----------------------------------------------------------------

    def put_note(self, note: Note) -> Note:
        note.updated = now_ms()
        with self.conn:
            self.conn.execute(
                """INSERT INTO notes (note_id, target_type, target_id, text, alias,
                   follow_up_at, tags, confidential, created, updated)
                   VALUES (:note_id, :target_type, :target_id, :text, :alias,
                   :follow_up_at, :tags, :confidential, :created, :updated)
                   ON CONFLICT(note_id) DO UPDATE SET
                   text=excluded.text, alias=excluded.alias,
                   follow_up_at=excluded.follow_up_at, tags=excluded.tags,
                   confidential=excluded.confidential, updated=excluded.updated""",
                note.to_row(),
            )
        return note

    def notes_for(self, target_type: str, target_id: str) -> list[Note]:
        rows = self.conn.execute(
            "SELECT * FROM notes WHERE target_type=? AND target_id=? ORDER BY updated DESC",
            (target_type, target_id),
        ).fetchall()
        return [Note.from_row(dict(r)) for r in rows]

    def delete_note(self, note_id: str) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM notes WHERE note_id=?", (note_id,))

    # -- campaigns ------------------------------------------------------------

    def put_campaign(self, campaign: Campaign) -> Campaign:
        with self.conn:
            self.conn.execute(
                """INSERT INTO campaigns (campaign_id, name, description, start_at,
                   end_at, account_ids, hashtags, created)
                   VALUES (:campaign_id, :name, :description, :start_at, :end_at,
                   :account_ids, :hashtags, :created)
                   ON CONFLICT(campaign_id) DO UPDATE SET
                   name=excluded.name, description=excluded.description,
                   start_at=excluded.start_at, end_at=excluded.end_at,
                   account_ids=excluded.account_ids, hashtags=excluded.hashtags""",
                campaign.to_row(),
            )
        return campaign

    def list_campaigns(self) -> list[Campaign]:
        rows = self.conn.execute("SELECT * FROM campaigns ORDER BY created DESC").fetchall()
        return [Campaign.from_row(dict(r)) for r in rows]

    # -- publication plans ----------------------------------------------------

    def put_plan(self, plan: PublicationPlan) -> PublicationPlan:
        plan.updated = now_ms()
        with self.conn:
            self.conn.execute(
                """INSERT INTO plans (plan_id, draft_id, account_id, network, tier,
                   scheduled_for, state, remote_id, campaign_id, attempts,
                   next_retry_at, created, updated)
                   VALUES (:plan_id, :draft_id, :account_id, :network, :tier,
                   :scheduled_for, :state, :remote_id, :campaign_id, :attempts,
                   :next_retry_at, :created, :updated)
                   ON CONFLICT(plan_id) DO UPDATE SET
                   state=excluded.state, remote_id=excluded.remote_id,
                   scheduled_for=excluded.scheduled_for, tier=excluded.tier,
                   attempts=excluded.attempts, next_retry_at=excluded.next_retry_at,
                   campaign_id=excluded.campaign_id, updated=excluded.updated""",
                plan.to_row(),
            )
        return plan

    def get_plan(self, plan_id: str) -> PublicationPlan | None:
        row = self.conn.execute("SELECT * FROM plans WHERE plan_id=?", (plan_id,)).fetchone()
        return PublicationPlan.from_row(dict(row)) if row else None

    def list_plans(
        self, *, state: str | None = None, draft_id: str | None = None
    ) -> list[PublicationPlan]:
        clauses, params = [], []
        if state:
            clauses.append("state=?")
            params.append(state)
        if draft_id:
            clauses.append("draft_id=?")
            params.append(draft_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self.conn.execute(
            f"SELECT * FROM plans {where} ORDER BY COALESCE(scheduled_for, created)",
            params,
        ).fetchall()
        return [PublicationPlan.from_row(dict(r)) for r in rows]

    def due_plans(self, *, now: int | None = None) -> list[PublicationPlan]:
        """Scheduled/queued plans whose time has arrived (PRD 18.3 local tier)."""
        at = now if now is not None else now_ms()
        rows = self.conn.execute(
            """SELECT * FROM plans
               WHERE state IN ('queued', 'scheduled')
               AND (scheduled_for IS NULL OR scheduled_for <= ?)
               AND (next_retry_at IS NULL OR next_retry_at <= ?)
               ORDER BY COALESCE(scheduled_for, created)""",
            (at, at),
        ).fetchall()
        return [PublicationPlan.from_row(dict(r)) for r in rows]

    # -- saved searches -------------------------------------------------------

    def put_saved_search(self, s: SavedSearch) -> SavedSearch:
        with self.conn:
            self.conn.execute(
                """INSERT INTO saved_searches (search_id, name, query, scope, created)
                   VALUES (:search_id, :name, :query, :scope, :created)
                   ON CONFLICT(search_id) DO UPDATE SET
                   name=excluded.name, query=excluded.query, scope=excluded.scope""",
                s.to_row(),
            )
        return s

    def list_saved_searches(self) -> list[SavedSearch]:
        rows = self.conn.execute("SELECT * FROM saved_searches ORDER BY created DESC").fetchall()
        return [SavedSearch.from_row(dict(r)) for r in rows]

    def delete_saved_search(self, search_id: str) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM saved_searches WHERE search_id=?", (search_id,))

    # -- reading positions ----------------------------------------------------

    def set_position(self, pos: ReadingPosition) -> None:
        pos.updated = now_ms()
        with self.conn:
            self.conn.execute(
                """INSERT INTO reading_positions (account_id, feed, item_id, updated)
                   VALUES (:account_id, :feed, :item_id, :updated)
                   ON CONFLICT(account_id, feed) DO UPDATE SET
                   item_id=excluded.item_id, updated=excluded.updated""",
                pos.to_row(),
            )

    def get_position(self, account_id: str, feed: str) -> ReadingPosition | None:
        row = self.conn.execute(
            "SELECT * FROM reading_positions WHERE account_id=? AND feed=?",
            (account_id, feed),
        ).fetchone()
        return ReadingPosition.from_row(dict(row)) if row else None

    # -- generic document store -----------------------------------------------
    #
    # Services persist their own record types here as JSON, keyed by (kind,
    # doc_id), without adding bespoke tables. ``put_document`` stamps ``updated``;
    # ``ordinal`` is an optional stable sort key the caller controls.

    def put_document(self, kind: str, doc_id: str, data: dict, *, ordinal: int = 0) -> None:
        import json as _json

        with self.conn:
            self.conn.execute(
                """INSERT INTO documents (kind, doc_id, data, ordinal, updated)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(kind, doc_id) DO UPDATE SET
                   data=excluded.data, ordinal=excluded.ordinal,
                   updated=excluded.updated""",
                (kind, doc_id, _json.dumps(data, ensure_ascii=False), ordinal, now_ms()),
            )

    def get_document(self, kind: str, doc_id: str) -> dict | None:
        import json as _json

        row = self.conn.execute(
            "SELECT data FROM documents WHERE kind=? AND doc_id=?", (kind, doc_id)
        ).fetchone()
        if not row:
            return None
        try:
            return _json.loads(row["data"])
        except (ValueError, TypeError):
            return None

    def list_documents(self, kind: str) -> list[dict]:
        import json as _json

        rows = self.conn.execute(
            "SELECT data FROM documents WHERE kind=? ORDER BY ordinal, updated",
            (kind,),
        ).fetchall()
        out: list[dict] = []
        for r in rows:
            try:
                out.append(_json.loads(r["data"]))
            except (ValueError, TypeError):
                continue
        return out

    def delete_document(self, kind: str, doc_id: str) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM documents WHERE kind=? AND doc_id=?", (kind, doc_id))
