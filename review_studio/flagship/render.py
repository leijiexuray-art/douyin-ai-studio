"""Render from a staging directory with Three r180 package/, orencut/ and 30 fps plates/."""
import base64, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
import shutil
root=Path(__file__).resolve().parent
shutil.copyfile(root/'film.js','film.js')
Path('stage.html').write_text('<script src="orencut/studio-assets/renderer.js"></script><script type="module" src="film.js"></script>')
for d in ['wide','tall']: Path(d).mkdir(exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome', headless=True, args=['--enable-gpu','--use-angle=metal','--allow-file-access-from-files'])
    tab=b.new_page()
    tab.on('pageerror',lambda e:print(str(e)[:200]))
    tab.on('console',lambda m:print(m.text[:250]) if m.type=='error' else None)
    tab.goto(Path('stage.html').absolute().as_uri())
    tab.wait_for_function('!!window.frame')
    if 'cover' in sys.argv:
        (root.parent/'static/film/optics.jpg').write_bytes(base64.b64decode(tab.evaluate('async ()=> (await frame(574,true))[0]')))
        sys.exit()
    preview=[53,155,269,362,491,610,704,804,885,960,1090,1211]
    grid=Image.new('RGB',(1440,6*223))
    start=time.time()
    for n,i in enumerate(preview if 'preview' in sys.argv else range(1260)):
        for j,(d,v) in enumerate(zip(['wide','tall'],tab.evaluate('i=>frame(i)',i))):
            path=Path(d)/f'{i:04}.jpg'
            path.write_bytes(base64.b64decode(v))
            if 'preview' in sys.argv:
                pic=Image.open(path);pic.thumbnail((394,222))
                grid.paste(pic,((n%2)*720+j*400,n//2*223))
        if n%100==0:print(i,round(time.time()-start,2),flush=True)
    if 'preview' in sys.argv: grid.crop((0,0,1250,1338)).save('preview.jpg',quality=92)
