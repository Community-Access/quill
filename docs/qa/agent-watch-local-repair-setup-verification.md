# Review Local Repair Setup

From a selected pull request in the editor's GitHub Workbench, choose Watch This
Pull Request. Once the watch reports failed checks, use Review Local Repair
Setup. Only a single selected row in a window with local Git access is eligible.
The exact current watched commit and failed check IDs are verified again.
Choose the existing original local repository and propose a nonexistent sibling
folder. The review displays the verified repository, commit, source checkout,
source commit, proposed folder and branch, and failed check identities. Continue
only rechecks those details. Cancel is the default. Nothing is created or
started.

This is not a supervised Start command. The ordinary Local Worktree route uses
a different reference selection and performs a checkout; it is not a substitute
for this exact watched-head readiness review. A future supervised start must
prove safe worktree creation, independent owner/runner binding and reviewed
failure evidence before making any change or sending anything to an agent.
There is no automatic repair, push, merge or change to the original checkout.

The selected command uses the existing authenticated Workbench check-read lane
only after confirmation. The local Git executable is resolved before use;
the read-only preflight suppresses inherited Git overrides, optional locks,
replacement refs, lazy fetching and network protocols. An exact offer, current
account and host, consent, Safe Mode and selection/generation guard both reads.
Selection changes and owner close cancel the review. Presenting holds the
command. A stale head or failed check identity refuses the review with no
repair started.

Regression: actual registered Workbench action with fake remote replies and a
synthetic local Git repository; tests check explicit consent, current selection,
two-stage verification, stale head, consent loss, close and unchanged worktree,
branch and file status. Native Windows dialog, keyboard, F1 reference,
generated inventory and actual screen-reader verification remain release gates.
