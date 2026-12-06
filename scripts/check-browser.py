#!/usr/bin/env python3
"""Real-browser checks and 2x review captures on a disposable local preview."""
import json,os,sys
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
base=sys.argv[1] if len(sys.argv)>1 else json.loads((ROOT/'work/preview.json').read_text())['url']
assert urlparse(base).hostname in ('localhost','127.0.0.1'),'Browser writes require a local fixture'
fixtures=json.loads((ROOT/'frontend/assets/fixtures.json').read_text());out=ROOT/'docs/review';out.mkdir(parents=True,exist_ok=True)
results=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),headless=True,args=['--no-sandbox'])
 context=browser.new_context(viewport={'width':1440,'height':1000},device_scale_factor=2)
 page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 def visit(view,who,record=None):
  page.goto(base+'/app/#view='+view+'&as='+who+('&record='+record if record else ''))
  page.wait_for_function("document.querySelector('#feedback').textContent.includes('Live records loaded')",timeout=45000)
 def snap(name):
  from PIL import Image
  temp=ROOT/'work'/f'{name}.png';page.screenshot(path=str(temp),full_page=True)
  Image.open(temp).save(out/(name+'.webp'),quality=85)
 def refused(button,fragment):
  page.get_by_role('button',name=button,exact=True).first.click()
  page.wait_for_function("document.querySelector('#feedback').classList.contains('error')")
  assert fragment.lower() in page.locator('#feedback').inner_text().lower(),page.locator('#feedback').inner_text()
  results.append({'button':button,'response':page.locator('#feedback').inner_text()})
 page.goto(base);page.get_by_role('heading',level=1).wait_for();snap('01-landing')
 visit('pipeline','analyst1');snap('02-pipeline')
 visit('committee','ic3',fixtures['ids']['icmemo']['reelhaven']);refused('Check quorum & approve','three distinct');snap('03-ic-veto')
 visit('pipeline','legal1',fixtures['targets']['tallyform']);refused('Sign within mandate','mandate');snap('04-signing-refusal')
 visit('integration','integration1');refused('Approve & cut over','guard');snap('05-cutover-refusal')
 visit('pricing','finance1');refused('Check notice & make effective','30 elapsed');snap('06-pricing-refusal')
 # Two reviewers complete auth in the browser, then billing becomes available.
 visit('integration','integration2');page.get_by_role('button',name='Approve & cut over',exact=True).first.click();page.wait_for_function("document.querySelector('#feedback').textContent.startsWith('Saved.')")
 page.get_by_role('button',name='Verify & complete',exact=True).click();page.wait_for_function("document.querySelector('#feedback').textContent.startsWith('Saved.')")
 page.get_by_role('button',name='Approve & cut over',exact=True).first.click();page.wait_for_function("document.querySelector('#feedback').textContent.startsWith('Saved.')")
 results.append({'browser_workflow':'Independent auth cutover, completion, then billing cutover','passed':True})
 for width in [1440,390,320]:
  page.set_viewport_size({'width':width,'height':1000})
  for theme in ['dark','light']:
   for view,who in [('pipeline','analyst1'),('committee','ic3'),('integration','integration2'),('pricing','finance1')]:
    visit(view,who);page.evaluate("theme=>{document.documentElement.dataset.theme=theme;localStorage.setItem('acquisition-theme',theme)}",theme)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),(view,width,theme)
    results.append({'view':view,'width':width,'theme':theme,'overflow':False})
   if width==390:snap('07-mobile-'+theme)
 assert not errors,errors
 # Navigation/details controls preserve loaded application and panel states.
 page.set_viewport_size({'width':1440,'height':1000});visit('pipeline','analyst1')
 page.locator('#nav-toggle').click();assert page.locator('#app-nav').is_hidden()
 page.locator('#details-toggle').click();assert page.locator('#details').is_hidden()
 page.locator('#nav-toggle').click();page.get_by_role('link',name='02 Investment committee').click();page.wait_for_function("document.querySelector('#view-title').textContent==='Investment committee'")
 assert page.locator('#details').is_hidden()
 browser.close()
(ROOT/'work/browser-checks.json').write_text(json.dumps(results,indent=2)+'\n')
print(f'{len(results)} browser checks passed; 2x captures in {out}')
