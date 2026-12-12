# 3 Dec 2026: the bottom timer bar (.pomo) was full width, so the side task panel (z-index 30) covered
# its left part («جلسة كمان» cut off), and the floating assistant button sat on top of the bar's buttons.
# Fix: with the panel open the bar stops at the panel edge (same widths as the panel: 400 / 440 / dragged --dockw),
# and while the bar shows, the assistant button floats above it instead of on it.

css(r"""@media (min-width:1280px){html body.dz.dock-on .pomo{left:400px}}
@media (min-width:1440px){html body.dz.dock-on .pomo{left:440px}}
html body.dz.dock-on.dk-w .pomo{left:var(--dockw)!important}
@media (min-width:960px){html body.has-pomo header #ai-fab{bottom:calc(92px + env(safe-area-inset-bottom,0px))!important}}""")
