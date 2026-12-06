from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import re
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'dist')))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        page=browser.new_page(viewport={'width':390,'height':844}); errors=[]
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.goto('http://127.0.0.1:'+str(server.server_port))
        expect(page.locator('#rows li').first).to_be_visible(timeout=20000)
        home=page.url
        examples=page.locator('.finds a')
        assert examples.count()==3
        for i in range(examples.count()):
            examples.nth(i).click()
            expect(page.locator('#rows details[open] .year').first).to_be_visible(timeout=20000)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.goto(home)
            expect(page.locator('#rows li').first).to_be_visible(timeout=20000)
        page.locator('#query').fill('zzzz-nonexistent-example')
        page.get_by_role('button',name='Search',exact=True).click()
        expect(page.locator('#status')).to_contain_text('No matches')
        page.get_by_role('button',name='Clear',exact=True).click()
        expect(page.locator('#rows li').first).to_be_visible()
        page.locator('#order').select_option('amount')
        expect(page).to_have_url(re.compile(r'order=amount'))
        page.reload()
        expect(page.locator('#order')).to_have_value('amount')
        expect(page.locator('#rows li').first).to_be_visible()
        amounts=page.locator('#rows li > p > strong').all_text_contents()
        import decimal
        values=[decimal.Decimal(a.replace('$','').replace(',','').split()[0]) for a in amounts]
        assert values and values==sorted(values,reverse=True)
        page.locator('#clear').click()
        expect(page.locator('#order')).to_have_value('')
        summary=page.locator('#rows summary').first
        expect(page.locator('#rows details p').first).to_be_visible()
        summary.click()
        expect(page.locator('#rows details p').first).to_be_hidden()
        summary.click()
        expect(page.locator('#rows details p').first).to_be_visible()
        page.locator('#agency').select_option('CIHR')
        expect(page.locator('#rows li').first).to_contain_text('CIHR')
        expect(page).to_have_url(re.compile(r'agency=CIHR'))
        page.reload()
        expect(page.locator('#agency')).to_have_value('CIHR')
        expect(page.locator('#rows li').first).to_contain_text('CIHR')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        (ROOT/'browser-checks').mkdir(exist_ok=True)
        page.screenshot(path=str(ROOT/'browser-checks/mobile.png'))
        base='http://127.0.0.1:'+str(server.server_port)
        page.set_viewport_size({'width':320,'height':820})
        page.goto(base+'/?group=Nova+Scotia&agency=NSERC&q=file%3A528099-2019#matches')
        expect(page.locator('#rows li')).to_have_count(4)
        first=page.locator('#rows li').first
        expect(first.locator('summary')).to_contain_text('$1,200,000')
        expect(first.locator('.year')).to_have_count(4)
        expect(first.get_by_text('Read the NSERC award record')).to_have_attribute('href',re.compile('/788921$'))
        first.get_by_text('Link to this file').click()
        page.reload()
        expect(page.locator('#rows li')).to_have_count(4)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        # Project links are canonical in saved pages and relative in the local explorer.
        page.locator('#rows h3 a').first.click()
        expect(page.locator('h1')).to_contain_text('Jason Gu')
        expect(page.locator('.year a')).to_have_count(4)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.goto(base+'/results/dalhousie-engineering/')
        expect(page.locator('.year a')).to_have_count(14)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors,errors
        browser.close()
finally:server.shutdown()
