# Reader dispatch lifetime

A model notification snapshots its subscribers. A reader detached or closed
during that notification may otherwise receive one stale callback after
retirement. Shared Classic and alternate readers now check their exact
subscription lifetime, including initial replay. Closing or replacing a
host retires the old lifetime permanently; newly created normal readers
still receive the current model and preserve their existing position.

Legacy Ask closes its reader on ordinary close and actual native destruction.
Its review modal retires its own dispatch on close/destroy, and switching
invalidates the old reader's callback without retiring the model.
Late availability completion cannot access a destroyed legacy dialog.

Synthetic actual-model tests cover reentrant close, detach and new model
generation, multi-record replay and normal look switching. Native destruction
requires Windows/display verification. This does **not** scrub existing
visible or hidden controls, close all privacy-dependent modals, or erase a
legacy WebView page. Presenting remains unavailable globally until the owner
can freeze, revoke and rebuild every surface as a single transaction.
