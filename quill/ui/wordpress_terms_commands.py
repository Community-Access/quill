"""Categories and Tags (wordpress.md 9.13): add, rename, merge, convert, tidy, default.

A mixin of :class:`~quill.ui.wordpress_commands.WordPressCommands`, gathered
by :class:`~quill.ui.wordpress_admin_commands.WordPressAdminCommands`.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from quill.core.counted import a_or_an, plural
from quill.core.wordpress import site as wp
from quill.core.wordpress import site_admin as sa
from quill.core.wordpress import site_library as lib
from quill.ui import wordpress_dialogs as dlg
from quill.ui.wordpress_admin_base import WordPressAdminBase
from quill.ui.wordpress_confirmed import confirmed_change

if TYPE_CHECKING:
    from quill.core.wordpress import sites as st


class WordPressTermsCommands(WordPressAdminBase):
    def cmd_manage_terms(self) -> None:
        if self.workbench_door("wordpress.manage_terms"):
            return  # the developer flag sends this door to the WordPress Workbench
        profile = self.admin_site("Categories and Tags")
        if profile is None:
            return
        which = dlg.ask_choice(
            self.host.parent,
            self.host.show_modal,
            title="Categories and Tags",
            prompt="&Manage:",
            rows=["Categories", "Tags"],
            help_text="Categories are broad groups; tags are specific subjects.",
        )
        if which is None:
            return
        self._load_terms(profile, "category" if which == 0 else "post_tag")

    def _load_terms(self, profile: st.SiteProfile, taxonomy: str) -> None:
        def work(api: Any, account: wp.Account) -> tuple[list[wp.Term], int]:
            default = lib.default_category(api) if account.can_manage_options else 0
            return wp.list_terms(api, taxonomy), default

        self.admin_load(
            profile,
            "reading categories and tags",
            "terms",
            work,
            lambda api, account, data: self._show_terms(
                profile, api, account, taxonomy, data[0], data[1]
            ),
        )

    def _show_terms(
        self,
        profile: st.SiteProfile,
        api: Any,
        account: wp.Account,
        taxonomy: str,
        terms: list[wp.Term],
        default_id: int = 0,
    ) -> None:
        live = list(terms)
        noun = "category" if taxonomy == "category" else "tag"
        other = "tag" if noun == "category" else "category"
        nouns = "categories" if noun == "category" else "tags"
        default = [default_id]

        def name_of(term_id: int) -> str:
            return next((t.name for t in live if t.id == term_id), "")

        def rows() -> list[str]:
            out = []
            for t in live:
                parent = f", under {name_of(t.parent)}" if t.parent and name_of(t.parent) else ""
                mark = ", the default" if t.id == default[0] and noun == "category" else ""
                out.append(f"{t.name}, {t.slug}, {plural(t.count, 'post')}{parent}{mark}")
            return out

        def at(index: int | None) -> wp.Term | None:
            return live[index] if index is not None and index < len(live) else None

        # The list changes only once the site confirms; a refusal leaves it as
        # the site has it, and is said (#4698 row 10).
        holder: dict[str, Any] = {}

        def confirmed(doing: str, work: Any, apply: Any, said: Any) -> None:
            confirmed_change(self.host, doing, work, apply, said, holder=holder, rows=rows)

        def drop(*gone: wp.Term) -> None:
            live[:] = [t for t in live if t not in gone]

        def add(_i: int | None) -> object:
            name = dlg.ask_text(
                self.host.parent,
                self.host.show_modal,
                title=f"New {noun.title()}",
                prompt="&Name:",
                help_text=f"The new {noun}'s name. WordPress makes its slug from it.",
            )
            if name and name.strip():
                confirmed(
                    "adding",
                    lambda: wp.create_term(api, taxonomy, name.strip()),
                    live.append,
                    lambda term: f"{noun.title()} {term.name} added to {profile.name}.",
                )
            return None

        def rename(index: int | None) -> object:
            term = at(index)
            if term is None:
                return None
            name = dlg.ask_text(
                self.host.parent,
                self.host.show_modal,
                title=f"Rename {noun.title()}",
                prompt="&Name:",
                value=term.name,
                help_text=f"The {noun}'s new name.",
            )
            if not name or not name.strip() or name.strip() == term.name:
                return None
            updated = replace(term, name=name.strip())

            def renamed(_t: object) -> None:
                if term in live:
                    live[live.index(term)] = updated

            confirmed(
                "renaming",
                lambda: wp.update_term(api, updated),
                renamed,
                lambda _t: f"Renamed to {updated.name} on {profile.name}.",
            )
            return None

        def delete(index: int | None) -> object:
            term = at(index)
            if term is None:
                return None
            if noun == "category" and term.id == default[0]:
                self.host.announce(
                    f"{term.name} is the default category on {profile.name}, so WordPress "
                    "keeps it. Choose another default first."
                )
                return None
            fallback = (
                f" Posts with no other category go to {name_of(default[0])}."
                if noun == "category" and name_of(default[0])
                else ""
            )
            if not dlg.confirm(
                self.host.parent,
                self.host.show_modal,
                title=f"Delete {noun.title()}",
                message=(
                    f"Delete the {noun} {term.name} from {profile.name}? "
                    f"{plural(term.count, 'post')} {'uses' if term.count == 1 else 'use'} it; "
                    f"{'it keeps its' if term.count == 1 else 'they keep their'} other "
                    f"{nouns}.{fallback}"
                ),
                yes_label=f"Delete {term.name}",
            ):
                return None
            confirmed(
                "deleting",
                lambda: wp.delete_term(api, taxonomy, term.id),
                lambda _r: drop(term),
                lambda _r: f"{term.name} deleted from {profile.name}.",
            )
            return None

        def merge(index: int | None) -> object:
            source = at(index)
            if source is None or len(live) < 2:
                return None
            others = [t for t in live if t.id != source.id]
            target_index = dlg.ask_choice(
                self.host.parent,
                self.host.show_modal,
                title=f"Merge {source.name} Into",
                prompt="&Into:",
                rows=[t.name for t in others],
                help_text=(
                    f"Every post in {source.name} moves to the one you choose, "
                    f"then {source.name} is deleted."
                ),
            )
            if target_index is None:
                return None
            target = others[target_index]
            if not dlg.confirm(
                self.host.parent,
                self.host.show_modal,
                title="Merge",
                message=(
                    f"Move {plural(source.count, 'post')} from {source.name} to {target.name} "
                    f"on {profile.name}, then delete {source.name}?"
                ),
                yes_label="Merge",
            ):
                return None
            confirmed(
                "merging",
                lambda: wp.merge_terms(api, taxonomy, source.id, target.id),
                lambda _moved: drop(source),
                lambda moved: (
                    f"{plural(moved, 'post')} moved to {target.name}; {source.name} deleted."
                ),
            )
            return None

        def convert(index: int | None) -> object:
            term = at(index)
            if term is None:
                return None
            if noun == "category" and term.id == default[0]:
                self.host.announce(
                    f"{term.name} is the default category, so it cannot become a tag. "
                    "Choose another default first."
                )
                return None
            if not dlg.confirm(
                self.host.parent,
                self.host.show_modal,
                title=f"Convert to {other.title()}",
                message=(
                    f"Turn the {noun} {term.name} on {profile.name} into {a_or_an(other)}? Its "
                    f"{plural(term.count, 'post')} {'gets' if term.count == 1 else 'get'} the "
                    f"{other} {term.name}, and the {noun} is deleted."
                ),
                yes_label=f"Convert to {other.title()}",
            ):
                return None
            confirmed(
                f"converting to {a_or_an(other)}",
                lambda: lib.convert_term(api, term),
                lambda _result: drop(term),
                lambda result: (
                    f"{term.name} is now {a_or_an(other)} on {profile.name}; "
                    f"{plural(result[1], 'post')} moved."
                ),
            )
            return None

        def find_unused(_i: int | None) -> object:
            # A term's count is published posts only; drafts, scheduled and private
            # posts are asked about before anything is offered for deletion (#2792).
            candidates = lib.unused(live, keep=default[0] if noun == "category" else 0)
            if not candidates:
                self.host.announce(f"Every {noun} on {profile.name} is used by a post.")
                return None

            def checked(spare: list[wp.Term]) -> None:
                if not spare:
                    self.host.announce(
                        f"Every {noun} on {profile.name} is used by a post, counting drafts, "
                        "scheduled and private posts."
                    )
                    return
                names = ", ".join(t.name for t in spare)
                if not dlg.confirm(
                    self.host.parent,
                    self.host.show_modal,
                    title=f"Unused {nouns.title()}",
                    message=(
                        f"{plural(len(spare), noun, nouns)} on {profile.name} "
                        f"{'has' if len(spare) == 1 else 'have'} no posts: {names}. "
                        "Delete them all?"
                    ),
                    yes_label=f"Delete {len(spare)}",
                ):
                    return
                confirmed(
                    f"deleting unused {nouns}",
                    lambda: lib.delete_terms(api, spare),
                    lambda _n: drop(*spare),
                    lambda n: f"{n} unused {nouns} deleted from {profile.name}.",
                )

            self.background(  # type: ignore[attr-defined]
                f"checking for unused {nouns}",
                lambda: lib.confirm_unused(api, candidates),
                checked,
            )
            return rows()

        def make_default(index: int | None) -> object:
            term = at(index)
            if term is None or term.id == default[0]:
                return None
            if not dlg.confirm(
                self.host.parent,
                self.host.show_modal,
                title="Default Category",
                message=(
                    f"Make {term.name} the default category on {profile.name}? New posts with "
                    "no category chosen go there."
                ),
                yes_label="Make Default",
            ):
                return None
            confirmed(
                "setting the default category",
                lambda: lib.set_default_category(api, term.id),
                lambda _r: default.__setitem__(0, term.id),
                lambda _r: f"{term.name} is now the default category on {profile.name}.",
            )
            return None

        actions = [
            dlg.Action("&Add...", f"Add a new {noun}.", add, needs_row=False),
            dlg.Action("&Rename...", f"Rename the selected {noun}.", rename),
            dlg.Action(
                "&Merge Into...",
                f"Move every post from the selected {noun} to another, then delete it.",
                merge,
            ),
            dlg.Action(
                f"&Convert to {other.title()}...",
                f"Turn the selected {noun} into {a_or_an(other)}, keeping its posts.",
                convert,
            ),
            dlg.Action(
                "Find &Unused...",
                f"Find every {noun} no post uses, and delete them together.",
                find_unused,
                needs_row=False,
            ),
            dlg.Action("&Delete...", f"Delete the selected {noun} from the site.", delete),
        ]
        purpose = f"Every {noun} on {profile.name}, with how many posts use it."
        if noun == "category" and sa.can(account, "settings"):
            actions.append(
                dlg.Action(
                    "Make De&fault...",
                    "Make the selected category the one new posts get when none is chosen.",
                    make_default,
                )
            )
        elif noun == "category":
            purpose += " Only an administrator can change the default category."
        window = dlg.show_list_window(
            self.host.parent,
            self.host.show_modal,
            title=f"{'Categories' if taxonomy == 'category' else 'Tags'} on {profile.name}",
            purpose=purpose,
            list_label="Categorie&s:" if noun == "category" else "Tag&s:",
            list_help=(
                f"Each {noun}'s name, slug, how many posts use it"
                + (", and the category it sits under." if noun == "category" else ".")
            ),
            rows=rows(),
            actions=actions,
            window_holder=holder,
        )
        window.Destroy()
