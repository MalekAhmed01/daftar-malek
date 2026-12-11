# 2 Dec 2026, box roles (design/box-roles/proposal.html, Malek approved): fewer thin borders that all look the same.
# - A filter chip that is NOT selected is a filled pill (--grid, --ink text) instead of an outlined one. The selected one keeps its accent border and fill.
#   The text is --ink, not --muted: --muted on --grid is 4.38:1, under AA.
# - A small .mini button outside the task row (task rows were already borderless in h_today.py) loses its border and tints on hover.
# Nothing else changes: .btn, .btn.primary, the tabs, the inputs and the three priority colours stay as they are.
css(r"""
html body .chip{border:1px solid transparent;background:var(--grid);color:var(--ink)}
html body .chip[aria-pressed="true"]{border-color:var(--accent);background:var(--accent-soft);color:var(--accent)}
html body :is(.proj,.note-card,.sheet,.dock,.editor) .mini:not(.on){border-color:transparent}
html body :is(.proj,.note-card,.sheet,.dock,.editor) .mini:not(.on):hover{background:var(--grid);color:var(--ink)}
""")
