"""Run against the local review server with python3 review_studio/flagship/test_platform.py."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright

assets = Path(__file__).resolve().parents[1] / 'static'
components = json.loads((assets / 'motion/catalog.json').read_text())['components']
assert len(components) == len({x['id'] for x in components}) == 33
for item in components:
    for path in [item['posterPath'], item['previewPath'], 'downloads/orencut-' + item['id'] + '.zip']:
        assert 0 < (assets / 'motion' / path).stat().st_size < 24 * 1024**2
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, channel='chrome', args=['--mute-audio'])
    page = browser.new_page()
    page.goto('http://127.0.0.1:8765/', wait_until='domcontentloaded')
    page.wait_for_selector('[data-id="27"]')
    assert page.locator('#list button').count() == 33
    for reel, seconds in [('mech-battle', 10), ('commerce-swap', 13), ('gravity', 42)]:
        page.click(f'[data-film="{reel}"]')
        for mode, height in [('wide', 1080), ('tall', 1920)]:
            page.click(f'[data-mode="{mode}"]')
            page.click('#play')
            page.wait_for_function('film.currentTime > 0')
            assert page.evaluate('[film.duration,film.videoHeight,film.muted]') == [seconds, height, False]
            page.click('#close')
    page.click('[data-film="mech-battle"]')
    page.click('#full')
    page.wait_for_function('film.currentTime > 0 && (document.fullscreenElement === film || hero.clientHeight === innerHeight)')
    page.evaluate('film.currentTime = 9.8')
    page.wait_for_function('!document.fullscreenElement && !hero.classList.contains("active")')
    page.click('#play')
    page.wait_for_function('film.currentTime > 0 && film.currentTime < 1')
    page.click('#close')
    for i, seconds in enumerate([7, 4, 6.5, 9], 1):
        page.click(f'#steps button:nth-child({i})')
        assert page.evaluate('''async () => {
            const video = document.getElementById('scene')
            video.preload = 'metadata'
            video.load()
            await new Promise((resolve, reject) => {video.onloadedmetadata = resolve; video.onerror = reject})
            return video.duration
        }''') == seconds
    page.fill('#title', '测试品牌')
    page.fill('#amount', '873')
    page.click('#add')
    page.fill('[name=brand]', '测试品牌')
    assert '873' in page.inner_text('#plan') and '#27' in page.inner_text('#plan') and '测试品牌' in page.inner_text('#plan')
    for key in ('27', '09'):
        page.click(f'[data-id="{key}"]')
        with page.expect_download() as download:
            page.click('#save')
        assert download.value.path().read_bytes()[4:8] == b'ftyp'
    page.click('.review')
    page.wait_for_selector('#schemeList > *', state='attached')
    assert '草稿箱' in page.inner_text('body')
    browser.close()
