"""Actual Chromium integration tests. Camera uses SYNTHETIC browser hardware only.
Requires server running at BASEER_TEST_URL (default localhost:8000).
Does not assert physical camera, real microphone, Arabic voice availability, or Render.
"""
import json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
URL=os.getenv('BASEER_TEST_URL','http://127.0.0.1:8000')
OUT=ROOT/'artifacts';OUT.mkdir(exist_ok=True)
report={};errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(args=['--no-sandbox','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream'])
    context=browser.new_context(viewport={'width':1440,'height':1120},permissions=['camera','microphone'])
    page=context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(URL);page.get_by_role('button',name='تحليل الصورة',exact=True).wait_for(state='visible')
    page.wait_for_timeout(1500); assert not page.locator('.analyze-btn').is_disabled()
    report['frontend_backend_connected']=True
    page.screenshot(path=str(OUT/'desktop.png'),full_page=True)
    page.get_by_role('button',name='تشغيل الكاميرا',exact=True).click()
    page.get_by_role('button',name='التقاط',exact=True).wait_for(state='visible')
    page.wait_for_timeout(1500); assert page.locator('video').evaluate('(v) => v.videoWidth > 0')
    page.get_by_role('button',name='التقاط',exact=True).click()
    page.get_by_alt_text('الصورة المحددة للتحليل').wait_for()
    report['synthetic_camera_capture']=True
    page.get_by_role('button',name='الإعدادات',exact=True).click()
    page.get_by_label('قراءة الإجابات تلقائيًا',exact=False).uncheck()
    page.wait_for_timeout(300)
    page.get_by_role('button',name='المساعد البصري',exact=True).click()
    page.get_by_role('button',name='اقرأ لي',exact=False).click()
    page.get_by_role('button',name='تحليل الصورة',exact=True).click()
    page.get_by_text('اكتمل التحليل',exact=True).wait_for(timeout=60000)
    report['capture_to_ocr_api_to_result']=True
    page.screenshot(path=str(OUT/'analysis.png'),full_page=True)
    fixture=OUT/'english-fixture.png'
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('RGB',(1000,240),'white');d=ImageDraw.Draw(im);d.text((25,70),'BASEER TEST',fill='black',font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',65));im.save(fixture)
    page.locator('input[type=file]').set_input_files(str(fixture));page.get_by_role('button',name='تحليل الصورة',exact=True).click()
    page.get_by_text('النص المقروء:',exact=False).wait_for(timeout=60000)
    assert 'BASEER' in page.locator('.answer').inner_text()
    report['upload_real_ocr']=True
    page.get_by_role('button',name='الإعدادات',exact=True).click()
    page.get_by_label('الموافقة على حفظ النتائج النصية',exact=False).check()
    page.wait_for_timeout(300)
    page.get_by_role('button',name='المساعد البصري',exact=True).click()
    page.get_by_role('button',name='تحليل الصورة',exact=True).click()
    page.get_by_text('اكتمل التحليل',exact=True).wait_for(timeout=60000)
    page.get_by_role('button',name='سجل المساعدة',exact=True).click()
    page.locator('.history-item').first.wait_for();report['history_roundtrip']=True
    page.get_by_role('button',name='المساعد البصري',exact=True).click()
    page.wait_for_timeout(400)
    page.evaluate('navigator.serviceWorker.ready')
    report['service_worker_registered']=page.evaluate('!!navigator.serviceWorker.controller')
    context.set_offline(True);page.reload();page.get_by_role('heading',name='العالم أقرب إليك مع بصير.').wait_for()
    assert page.get_by_role('button',name='تحليل الصورة',exact=True).is_disabled()
    report['offline_shell_no_analysis']=True
    context.set_offline(False);page.reload();page.wait_for_timeout(500)
    mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    m=mobile.new_page();m.goto(URL);m.get_by_role('heading',name='العالم أقرب إليك مع بصير.').wait_for()
    assert m.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    report['mobile_viewport_no_horizontal_overflow']=True
    m.screenshot(path=str(OUT/'mobile.png'),full_page=True)
    report['javascript_errors']=errors
    assert not errors,errors
    browser.close()
(OUT/'browser-results.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
print(json.dumps(report,indent=2,ensure_ascii=False))
