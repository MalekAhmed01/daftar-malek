# 15 Dec (#93): on a 375–400px phone the offline/save-error text in the header («مش متصل، هيحاول تاني») pushed the ⋯ button,
# the only way to Settings, off the screen (it was hidden only below 360px, zzz_resp.py). Up to 440px only the coloured dot
# shows; setSync (patch_github.py) keeps the text as the dot's title and accessible name.
css(r'''@media (max-width:440px){body header #sync-t{display:none}}''')
