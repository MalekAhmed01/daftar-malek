from harness import *
for path in ("beta/","demo/"):
    with page(900,700,build="site_full.html",site="https://malekahmed01.github.io/daftar-malek/"+path) as pg:
        pg.wait_for_timeout(500)
        ok(pg.evaluate("evOn()")==False and pg.evaluate("evActive()")==False,"event log OFF under /%s even with branch main"%path)
done()
