import asyncio, uuid, logging
from sqlalchemy import select
from .db import Session, Record
from .vision import ocr, detect, understand, ToolUnavailable
log=logging.getLogger('baseer.agent')
LIMIT=asyncio.Semaphore(2)

import re as _re
_AR_DIACRITICS=_re.compile('[\u064B-\u0652\u0670\u0640]')
# Deterministic Arabic target matching for the 80 COCO classes (no model, no hallucination).
TARGETS={'كوب':'cup','كأس':'wine_glass','زجاجة':'bottle','قنينة':'bottle','كرسي':'chair','أريكة':'couch',
 'طاولة':'dining_table','سرير':'bed','سيارة':'car','شاحنة':'truck','حافلة':'bus','دراجة':'bicycle',
 'دراجة نارية':'motorcycle','قطار':'train','طائرة':'airplane','قارب':'boat','قطة':'cat','كلب':'dog',
 'شخص':'person','إنسان':'person','رجل':'person','امرأة':'person','طائر':'bird','حصان':'horse','خروف':'sheep',
 'بقرة':'cow','هاتف':'cell_phone','جوال':'cell_phone','حاسوب':'laptop','لابتوب':'laptop','كتاب':'book',
 'حقيبة':'backpack','شنطة':'handbag','ساعة':'clock','تلفاز':'tv','تلفزيون':'tv','فأرة':'mouse',
 'لوحة مفاتيح':'keyboard','ميكروويف':'microwave','فرن':'oven','محمصة':'toaster','ثلاجة':'refrigerator',
 'حوض':'sink','مرحاض':'toilet','مزهرية':'vase','مقص':'scissors','فرشاة أسنان':'toothbrush','مظلة':'umbrella',
 'حقيبة سفر':'suitcase','كرة':'sports_ball','موز':'banana','تفاح':'apple','برتقال':'orange','بيتزا':'pizza',
 'كعكة':'cake','دونات':'donut','جزر':'carrot','بروكلي':'broccoli','شطيرة':'sandwich','وعاء':'bowl','ملعقة':'spoon',
 'شوكة':'fork','سكين':'knife','مقعد':'bench','إشارة مرور':'traffic_light','نبات':'potted_plant','دمية':'teddy_bear',
 'مضرب تنس':'tennis_racket','لوح تزلج':'skateboard','مجفف شعر':'hair_drier','ريموت':'remote','جهاز تحكم':'remote'}

def normalize(text):
    text=_AR_DIACRITICS.sub('',text or '')
    return text.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ى','ي').replace('ة','ه').lower()

def locate(objects, question):
    text=normalize(question)
    label=None
    for word,target in sorted(TARGETS.items(),key=lambda kv:-len(kv[0])):
        if normalize(word) in text: label=target; break
    if not label:
        for obj in objects:
            if normalize(obj['label_ar']) in text or obj['label'].replace('_',' ') in text:
                label=obj['label']; break
    if not label:
        return ('لم أحدد الشيء المطلوب. اكتب اسم شيء واضح مثل: كوب، كرسي، هاتف، باب السيارة غير مدعوم لأنه ليس من الفئات الثمانين. '
                'يتعرف النموذج على 80 فئة فقط من كائنات COCO، ولا يتعرف على الأبواب أو السلالم أو حفر الطريق.')
    found=[o for o in objects if o['label']==label]
    if not found:
        return ('لم أجد «'+ ({v:k for k,v in TARGETS.items()}.get(label,label)) +'» بين الأجسام المكتشفة في هذه الصورة. '
                'هذا لا يثبت عدم وجوده: الإضاءة والزاوية والمسافة والانسداد وحدود النموذج تؤثر في الاكتشاف. أعد التصوير من زاوية أخرى.')
    found=sorted(found,key=lambda o:-o['confidence'])[:4]
    name=found[0]['label_ar']
    parts=[]
    for i,o in enumerate(found,1):
        parts.append(('الأقرب للوسط: ' if i==1 and o['position']=='وسط الصورة' else '')+name+' في '+o['position']+' (ثقة '+str(round(o['confidence']*100))+'%)')
    return ('وجدت '+str(len(found))+' من «'+name+'»: '+'؛ '.join(parts)+'. '
            'الموضع نسبي داخل الصورة فقط، وليس مسافة حقيقية أو اتجاه مشي آمن؛ لا تستخدمه لعبور الطريق.')

class VisualAgent:
    # Explicit tool orchestration, not a trained model. Scene reasoning uses the configured VLM.
    def plan(self,mode,question):
        if mode=='read': return ['ocr']
        if mode=='find': return ['detect']
        if mode=='detect': return ['detect']
        if mode=='describe': return ['detect','vision']
        return ['ocr','detect','vision']
    async def run(self,image,jpeg,question,mode,visitor,conversation,save,cloud_consent):
        plan=self.plan(mode,question);tools={};errors=[];engines=[]
        context=[]
        if save:
            with Session() as db:
                rows=db.scalars(select(Record).where(Record.visitor==visitor,Record.conversation==conversation).order_by(Record.created.desc()).limit(3)).all()
                for row in reversed(rows): context.extend([{'role':'user','content':row.question[:2000]},{'role':'assistant','content':row.answer[:3000]}])
        async with LIMIT:
            async def invoke(name,fn):
                try: return name,await asyncio.to_thread(fn,image),None
                except ToolUnavailable as exc: return name,None,str(exc)
            jobs=[invoke(name,ocr if name=='ocr' else detect) for name in plan if name!='vision']
            for name,result,error in await asyncio.gather(*jobs):
                if error: errors.append({'tool':name,'message':error})
                else: tools[name]=result;engines.append(result['engine'])
            answer='';generated=False
            if mode=='find' and 'detect' in tools:
                answer=locate(tools['detect']['objects'],question);engines.append('position-matcher ar')
            if 'vision' in plan:
                from .config import PROVIDER
                if PROVIDER=='openai' and not cloud_consent:
                    errors.append({'tool':'vision','message':'يلزم تفعيل الموافقة على إرسال الصورة إلى مزود السحابة في الإعدادات.'})
                else:
                    try:
                        result=await understand(jpeg,question,context,tools)
                        answer=result['answer'];engines.append(result['engine']);generated=True
                    except ToolUnavailable as exc: errors.append({'tool':'vision','message':str(exc)})
            if not answer:
                pieces=[]
                if 'ocr' in tools:
                    pieces.append('النص المقروء: '+tools['ocr']['text'] if tools['ocr']['text'] else 'لم أتمكن من استخراج نص واضح من الصورة.')
                if 'detect' in tools:
                    objects=tools['detect']['objects']
                    pieces.append('الأجسام المكتشفة: '+ '، '.join(o['label_ar']+' في '+o['position'] for o in objects[:12]) if objects else 'لم يكتشف النموذج أجساما فوق عتبة الثقة. هذا لا يعني خلو المشهد من العوائق.')
                answer='\n\n'.join(pieces) if pieces else 'لم تتوفر أداة تحليل ناجحة. راجع التنبيهات والإعدادات.'
            rid=str(uuid.uuid4())
            if save and tools or save and generated:
                with Session() as db:
                    db.add(Record(id=rid,visitor=visitor,conversation=conversation,question=question,answer=answer,mode=mode));db.commit()
            log.info('analysis complete tools=%s partial=%s',','.join(engines),bool(errors))
            return {'id':rid,'conversation':conversation,'answer':answer,'tools':tools,'engines':engines,'warnings':errors,
                'status':'partial' if errors and (tools or generated) else 'unavailable' if errors else 'ok',
                'generated':generated,'saved':bool(save and (tools or generated)),
                'safety':'مساعد وصفي قد يخطئ؛ ليس بديلا للعصا البيضاء أو دليلا لعبور الطريق أو اتخاذ قرار طبي.'}
agent=VisualAgent()
