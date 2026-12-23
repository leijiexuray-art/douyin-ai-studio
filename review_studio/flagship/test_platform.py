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
    page.fill('#title', '测试品牌')
    page.fill('#amount', '873')
    page.click('#add')
    page.fill('[name=brand]', '测试品牌')
    assert '#27' in page.inner_text('#plan') and '测试品牌' in page.inner_text('#plan')
    for key in ('27', '09'):
        page.click(f'[data-id="{key}"]')
        with page.expect_download() as download:
            page.click('#save')
        assert download.value.path().read_bytes()[4:8] == b'ftyp'
    page.click('.review')
    page.wait_for_selector('#schemeList > *', state='attached')
    assert '草稿箱' in page.inner_text('body')
    browser.close()
