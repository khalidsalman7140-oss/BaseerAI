import React,{useEffect,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Eye,Camera,Upload,Mic,MicOff,Volume2,VolumeX,ScanLine,FileText,Boxes,Sparkles,Settings2,History,ArrowUpLeft,ShieldCheck,CircleHelp,X,Download,Trash2,RefreshCw,Check,WifiOff,ChevronLeft,LoaderCircle,MessageCircle,MapPin,Sun,Moon,Zap,Copy,Share2,Repeat,ArrowRight,Phone,Heart,Copyright,Menu} from 'lucide-react';
import './style.css';
const initial={auto_speak:true,rate:1,language:'ar-SA',high_contrast:false,large_text:false,save_history:false,cloud_consent:false,theme:'dark'};
const MODES=[
 {id:'auto',icon:Sparkles,title:'اسأل بصير',desc:'فهم الصورة والإجابة عن سؤالك'},
 {id:'read',icon:FileText,title:'اقرأ لي',desc:'نصوص ومستندات ولافتات'},
 {id:'find',icon:MapPin,title:'أين الشيء؟',desc:'حدّد موضع كوب أو كرسي أو هاتف'},
 {id:'detect',icon:Boxes,title:'ماذا أمامي؟',desc:'أشياء الصورة ومواضعها'},
 {id:'describe',icon:ScanLine,title:'صف المشهد',desc:'وصف عربي شامل لما حولك'},
];
const DEFAULTS={read:'اقرأ كل النص الظاهر في الصورة',find:'أين أقرب كوب؟',detect:'ما الأجسام الموجودة ومواضعها؟',describe:'صف المشهد باللغة العربية',auto:'ساعدني على فهم هذه الصورة'};
function App(){
 const [page,setPage]=useState('home');
 const [settings,setSettings]=useState(initial);
 const [caps,setCaps]=useState(null);
 const [ready,setReady]=useState(false);
 const [error,setError]=useState('');
 const [notice,setNotice]=useState('');
 const [online,setOnline]=useState(navigator.onLine);
 const [busy,setBusy]=useState(false);
 const [camera,setCamera]=useState(false);
 const [listening,setListening]=useState(false);
 const [preview,setPreview]=useState('');
 const [result,setResult]=useState(null);
 const [question,setQuestion]=useState('');
 const [mode,setMode]=useState('auto');
 const [history,setHistory]=useState([]);
 const [install,setInstall]=useState(null);
 const [speaking,setSpeaking]=useState(false);
 const [flash,setFlash]=useState(false);
 const [zoom,setZoom]=useState(1);
 const [continuous,setContinuous]=useState(false);
 const [showBoxes,setShowBoxes]=useState(true);
 const [menu,setMenu]=useState(false);
 const token=useRef(''),file=useRef(null),input=useRef(null),video=useRef(null),stream=useRef(null),recognition=useRef(null),conversation=useRef(crypto.randomUUID()),abort=useRef(null),resultRef=useRef(null),pending=useRef(false),loop=useRef(null),live=useRef(false);

 async function api(url,opts={}){
  const r=await fetch('/api'+url,{...opts,headers:{...(opts.body instanceof FormData?{}:{'Content-Type':'application/json'}),'X-CSRF-Token':token.current,...opts.headers}});
  if(!r.ok){let d;try{d=await r.json()}catch{};throw new Error(typeof d?.detail==='string'?d.detail:'تعذر تنفيذ الطلب ('+r.status+')')}
  return r.json();
 }
 async function initialize(){
  try{setError('');const s=await api('/session');token.current=s.csrf;
   const [c,p]=await Promise.all([api('/capabilities'),api('/settings')]);
   setCaps(c);setSettings({...initial,...p});setReady(true);
  }catch{setError('تعذر الاتصال بالخادم. تأكد أن الخدمة تعمل ثم أعد المحاولة.')}
 }
 useEffect(()=>{initialize();
  const off=()=>setOnline(false);
  const on=()=>{setOnline(true);setNotice('عاد الاتصال بالإنترنت.')};
  const installEvent=e=>{e.preventDefault();setInstall(e)};
  window.addEventListener('offline',off);window.addEventListener('online',on);window.addEventListener('beforeinstallprompt',installEvent);
  if('serviceWorker'in navigator)navigator.serviceWorker.register('/sw.js').catch(()=>{});
  return()=>{window.removeEventListener('offline',off);window.removeEventListener('online',on);window.removeEventListener('beforeinstallprompt',installEvent);
   clearInterval(loop.current);stream.current?.getTracks().forEach(t=>t.stop());recognition.current?.abort();window.speechSynthesis?.cancel();abort.current?.abort()}
 },[]);
 useEffect(()=>{document.documentElement.dataset.theme=settings.theme;document.documentElement.dataset.contrast=settings.high_contrast?'high':'normal';document.documentElement.dataset.large=settings.large_text?'yes':'no'},[settings]);
 useEffect(()=>{if(camera&&video.current&&stream.current){video.current.srcObject=stream.current;video.current.style.transform='scale('+zoom+')';video.current.play().catch(()=>setError('اضغط تشغيل الكاميرا مرة أخرى.'))}},[camera,page,zoom]);
 useEffect(()=>{if(page==='history'&&ready)api('/history').then(setHistory).catch(e=>setError(e.message));if(page!=='home'){stopCamera();stopLoop()}},[page,ready]);
 useEffect(()=>{if(!preview)return;return()=>URL.revokeObjectURL(preview)},[preview]);

 function speak(text){
  if(!('speechSynthesis'in window)){setNotice('تحويل النص إلى صوت غير مدعوم في هذا المتصفح.');return}
  speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(text);u.lang=settings.language;u.rate=settings.rate;
  const voice=speechSynthesis.getVoices().find(v=>v.lang.startsWith(settings.language.slice(0,2)));
  if(voice)u.voice=voice;else setNotice('لا يوجد صوت عربي مثبت في نظامك؛ قد تحتاج إضافة صوت عربي من إعدادات الجهاز.');
  u.onstart=()=>setSpeaking(true);u.onend=()=>setSpeaking(false);
  u.onerror=()=>{setSpeaking(false);setNotice('تعذر تشغيل الصوت. تحقق من أصوات النظام وأذونات المتصفح.')};
  speechSynthesis.speak(u);
 }
 function stopSpeech(){window.speechSynthesis?.cancel();setSpeaking(false)}
 function stopCamera(){stream.current?.getTracks().forEach(t=>t.stop());stream.current=null;setCamera(false);setFlash(false);setZoom(1)}
 function stopLoop(){live.current=false;setContinuous(false);clearInterval(loop.current)}
 async function startCamera(){
  setError('');stopCamera();
  if(!window.isSecureContext){setError('الكاميرا تحتاج اتصالًا آمنًا HTTPS أو localhost.');return}
  if(!navigator.mediaDevices?.getUserMedia){setError('الكاميرا غير مدعومة في هذا المتصفح.');return}
  try{
   stream.current=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1280},height:{ideal:960}},audio:false});
   setCamera(true);setNotice('الكاميرا تعمل. وجّهها نحو الشيء ثم اضغط التقاط صورة.');
  }catch(e){
   setError(e.name==='NotAllowedError'?'لم تمنح إذن الكاميرا. اسمح به من إعدادات الموقع، أو ارفع صورة من الجهاز.':'تعذر تشغيل الكاميرا. قد تكون مستخدمة في تطبيق آخر أو غير متصلة.');
  }
 }
 async function toggleTorch(){
  const track=stream.current?.getVideoTracks()[0];
  if(!track?.getCapabilities?.().torch){setNotice('الفلاش غير متاح لهذه الكاميرا أو هذا المتصفح.');return}
  try{await track.applyConstraints({advanced:[{torch:!flash}]});setFlash(!flash)}
  catch{setNotice('تعذر التحكم بالفلاش على هذا الجهاز.')}
 }
 function selectImage(blob){
  if(!blob)return;
  if(blob.size>8*1024*1024){setError('الحد الأقصى لحجم الصورة 8 ميجابايت.');return}
  if(!['image/jpeg','image/png','image/webp'].includes(blob.type)){setError('اختر صورة JPEG أو PNG أو WebP.');return}
  stopCamera();stopLoop();
  if(file.current&&preview)URL.revokeObjectURL(preview);
  file.current=blob;setPreview(URL.createObjectURL(blob));setResult(null);
  conversation.current=crypto.randomUUID();setNotice('الصورة جاهزة. اختر نوع المساعدة ثم اضغط تحليل الصورة.');setError('');
 }
 function grabFrame(){
  if(!video.current?.videoWidth)return null;
  const c=document.createElement('canvas');c.width=video.current.videoWidth;c.height=video.current.videoHeight;
  c.getContext('2d').drawImage(video.current,0,0);
  return new Promise(res=>c.toBlob(b=>res(b?new File([b],'camera.jpg',{type:'image/jpeg'}):null),'image/jpeg',.9));
 }
 async function capture(){
  const f=await grabFrame();
  if(!f){setError('انتظر حتى تعمل الكاميرا ثم أعد المحاولة.');return}
  selectImage(f);
 }
 function voiceCommand(){
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){setNotice('الإملاء الصوتي غير مدعوم هنا. استخدم لوحة المفاتيح أو إملاء النظام.');return}
  if(listening){recognition.current?.stop();return}
  if(!window.confirm('قد يرسل متصفحك الصوت إلى خدمة خارجية للتعرف على الكلام. هل تسمح ببدء الإملاء؟'))return;
  const r=new SR();r.lang=settings.language;r.interimResults=false;r.maxAlternatives=1;recognition.current=r;
  r.onstart=()=>setListening(true);r.onend=()=>setListening(false);
  r.onerror=e=>{setListening(false);setError('تعذر التعرف الصوتي: '+(e.error==='not-allowed'?'امنح إذن الميكروفون.':'تحقق من الاتصال ودعم المتصفح.'))};
  r.onresult=e=>{setQuestion(e.results[0][0].transcript);setNotice('تم التقاط سؤالك صوتيًا. راجعه ثم اضغط تحليل الصورة.')};
  try{r.start()}catch{setError('تعذر بدء الإملاء الصوتي.')}
 }
 async function runAnalysis(blob,currentMode,quiet){
  if(!blob)return null;
  if(!online){if(!quiet)setError('أنت غير متصل. التحليل يحتاج اتصالًا بالخادم.');return null}
  pending.current=true;if(!quiet)setBusy(true);if(!quiet){setError('');setResult(null);stopSpeech()}
  const form=new FormData();
  form.append('image',blob,'image.jpg');
  form.append('question',question.trim()||DEFAULTS[currentMode]);
  form.append('mode',currentMode);
  form.append('conversation',conversation.current);
  abort.current=new AbortController();
  const timer=setTimeout(()=>abort.current?.abort(),100000);
  try{
   const data=await api('/analyze',{method:'POST',body:form,signal:abort.current.signal});
   if(quiet){if(live.current){setResult(data);const text=data.answer.replace(/\s+/g,' ').slice(0,600);if(settings.auto_speak)speak(text)}}
   else{setResult(data);setTimeout(()=>resultRef.current?.focus(),60);if(settings.auto_speak)speak(data.answer)}
   return data;
  }catch(e){if(!quiet)setError(e.name==='AbortError'?'توقف انتظار النتيجة. قد يستمر التحليل على الخادم.':e.message)}
  finally{clearTimeout(timer);if(!quiet)setBusy(false);pending.current=false}
  return null;
 }
 async function analyze(e){e?.preventDefault();if(pending.current)return;if(!file.current){setError('التقط صورة أو ارفع صورة أولًا.');return}await runAnalysis(file.current,mode,false)}
 async function toggleContinuous(){
  if(continuous){stopLoop();setNotice('توقفت القراءة المستمرة.');return}
  if(!camera){setError('شغّل الكاميرا أولًا للقراءة المستمرة.');return}
  if(!window.confirm('القراءة المستمرة ترسل صورة من الكاميرا كل 9 ثوانٍ إلى الخادم حتى توقفها. هل توافق؟'))return;
  setMode('read');live.current=true;setContinuous(true);setNotice('القراءة المستمرة تعمل. اضغط زر التوقف عند الانتهاء.');
  loop.current=setInterval(async()=>{
   if(!live.current||pending.current)return;
   const f=await grabFrame();if(f)await runAnalysis(f,'read',true);
  },9000);
  const first=await grabFrame();if(first)await runAnalysis(first,'read',true);
 }
 async function saveSetting(key,value){
  const previous=settings,next={...settings,[key]:value};
  setSettings(next);
  try{const saved=await api('/settings',{method:'PUT',body:JSON.stringify(next)});setSettings({...initial,...saved});setNotice('تم حفظ الإعدادات.')}
  catch(e){setSettings(previous);setError(e.message)}
 }
 async function clearHistory(){
  if(!window.confirm('حذف جميع النتائج المحفوظة نهائيًا؟'))return;
  try{await api('/history',{method:'DELETE'});setHistory([]);setNotice('تم حذف السجل.')}catch(e){setError(e.message)}
 }
 async function forget(){
  if(!window.confirm('حذف الجلسة والإعدادات والسجل؟ لا يمكن استرجاعها.'))return;
  try{await api('/account',{method:'DELETE'});setHistory([]);setResult(null);await initialize();setNotice('تم حذف بيانات الجلسة.')}catch(e){setError(e.message)}
 }
 async function copyResult(){
  if(!result)return;
  try{await navigator.clipboard.writeText(result.answer);setNotice('تم نسخ الإجابة.')}
  catch{setNotice('تعذر النسخ من المتصفح. حدد النص يدويًا.')}
 }
 async function shareResult(){
  if(!result)return;
  if(navigator.share){try{await navigator.share({title:'بصير AI',text:result.answer});return}catch{}}
  copyResult();
 }
 const objects=result?.tools?.detect?.objects||[];
 const boxLabel=o=>o.label_ar+' '+Math.round(o.confidence*100)+'%';

 return <div className="shell">
  <a className="skip" href="#main">انتقل إلى المحتوى الرئيسي</a>
  <header className="mobile-bar">
   <button className="icon-btn" aria-label="فتح القائمة" aria-expanded={menu} onClick={()=>setMenu(!menu)}><Menu size={20}/></button>
   <span className="mini-brand"><i><Eye size={17}/></i> بصير <b>AI</b></span>
   <button className="icon-btn" aria-label="تبديل الوضع" onClick={()=>saveSetting('theme',settings.theme==='dark'?'light':'dark')}>{settings.theme==='dark'?<Sun size={18}/>:<Moon size={18}/>}</button>
  </header>
  <aside className={'sidebar '+(menu?'open':'')}>
   <a className="brand" href="/" aria-label="بصير AI — الصفحة الرئيسية">
    <span className="brand-icon"><Eye size={26}/></span>
    <span className="brand-text">بصير <b>AI</b><small>BASEER · مساعدك البصري</small></span>
   </a>
   <div className="workspace-label">مساحتك الذكية</div>
   <nav aria-label="التنقل الرئيسي">
    {[{id:'home',icon:ScanLine,label:'المساعد البصري'},{id:'history',icon:History,label:'سجل المساعدة'},{id:'settings',icon:Settings2,label:'الإعدادات'},{id:'owner',icon:Heart,label:'عن المالك'},{id:'help',icon:CircleHelp,label:'دليل الاستخدام'}].map(({id,icon:Icon,label})=>
     <button key={id} className={'nav-item '+(page===id?'active':'')} aria-current={page===id?'page':undefined} onClick={()=>{setPage(id);setMenu(false)}}>
      <Icon size={19}/><span>{label}</span>{page===id&&<span className="nav-dot"/>}
     </button>)}
   </nav>
   <div className="sidebar-bottom">
    <div className="private-card">
     <ShieldCheck size={22}/>
     <strong>خصوصيتك أولًا</strong>
     <p>صورك لا تُحفظ على الخادم. أنت تتحكم في سجل نتائجك وإعداداتك.</p>
     <a href="/privacy.html" target="_blank" rel="noreferrer">سياسة الخصوصية <ArrowUpLeft size={13}/></a>
    </div>
    <a className="owner" href="#" onClick={e=>{e.preventDefault();setPage('owner');setMenu(false)}}>
     <img src="/owner-160.jpg" alt="صورة مالك بصير AI" className="owner-avatar"/>
     <span>المهندس خالد سلمان<small>مالك المشروع ومؤسسه</small></span>
    </a>
    <small className="version">BASEER AI · الإصدار 0.2.0</small>
   </div>
  </aside>
  <div className="main-shell">
   <div className="topbar">
    <div className="breadcrumb">مساحتك <ChevronLeft size={13}/><strong>{{home:'المساعد البصري',history:'سجل المساعدة',settings:'الإعدادات',owner:'عن المالك',help:'دليل الاستخدام'}[page]}</strong></div>
    <div className="top-actions">
     <span className={'connection '+(online?'':'offline')}><i/>{online?'متصل بالإنترنت':'غير متصل'}</span>
     {install&&<button className="btn small secondary install-btn" onClick={async()=>{await install.prompt();setInstall(null)}}><Download size={15}/> تثبيت التطبيق</button>}
     <button className="icon-btn" aria-label={settings.theme==='dark'?'التبديل إلى الوضع الفاتح':'التبديل إلى الوضع الداكن'} onClick={()=>saveSetting('theme',settings.theme==='dark'?'light':'dark')} title="الوضع الفاتح / الداكن">{settings.theme==='dark'?<Sun size={18}/>:<Moon size={18}/>}</button>
     <button className="icon-btn" aria-label={speaking?'إيقاف الصوت':'قراءة النتيجة'} onClick={()=>{if(speaking)stopSpeech();else if(result)speak(result.answer);else setPage('settings')}}>{speaking?<VolumeX size={18}/>:<Volume2 size={18}/>}</button>
    </div>
   </div>
   <main id="main" tabIndex="-1">
    {!online&&<div className="banner warn" role="status"><WifiOff size={17}/> أنت غير متصل. الواجهة متاحة، لكن التحليل يحتاج اتصالًا.</div>}
    {error&&<div className="banner error" role="alert"><span>{error}</span><button className="icon-btn" aria-label="إغلاق التنبيه" onClick={()=>setError('')}><X size={17}/></button></div>}
    <div className="sr-only" aria-live="polite">{notice}</div>
    {!ready&&<button className="btn secondary" onClick={initialize}><RefreshCw size={16}/> إعادة الاتصال بالخادم</button>}

    {page==='home'&&<>
     <section className="welcome">
      <div>
       <div className="eyebrow"><span/> تقنية تصنع فرقًا · إصدار 0.2.0</div>
       <h1>العالم أقرب <em>إليك</em> مع بصير.</h1>
       <p>وجّه الكاميرا، اسأل بصوتك أو بكتابتك، واسمع الإجابة بالعربية. بسيط كفاية ليستخدمه الجميع.</p>
      </div>
      <div className="welcome-badge"><img src="/owner-160.jpg" alt=""/><div><small>مالك المشروع</small><strong>المهندس خالد سلمان</strong></div></div>
     </section>
     <div className="content-grid">
      <section className="panel vision-panel" aria-label="الصورة والكاميرا">
       <div className="panel-title">
        <div><Camera size={19}/><h2>عينك على العالم</h2></div>
        <span className="tiny-label">{continuous?'قراءة مستمرة':camera?'الكاميرا تعمل':preview?'صورة جاهزة':'بانتظار صورة'}</span>
       </div>
       <div className={'viewfinder '+(preview?'has-image':'')}>
        {camera?<><video ref={video} autoPlay muted playsInline aria-label="بث الكاميرا المباشر"/>
          {showBoxes&&preview&&objects.length>0&&<div className="overlay" aria-hidden="true">{objects.map((o,i)=><span key={i} className="bbox" style={{left:(o.box[0]*100)+'%',top:(o.box[1]*100)+'%',width:((o.box[2]-o.box[0])*100)+'%',height:((o.box[3]-o.box[1])*100)+'%'}}><b>{boxLabel(o)}</b></span>)}</div>}
         </>:
         preview?<div className="image-stack">
          <img src={preview} alt="الصورة المحددة للتحليل"/>
          {showBoxes&&objects.length>0&&<div className="overlay">{objects.map((o,i)=><span key={i} className="bbox" style={{left:(o.box[0]*100)+'%',top:(o.box[1]*100)+'%',width:((o.box[2]-o.box[0])*100)+'%',height:((o.box[3]-o.box[1])*100)+'%'}}><b>{boxLabel(o)}</b></span>)}</div>}
         </div>:
         <div className="camera-placeholder">
          <div className="scan-corners" aria-hidden="true"><Camera size={44} strokeWidth={1.3}/></div>
          <h3>كل صورة، حكاية أوضح</h3>
          <p>شغّل الكاميرا أو ارفع صورة من جهازك<br/>لنكتشف تفاصيلها معًا</p>
          <button className="btn primary" onClick={startCamera}><Camera size={18}/> تشغيل الكاميرا</button>
          <span className="permission-note"><ShieldCheck size={13}/> لن تعمل الكاميرا إلا بعد إذنك</span>
         </div>}
        {camera&&<span className="live-badge"><i/> مباشر</span>}
       </div>
       <div className="camera-toolbar">
        <div className="cam-left">
         {camera&&<>
          <button className="chip" aria-pressed={flash} onClick={toggleTorch}><Zap size={15}/> فلاش</button>
          <button className="chip" onClick={()=>setZoom(z=>z>=2?1:+(z+.5).toFixed(1))}><ScanLine size={15}/> تكبير {zoom}×</button>
          <button className={'chip '+(continuous?'on':'')} aria-pressed={continuous} onClick={toggleContinuous}><Repeat size={15}/> {continuous?'إيقاف القراءة':'قراءة مستمرة'}</button>
         </>}
         {preview&&!camera&&<button className={'chip '+(showBoxes?'on':'')} aria-pressed={showBoxes} onClick={()=>setShowBoxes(!showBoxes)}><Boxes size={15}/> مواضع الأجسام</button>}
        </div>
        <div className="cam-right">
         {camera?<><button className="btn small secondary" onClick={stopCamera}>إيقاف</button><button className="btn small primary" onClick={capture}><ScanLine size={16}/> التقاط</button></>
          :<>{preview&&<button className="btn small secondary" onClick={()=>{file.current=null;setPreview('');setResult(null);startCamera()}}><Camera size={16}/> إعادة التصوير</button>}
            <button className="btn small secondary" onClick={()=>input.current.click()}><Upload size={16}/> رفع صورة</button></>}
        </div>
       </div>
       <input className="sr-only" aria-label="اختيار ملف صورة" type="file" accept="image/jpeg,image/png,image/webp" ref={input} onChange={e=>{selectImage(e.target.files?.[0]);e.target.value=''}}/>
      </section>

      <section className="panel mode-panel" aria-labelledby="how-help">
       <div className="panel-title"><div><Sparkles size={18}/><h2 id="how-help">كيف أساعدك؟</h2></div></div>
       <div className="tools" role="group" aria-label="نوع المساعدة">
        {MODES.map(({id,icon:Icon,title,desc})=>
         <button key={id} className={'tool '+(mode===id?'selected':'')} aria-pressed={mode===id} onClick={()=>{setMode(id);if(id==='find')setQuestion(q=>q||DEFAULTS.find)}}>
          <span className={'tool-icon '+id}><Icon size={20}/></span>
          <span><strong>{title}</strong><small>{desc}</small></span>
          <span className="radio">{mode===id&&<Check size={11}/>}</span>
         </button>)}
       </div>
       <div className="engine-note">
        <span className="pulse-dot"/>
        <p>{caps?.vision.configured?'مزود فهم الصور مُعد':'فهم المشاهد يحتاج مزود صور'}
         <small>{caps?.ocr.ready?'القراءة جاهزة':'القراءة تحتاج حزم اللغة'} · {caps?.detector.ready?'اكتشاف الأجسام جاهز':'النموذج غير مثبت'}</small></p>
       </div>
      </section>

      <section className="panel ask-panel">
       <form onSubmit={analyze}>
        <div className="ask-label"><MessageCircle size={17}/><label htmlFor="question">اسأل بصير عن الصورة</label><span>اكتب أو استخدم صوتك</span></div>
        <div className="question-row">
         <button type="button" className={'mic-btn '+(listening?'listening':'')} onClick={voiceCommand} aria-label={listening?'إيقاف الإملاء':'إملاء السؤال صوتيًا'} aria-pressed={listening}>{listening?<MicOff size={21}/>:<Mic size={21}/>}</button>
         <input id="question" placeholder="مثلًا: أين الكوب؟ أو اقرأ لي هذه الورقة…" value={question} maxLength={2000} onChange={e=>setQuestion(e.target.value)}/>
         <button className="btn primary analyze-btn" disabled={busy||!ready||!online} type="submit">{busy?<LoaderCircle className="spin" size={17}/>:<Sparkles size={17}/>} {busy?'أحلّل الصورة…':'تحليل الصورة'}{!busy&&<ArrowUpLeft size={16}/>}</button>
        </div>
        {busy&&<button className="text-btn" type="button" onClick={()=>abort.current?.abort()}>إلغاء انتظار النتيجة</button>}
        <div className="ask-footer"><span>مواضع الأشياء نسبية داخل الصورة، وليست مسافات حقيقية.</span><span>JPEG · PNG · WEBP / حتى 8MB</span></div>
       </form>
      </section>

      <section className="panel result-panel" aria-label="نتيجة المساعدة">
       <div className="panel-title">
        <div><span className="result-icon"><Sparkles size={17}/></span><h2>بصير معك</h2></div>
        {result&&<div className="result-actions">
         <button className="icon-btn" onClick={()=>speaking?stopSpeech():speak(result.answer)} aria-label={speaking?'إيقاف القراءة':'قراءة النتيجة'}>{speaking?<VolumeX size={18}/>:<Volume2 size={18}/>}</button>
         <button className="icon-btn" onClick={copyResult} aria-label="نسخ الإجابة"><Copy size={17}/></button>
         <button className="icon-btn" onClick={shareResult} aria-label="مشاركة الإجابة"><Share2 size={17}/></button>
        </div>}
       </div>
       {result?<div ref={resultRef} tabIndex="-1" className="result-content">
        <span className={'result-status '+result.status}>{result.status==='ok'?'اكتمل التحليل':result.status==='partial'?'نتيجة جزئية — راجع التنبيهات':'التحليل غير متاح'}</span>
        <p className="answer">{result.answer}</p>
        {result.warnings.map((w,i)=><p className="tool-warning" key={i}>{w.message}</p>)}
        {objects.length>0&&<ul className="detected-list">{objects.slice(0,12).map((o,i)=><li key={i}><span>{o.label_ar}</span><small>{o.position} · ثقة {Math.round(o.confidence*100)}%</small></li>)}</ul>}
        {result.tools?.ocr?.text&&result.generated&&<details><summary>النص المستخرج كما هو</summary><p className="answer">{result.tools.ocr.text}</p></details>}
        <small className="engine-tags">{result.engines.join(' · ')||'لم تنجح أي أداة'}</small>
       </div>:
       <div className="empty-result">
        <div className="sound-bars" aria-hidden="true">{[9,18,28,40,24,16,30,12].map((h,i)=><i key={i} style={{height:h}}/>)}</div>
        <h3>أنا هنا لأساعدك</h3>
        <p>{busy?'أقرأ التفاصيل الآن. قد يستغرق ذلك لحظات.':'ستظهر الإجابة هنا بعد تحليل الصورة.'}</p>
        <span>يمكنك الاستماع إلى النتيجة بصوت واضح</span>
       </div>}
      </section>
     </div>
     <div className="safety-note"><ShieldCheck size={17}/><p>بصير يساعدك على الفهم، ولا يضمن سلامتك. ليس بديلًا عن العصا البيضاء أو مرافق الحركة، ولا يُعتمد عليه لعبور الطريق أو اتخاذ قرار طبي.</p></div>
    </>}

    {page==='owner'&&<section className="panel owner-panel">
     <div className="owner-hero">
      <div className="owner-photo"><img src="/owner.jpg" alt="صورة المهندس خالد أحمد مسعد سلمان، مالك مشروع بصير AI"/></div>
      <div className="owner-copy">
       <div className="eyebrow"><span/> صاحب الرؤية</div>
       <h1>المهندس خالد أحمد مسعد سلمان</h1>
       <p className="owner-role">مالك مشروع بصير AI ومؤسسه</p>
       <p>بدأ بصير من سؤال بسيط: لماذا يبقى العالم أقل وضوحًا لمن لا يرى؟ صُمم هذا المشروع ليكون مساعدًا عربيًا يجعل فهم المحيط أسهل، باحترام كامل لخصوصية المستخدم وكرامته واستقلاليته.</p>
       <div className="owner-facts">
        <div><strong>الرؤية</strong><span>تقنية عربية في متناول كل يد</span></div>
        <div><strong>القيم</strong><span>الخصوصية · البساطة · الكرامة</span></div>
        <div><strong>الإصدار</strong><span>0.2.0 — نسخة هندسية</span></div>
       </div>
      </div>
     </div>
     <div className="copyright-card">
      <Copyright size={20}/>
      <div>
       <strong>حقوق الملكية الفكرية</strong>
       <p>Copyright © 2026 Khaled Ahmad Masad Salman. All rights reserved.</p>
       <p>حقوق بصير AI والاسم والهوية والتصميمات والأكواد الأصلية محفوظة لصاحبها المهندس خالد أحمد مسعد سلمان، وفق شروط الأدوات والخدمات المستخدمة والقوانين المعمول بها. لا تنسب حقوق المكتبات والنماذج الخارجية إلى المالك؛ راجع ملف THIRD_PARTY_LICENSES.md داخل الحزمة.</p>
      </div>
     </div>
     <p className="muted">بصير أداة مساعدة على الفهم، وليست جهازًا طبيًا ولا نظام ملاحة آمنًا. لا تستخدمها لعبور الطريق أو قراءة جرعات الدواء أو تحديد هوية الأشخاص.</p>
    </section>}

    {page==='settings'&&<section className="panel settings-panel">
     <h1>إعدادات تناسبك</h1>
     <p className="muted">تُحفظ إعداداتك في جلسة هذا المتصفح فقط، بلا حسابات ولا مزامنة.</p>
     <h2 className="section-head">المظهر</h2>
     <div className="theme-switch" role="group" aria-label="مظهر التطبيق">
      <button className={'theme-option '+(settings.theme==='dark'?'active':'')} aria-pressed={settings.theme==='dark'} onClick={()=>saveSetting('theme','dark')}><Moon size={17}/> داكن</button>
      <button className={'theme-option '+(settings.theme==='light'?'active':'')} aria-pressed={settings.theme==='light'} onClick={()=>saveSetting('theme','light')}><Sun size={17}/> فاتح</button>
     </div>
     <h2 className="section-head">الصوت والقراءة</h2>
     {[['auto_speak','قراءة الإجابات تلقائيًا','تعتمد الأصوات العربية على جهازك وتثبيت حزمة الصوت.'],['high_contrast','تباين مرتفع','ألوان أوضح وحدود أقوى تناسب ضعف البصر.'],['large_text','نصوص أكبر','تكبير النصوص في كل الواجهة.']].map(([key,label,desc])=>
      <label className="setting-row" key={key}><span><strong>{label}</strong><small>{desc}</small></span>
       <input type="checkbox" checked={!!settings[key]} onChange={e=>saveSetting(key,e.target.checked)}/></label>)}
     <label className="setting-row"><span><strong>سرعة القراءة</strong><small>{settings.rate} ×</small></span>
      <input aria-label="سرعة القراءة" type="range" min="0.5" max="2" step="0.1" value={settings.rate} onChange={e=>setSettings({...settings,rate:+e.target.value})} onPointerUp={e=>saveSetting('rate',+e.target.value)} onKeyUp={e=>saveSetting('rate',+e.target.value)}/></label>
     <label className="setting-row"><strong>لغة الصوت</strong>
      <select value={settings.language} onChange={e=>saveSetting('language',e.target.value)}><option value="ar-SA">العربية — السعودية</option><option value="ar-EG">العربية — مصر</option><option value="en-US">English — US</option></select></label>
     <h2 className="section-head">الخصوصية</h2>
     {[['save_history','الموافقة على حفظ النتائج النصية','يشمل الأسئلة والأجوبة لمدة 30 يومًا؛ قد تحتوي بيانات شخصية. لا تُحفظ الصور أبدًا. تعطيل الخيار يوقف الحفظ الجديد ولا يحذف السجل السابق.'],['cloud_consent','الموافقة على معالجة الصور سحابيًا','عند تفعيل مزود API تُرسل الصورة والسؤال ونتائج الأدوات وسياق نصي محدود إلى المزود الذي يضبطه مسؤول الخدمة.']].map(([key,label,desc])=>
      <label className="setting-row" key={key}><span><strong>{label}</strong><small>{desc}</small></span>
       <input type="checkbox" checked={!!settings[key]} onChange={e=>saveSetting(key,e.target.checked)}/></label>)}
     <div className="settings-actions">
      <button className="btn secondary" onClick={()=>speak('مرحبًا بك في بصير. أنا هنا لأساعدك على فهم ما حولك.')}><Volume2 size={16}/> تجربة الصوت</button>
      <button className="btn danger" onClick={forget}><Trash2 size={16}/> حذف جميع بيانات الجلسة</button>
     </div>
     <details><summary>حالة المحركات التقنية</summary><pre dir="ltr">{JSON.stringify(caps,null,2)}</pre></details>
    </section>}

    {page==='history'&&<section className="panel history-panel">
     <div className="panel-title"><h1>سجل المساعدة</h1><button className="btn danger" onClick={clearHistory}><Trash2 size={16}/> حذف السجل</button></div>
     <p className="muted">نتائج هذا المتصفح فقط · احتفاظ 30 يومًا · لا تُحفظ الصور</p>
     {!history.length?<div className="empty-result"><History size={38}/><h2>لا توجد نتائج محفوظة</h2><p>حفظ النتائج اختياري من الإعدادات.</p></div>:
      history.map(r=><article className="history-item" key={r.id}>
       <small>{new Date(r.created*1000).toLocaleString('ar')}</small>
       <h2>{r.question}</h2><p className="answer">{r.answer}</p>
       <button className="btn secondary" onClick={()=>speak(r.answer)}><Volume2 size={16}/> استمع</button>
      </article>)}
    </section>}

    {page==='help'&&<section className="panel help-panel">
     <div className="eyebrow">خطوات بسيطة، عالم أوضح</div>
     <h1>استخدم بصير بسهولة</h1>
     {[['١','أضف صورة','شغّل الكاميرا ثم اضغط التقاط، أو ارفع صورة من جهازك. امنح إذن الكاميرا عند الطلب فقط.'],
       ['٢','اختر المساعدة','«اقرأ لي» للنصوص، «أين الشيء؟» لتحديد موضع كوب أو كرسي، و«ماذا أمامي؟» للأجسام، و«صف المشهد» يتطلب مزود فهم صور مُعدًا.'],
       ['٣','اسأل واستمع','اكتب سؤالك أو أمْله صوتيًا ثم اضغط تحليل الصورة. استخدم زر السماعة لسماع الإجابة، وزر النسخ أو المشاركة لحفظها.'],
       ['٤','وضع مستقل','القراءة المستمرة تنطق ما أمامك كل 9 ثوانٍ حتى توقفها. قرّب الجهاز وثبّته أفقيًا للحصول على أفضل قراءة.'],
       ['٥','احمِ خصوصيتك','الصور لا تُحفظ. حفظ السجل وإرسال الصور لمزود سحابي يحتاجان موافقتك من الإعدادات.']].map(([n,t,d])=>
      <article className="help-step" key={n}><b>{n}</b><div><h2>{t}</h2><p>{d}</p></div></article>)}
     <div className="help-note">
      <p>لتثبيت التطبيق على هاتفك: افتح الموقع في Chrome ثم قائمة المتصفح ← «إضافة إلى الشاشة الرئيسية». على iPhone من Safari: زر المشاركة ← «إضافة إلى الشاشة الرئيسية». الكاميرا والميكروفون يحتاجان HTTPS.</p>
      <p>لا يحدد التطبيق هوية الأشخاص، ولا يتحقق من أصالة المنتجات، ولا يقيس مسافات حقيقية، ولا يضمن سلامة الطريق.</p>
     </div>
     <p><a href="/privacy.html" target="_blank" rel="noreferrer">سياسة الخصوصية</a> · <a href="/terms.html" target="_blank" rel="noreferrer">شروط الاستخدام</a></p>
    </section>}

    <footer>
     <span className="foot-brand"><Eye size={14}/> بصير AI — صُنع ليكون التقنية أقرب للجميع</span>
     <span>© 2026 Khaled Ahmad Masad Salman · جميع الحقوق محفوظة</span>
    </footer>
   </main>
  </div>
 </div>;
}
createRoot(document.getElementById('root')).render(<App/>);
