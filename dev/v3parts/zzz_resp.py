# 25 Oct: responsive (Malek + a friend: on a big screen the notebook was a small strip in the middle with tiny text).
# - Big screens: everything grows a step with the screen (zoom), so the column, the text and the side list keep their proportions:
#   from 1600px wide ×1.1, from 1920px ×1.2, from 2400px ×1.35. Under 1600 nothing changes.
# - Small phones: the notes cards drop their hover bar under 600px (like Keep on the phone; the note window has it all), so nothing sticks out.
# - Very small phones (≤360): the header buttons sit closer and «اتحفظ» shows as its dot only, so the title and 4 buttons fit.
# - Rows that scroll sideways (settings sections, the routine) fade at the edge, so it shows there is more.
css(r"""@media (min-width:1600px){html{zoom:1.1}}
@media (min-width:1920px){html{zoom:1.2}}
@media (min-width:2400px){html{zoom:1.35}}
@media (max-width:600px){body .kcard .k-tools{display:none}body .kcard .k-pin:not([aria-pressed="true"]){display:none}body .kcard{padding-bottom:10px}}
@media (max-width:360px){body header{column-gap:4px!important}body header #sync-t{display:none}body header .h-sub{min-width:0}}
body .set-nav,body .rt-strip{-webkit-mask-image:linear-gradient(to left,transparent 0,#000 32px);mask-image:linear-gradient(to left,transparent 0,#000 32px)}""")
