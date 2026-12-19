"""Social schema and timeline queries."""

from __future__ import annotations

from quill.apps.social.model import (
    SocialItem,
    now_ms,
)

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_meta (key TEXT PRIMARY KEY, value TEXT);

CREATE TABLE IF NOT EXISTS workspaces (
    workspace_id TEXT PRIMARY KEY,
    name TEXT NOT NULL DEFAULT '',
    position INTEGER NOT NULL DEFAULT 0,
    created INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id TEXT PRIMARY KEY,
    network TEXT NOT NULL,
    handle TEXT NOT NULL DEFAULT '',
    display_name TEXT NOT NULL DEFAULT '',
    instance TEXT NOT NULL DEFAULT '',
    did TEXT NOT NULL DEFAULT '',
    local_alias TEXT NOT NULL DEFAULT '',
    workspace_id TEXT NOT NULL DEFAULT '',
    is_default INTEGER NOT NULL DEFAULT 0,
    paused INTEGER NOT NULL DEFAULT 0,
    color TEXT NOT NULL DEFAULT '',
    signature TEXT NOT NULL DEFAULT '',
    created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_accounts_ws ON accounts(workspace_id);

CREATE TABLE IF NOT EXISTS items (
    item_id TEXT PRIMARY KEY,
    network TEXT NOT NULL,
    account_id TEXT NOT NULL DEFAULT '',
    remote_id TEXT NOT NULL DEFAULT '',
    uri TEXT NOT NULL DEFAULT '',
    author_handle TEXT NOT NULL DEFAULT '',
    author_display TEXT NOT NULL DEFAULT '',
    author_id TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL DEFAULT '',
    lang TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL DEFAULT 0,
    visibility TEXT NOT NULL DEFAULT 'public',
    content_warning TEXT NOT NULL DEFAULT '',
    sensitive INTEGER NOT NULL DEFAULT 0,
    in_reply_to TEXT NOT NULL DEFAULT '',
    thread_root TEXT NOT NULL DEFAULT '',
    quote_of TEXT NOT NULL DEFAULT '',
    reblog_of TEXT NOT NULL DEFAULT '',
    reblog_by TEXT NOT NULL DEFAULT '',
    thread_level INTEGER NOT NULL DEFAULT 0,
    reply_count INTEGER NOT NULL DEFAULT 0,
    reblog_count INTEGER NOT NULL DEFAULT 0,
    favourite_count INTEGER NOT NULL DEFAULT 0,
    favourited INTEGER NOT NULL DEFAULT 0,
    bookmarked INTEGER NOT NULL DEFAULT 0,
    reblogged INTEGER NOT NULL DEFAULT 0,
    moderation_labels TEXT NOT NULL DEFAULT '[]',
    media TEXT NOT NULL DEFAULT '[]',
    poll TEXT NOT NULL DEFAULT '',
    read INTEGER NOT NULL DEFAULT 0,
    flagged INTEGER NOT NULL DEFAULT 0,
    folders TEXT NOT NULL DEFAULT '[]',
    tags TEXT NOT NULL DEFAULT '[]',
    fetched_at INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_items_remote
    ON items(network, account_id, remote_id);
CREATE INDEX IF NOT EXISTS idx_items_account ON items(account_id);
CREATE INDEX IF NOT EXISTS idx_items_created ON items(created_at);
CREATE INDEX IF NOT EXISTS idx_items_read ON items(read);
CREATE INDEX IF NOT EXISTS idx_items_bookmarked ON items(bookmarked);
CREATE INDEX IF NOT EXISTS idx_items_flagged ON items(flagged);

CREATE TABLE IF NOT EXISTS drafts (
    draft_id TEXT PRIMARY KEY,
    text TEXT NOT NULL DEFAULT '',
    targets TEXT NOT NULL DEFAULT '[]',
    visibility TEXT NOT NULL DEFAULT 'public',
    content_warning TEXT NOT NULL DEFAULT '',
    lang TEXT NOT NULL DEFAULT '',
    in_reply_to TEXT NOT NULL DEFAULT '',
    quote_of TEXT NOT NULL DEFAULT '',
    thread_mode INTEGER NOT NULL DEFAULT 0,
    media TEXT NOT NULL DEFAULT '[]',
    poll TEXT NOT NULL DEFAULT '',
    variants TEXT NOT NULL DEFAULT '{}',
    campaign_id TEXT NOT NULL DEFAULT '',
    name TEXT NOT NULL DEFAULT '',
    local_only INTEGER NOT NULL DEFAULT 0,
    created INTEGER NOT NULL,
    updated INTEGER NOT NULL,
    version INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS folders (
    folder_id TEXT PRIMARY KEY,
    name TEXT NOT NULL DEFAULT '',
    parent_id TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL DEFAULT 'manual',
    rule TEXT NOT NULL DEFAULT '{}',
    position INTEGER NOT NULL DEFAULT 0,
    created INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS folder_members (
    folder_id TEXT NOT NULL,
    item_id TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (folder_id, item_id)
);

CREATE TABLE IF NOT EXISTS notes (
    note_id TEXT PRIMARY KEY,
    target_type TEXT NOT NULL DEFAULT 'profile',
    target_id TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL DEFAULT '',
    alias TEXT NOT NULL DEFAULT '',
    follow_up_at INTEGER,
    tags TEXT NOT NULL DEFAULT '[]',
    confidential INTEGER NOT NULL DEFAULT 0,
    created INTEGER NOT NULL,
    updated INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_notes_target ON notes(target_type, target_id);

CREATE TABLE IF NOT EXISTS campaigns (
    campaign_id TEXT PRIMARY KEY,
    name TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    start_at INTEGER,
    end_at INTEGER,
    account_ids TEXT NOT NULL DEFAULT '[]',
    hashtags TEXT NOT NULL DEFAULT '[]',
    created INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS plans (
    plan_id TEXT PRIMARY KEY,
    draft_id TEXT NOT NULL DEFAULT '',
    account_id TEXT NOT NULL DEFAULT '',
    network TEXT NOT NULL DEFAULT 'mock',
    tier TEXT NOT NULL DEFAULT 'local',
    scheduled_for INTEGER,
    state TEXT NOT NULL DEFAULT 'queued',
    remote_id TEXT NOT NULL DEFAULT '',
    campaign_id TEXT NOT NULL DEFAULT '',
    attempts TEXT NOT NULL DEFAULT '[]',
    next_retry_at INTEGER,
    created INTEGER NOT NULL,
    updated INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_plans_state ON plans(state);
CREATE INDEX IF NOT EXISTS idx_plans_due ON plans(scheduled_for);
CREATE INDEX IF NOT EXISTS idx_plans_draft ON plans(draft_id);

CREATE TABLE IF NOT EXISTS saved_searches (
    search_id TEXT PRIMARY KEY,
    name TEXT NOT NULL DEFAULT '',
    query TEXT NOT NULL DEFAULT '',
    scope TEXT NOT NULL DEFAULT 'local',
    created INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS reading_positions (
    account_id TEXT NOT NULL,
    feed TEXT NOT NULL,
    item_id TEXT NOT NULL DEFAULT '',
    updated INTEGER NOT NULL,
    PRIMARY KEY (account_id, feed)
);

CREATE VIRTUAL TABLE IF NOT EXISTS item_fts USING fts5(
    item_id UNINDEXED,
    text, author, handle, cw, tags, folders,
    network UNINDEXED,
    tokenize = "unicode61 remove_diacritics 2"
);

-- Generic JSON document store (PRD 30). A single flexible table so services
-- (templates, filters, notification policies, queue schedules, plugins, github
-- items, transcripts, analytics events, ...) can persist their own record types
-- without each one adding a bespoke table. Durable user data -- never treated
-- as disposable cache. Keyed by (kind, doc_id); ``ordinal`` gives a stable sort.
CREATE TABLE IF NOT EXISTS documents (
    kind TEXT NOT NULL,
    doc_id TEXT NOT NULL,
    data TEXT NOT NULL DEFAULT '{}',
    ordinal INTEGER NOT NULL DEFAULT 0,
    updated INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (kind, doc_id)
);
CREATE INDEX IF NOT EXISTS idx_documents_kind ON documents(kind);
"""


class TimelineStoreMixin:
    # -- items ----------------------------------------------------------------

    def upsert_item(self, item: SocialItem) -> SocialItem:
        """Insert or refresh a post, preserving local-only state on re-fetch.

        Dedupe key is (network, account_id, remote_id). When a matching row
        exists, its read/flagged/folders/tags and item_id are kept so a
        background refresh never resets what the user did locally (PRD 12.5).
        """
        existing = None
        if item.remote_id:
            row = self.conn.execute(
                "SELECT * FROM items WHERE network=? AND account_id=? AND remote_id=?",
                (item.network, item.account_id, item.remote_id),
            ).fetchone()
            if row:
                existing = SocialItem.from_row(dict(row))
        if existing:
            item.item_id = existing.item_id
            item.read = existing.read
            item.flagged = existing.flagged
            # union of remote + local organization so neither side loses data
            item.folders = existing.folders or item.folders
            if existing.tags:
                item.tags = sorted(set(existing.tags) | set(item.tags))
        item.fetched_at = now_ms()
        with self.conn:
            self.conn.execute(
                """INSERT INTO items (item_id, network, account_id, remote_id, uri,
                   author_handle, author_display, author_id, text, lang, created_at,
                   visibility, content_warning, sensitive, in_reply_to, thread_root,
                   quote_of, reblog_of, reblog_by, thread_level, reply_count,
                   reblog_count, favourite_count, favourited, bookmarked, reblogged,
                   moderation_labels, media, poll, read, flagged, folders, tags,
                   fetched_at)
                   VALUES (:item_id, :network, :account_id, :remote_id, :uri,
                   :author_handle, :author_display, :author_id, :text, :lang,
                   :created_at, :visibility, :content_warning, :sensitive,
                   :in_reply_to, :thread_root, :quote_of, :reblog_of, :reblog_by,
                   :thread_level, :reply_count, :reblog_count, :favourite_count,
                   :favourited, :bookmarked, :reblogged, :moderation_labels, :media,
                   :poll, :read, :flagged, :folders, :tags, :fetched_at)
                   ON CONFLICT(item_id) DO UPDATE SET
                   uri=excluded.uri, author_handle=excluded.author_handle,
                   author_display=excluded.author_display, text=excluded.text,
                   lang=excluded.lang, visibility=excluded.visibility,
                   content_warning=excluded.content_warning,
                   sensitive=excluded.sensitive, reply_count=excluded.reply_count,
                   reblog_count=excluded.reblog_count,
                   favourite_count=excluded.favourite_count,
                   favourited=excluded.favourited, bookmarked=excluded.bookmarked,
                   reblogged=excluded.reblogged,
                   moderation_labels=excluded.moderation_labels, media=excluded.media,
                   poll=excluded.poll, read=excluded.read, flagged=excluded.flagged,
                   folders=excluded.folders, tags=excluded.tags,
                   fetched_at=excluded.fetched_at""",
                item.to_row(),
            )
            self._reindex_item(item)
        return item

    def _reindex_item(self, item: SocialItem) -> None:
        self.conn.execute("DELETE FROM item_fts WHERE item_id=?", (item.item_id,))
        self.conn.execute(
            """INSERT INTO item_fts(item_id, text, author, handle, cw, tags, folders,
               network) VALUES(?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                item.item_id,
                item.text,
                item.author_display,
                item.author_handle,
                item.content_warning,
                " ".join(item.tags),
                " ".join(item.folders),
                item.network,
            ),
        )

    def get_item(self, item_id: str) -> SocialItem | None:
        row = self.conn.execute("SELECT * FROM items WHERE item_id=?", (item_id,)).fetchone()
        return SocialItem.from_row(dict(row)) if row else None

    def list_items(
        self,
        *,
        account_id: str | None = None,
        network: str | None = None,
        bookmarked: bool | None = None,
        flagged: bool | None = None,
        favourited: bool | None = None,
        unread_only: bool = False,
        thread_root: str | None = None,
        limit: int = 500,
        offset: int = 0,
        newest_first: bool = True,
    ) -> list[SocialItem]:
        clauses: list[str] = []
        params: list[object] = []
        if account_id:
            clauses.append("account_id=?")
            params.append(account_id)
        if network:
            clauses.append("network=?")
            params.append(network)
        if bookmarked is not None:
            clauses.append("bookmarked=?")
            params.append(int(bookmarked))
        if flagged is not None:
            clauses.append("flagged=?")
            params.append(int(flagged))
        if favourited is not None:
            clauses.append("favourited=?")
            params.append(int(favourited))
        if unread_only:
            clauses.append("read=0")
        if thread_root is not None:
            clauses.append("(thread_root=? OR item_id=? OR remote_id=?)")
            params.extend([thread_root, thread_root, thread_root])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order = "DESC" if newest_first else "ASC"
        params.extend([limit, offset])
        rows = self.conn.execute(
            f"SELECT * FROM items {where} ORDER BY created_at {order} LIMIT ? OFFSET ?",
            params,
        ).fetchall()
        return [SocialItem.from_row(dict(r)) for r in rows]

    def count_unread(self, account_id: str | None = None) -> int:
        if account_id:
            row = self.conn.execute(
                "SELECT COUNT(*) AS n FROM items WHERE read=0 AND account_id=?",
                (account_id,),
            ).fetchone()
        else:
            row = self.conn.execute("SELECT COUNT(*) AS n FROM items WHERE read=0").fetchone()
        return row["n"]

    def set_read(self, item_id: str, read: bool = True) -> None:
        with self.conn:
            self.conn.execute("UPDATE items SET read=? WHERE item_id=?", (int(read), item_id))

    def set_flag(self, item_id: str, column: str, value: bool) -> None:
        if column not in ("favourited", "bookmarked", "reblogged", "flagged", "read"):
            raise ValueError(f"not a togglable column: {column}")
        with self.conn:
            self.conn.execute(
                f"UPDATE items SET {column}=? WHERE item_id=?",
                (int(value), item_id),
            )

    def mark_all_read(
        self, *, account_ids: list[str] | None = None, read: bool = True
    ) -> list[str]:
        """Bulk-set read state across a scope; return the item_ids that changed.

        Scope is all cached items, or -- when ``account_ids`` is given -- just
        those feeds/accounts (the set of feed subscriptions under a folder, for a
        per-folder "mark all read"). Returning only the rows whose state actually
        flipped lets the UI announce an accurate count and offer an exact undo via
        :meth:`set_read_bulk` (plan xxx.md 3.10.3).
        """
        target = int(read)
        where = "read != ?"
        params: list[object] = [target]
        if account_ids is not None:
            if not account_ids:
                return []
            placeholders = ",".join("?" for _ in account_ids)
            where += f" AND account_id IN ({placeholders})"
            params.extend(account_ids)
        with self.conn:
            changed = [
                r["item_id"]
                for r in self.conn.execute(
                    f"SELECT item_id FROM items WHERE {where}", params
                ).fetchall()
            ]
            if changed:
                self.conn.execute(f"UPDATE items SET read={target} WHERE {where}", params)
        return changed

    def set_read_bulk(self, item_ids: list[str], read: bool = True) -> None:
        """Set read state for an explicit set of items (the undo of a bulk mark)."""
        if not item_ids:
            return
        with self.conn:
            self.conn.executemany(
                "UPDATE items SET read=? WHERE item_id=?",
                [(int(read), iid) for iid in item_ids],
            )

    def search_items(self, query: str, *, limit: int = 200) -> list[SocialItem]:
        """Full-text search over cached posts (PRD 26)."""
        q = _fts_query(query)
        if not q:
            return []
        rows = self.conn.execute(
            """SELECT i.* FROM item_fts f JOIN items i ON i.item_id = f.item_id
               WHERE item_fts MATCH ? ORDER BY i.created_at DESC LIMIT ?""",
            (q, limit),
        ).fetchall()
        return [SocialItem.from_row(dict(r)) for r in rows]

    def prune_items(
        self,
        *,
        keep_days: int = 30,
        protect_flagged: bool = True,
        account_id: str | None = None,
    ) -> int:
        """Evict old cached posts. Never touches bookmarked/flagged rows.

        Drafts, notes, schedules, folders, and campaigns are separate tables and
        are never affected (PRD 30). When ``account_id`` is given, only that
        account's (feed's) items are considered -- per-feed retention that never
        evicts starred/kept entries. Returns the number of rows removed.
        """
        cutoff = now_ms() - keep_days * 86_400_000
        clauses = ["fetched_at < ?"]
        params: list[object] = [cutoff]
        if protect_flagged:
            clauses.append("flagged=0 AND bookmarked=0")
        if account_id is not None:
            clauses.append("account_id=?")
            params.append(account_id)
        where = " AND ".join(clauses)
        with self.conn:
            doomed = [
                r["item_id"]
                for r in self.conn.execute(
                    f"SELECT item_id FROM items WHERE {where}",
                    tuple(params),
                ).fetchall()
            ]
            for iid in doomed:
                self.conn.execute("DELETE FROM item_fts WHERE item_id=?", (iid,))
                self.conn.execute("DELETE FROM items WHERE item_id=?", (iid,))
        return len(doomed)


def _fts_query(query: str) -> str:
    """Turn a plain user query into a safe FTS5 MATCH expression.

    Quotes each bare term and ANDs them, so punctuation in the query can never
    produce an FTS syntax error. Empty input yields an empty string.
    """
    terms = [t for t in query.replace('"', " ").split() if t]
    if not terms:
        return ""
    return " AND ".join(f'"{t}"*' for t in terms)
