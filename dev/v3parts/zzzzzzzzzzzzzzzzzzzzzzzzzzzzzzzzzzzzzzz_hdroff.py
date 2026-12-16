# 15 Dec (#93): on a 375–400px phone the offline/save-error text in the header («مش متصل، هيحاول تاني») pushed the ⋯ button,
# the only way to Settings, off the screen (it was hidden only below 360px, zzz_resp.py). Up to 440px the text is visually
# hidden (screen readers still read it) and only the dot shows; an error dot is a bigger «!» target, and setSync
# (patch_github.py) shows an error once as a toast there.
css(r'''@media (max-width:440px){
html body header #sync-t{display:inline-block;position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
html body header #sync.err{min-width:32px;min-height:32px;justify-content:center}
html body header #sync.err i{width:18px;height:18px;display:grid;place-items:center}
html body header #sync.err i::after{content:"!";color:#fff;font:700 12px/1 system-ui,sans-serif}}''')
