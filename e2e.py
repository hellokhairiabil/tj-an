from playwright.sync_api import sync_playwright
import pathlib
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':360,'height':640},has_touch=True); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(pathlib.Path('public/index.html').resolve().as_uri())
    pg.tap('#a'); pg.wait_for_selector('text=Pintu kebuka',timeout=6000); pg.screenshot(path='war.png')
    for _ in range(20):
        if pg.evaluate('s.phase')!='war': break
        pg.tap('#a')
    assert pg.evaluate('s.phase')=='tap'; pg.wait_for_timeout(600)
    pg.evaluate('s.needle=50;CFG.needlePerSec=0'); pg.tap('#a'); pg.wait_for_timeout(600)
    pg.screenshot(path='seat.png'); pg.tap('#a'); pg.wait_for_timeout(600); pg.screenshot(path='end.png')
    pg.tap('#a'); assert pg.evaluate('s.phase')=='wait'
    print('OK',errs)
    b.close()
