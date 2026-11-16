from backend.agent import locate

OBJ=[{'label':'cup','label_ar':'كوب','confidence':0.72,'position':'يسار الصورة','box':[0.1,0.2,0.3,0.4]},
     {'label':'cup','label_ar':'كوب','confidence':0.41,'position':'يمين الصورة','box':[0.7,0.2,0.9,0.4]},
     {'label':'chair','label_ar':'كرسي','confidence':0.66,'position':'وسط الصورة','box':[0.4,0.3,0.6,0.6]}]

def test_find_arabic_target():
    answer=locate(OBJ,'أين الكوب؟')
    assert 'كوب' in answer and 'يسار الصورة' in answer and 'ثقة 72%' in answer
    assert 'ليس مسافة حقيقية' in answer

def test_find_english_label():
    assert 'كرسي' in locate(OBJ,'where is the chair')

def test_find_absent_object_is_honest():
    answer=locate(OBJ,'أين السيارة')
    assert 'لم أجد' in answer and 'لا يثبت عدم وجوده' in answer

def test_find_unsupported_vocabulary():
    answer=locate(OBJ,'أين السلم')
    assert 'أحدد' in answer and '80' in answer

def test_find_mode_never_calls_llm(client,png):
    r=client.post('/api/analyze',files={'image':('i.png',png,'image/png')},data={'mode':'find','question':'أين الكوب'})
    assert r.status_code==200
    body=r.json()
    assert body['status']=='ok' and body['generated'] is False
    assert 'أحدد' in body['answer'] or 'لم أجد' in body['answer']
