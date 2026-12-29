"""Shared and subscribed abbreviation libraries (section 18, IW-LIB).

A library is a folder or a file with a manifest (:mod:`.manifest`,
:mod:`.content`). You subscribe to one on a file, a folder or a web address
(:mod:`.service`, :mod:`.web`), or add one of Inkwell's own (:mod:`.builtin`).
Subscribed entries are read-only and come after your own, in an order you set
(:mod:`.layering`); updates are said with what changed (:mod:`.changes`). You
publish a group as a library (:mod:`.publish`), edit a team library without
ever losing anybody's change (:mod:`.team`), and subscribe from the reviewed
community list (:mod:`.community`).

Everything here is data: no library can run anything. wx-free, strict-typed.
"""
