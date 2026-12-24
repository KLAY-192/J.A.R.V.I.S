import { useEffect, useRef, useState, type CSSProperties } from 'react';
import { Activity, Camera, Cpu, LockKeyhole, Mic, Send, Settings, Volume2, Wifi, X, Mail } from 'lucide-react';

const DEFAULT_API = (import.meta as ImportMeta & { env?: Record<string, string> }).env?.VITE_JARVIS_API_URL || (/Android/i.test(navigator.userAgent) ? '' : 'http://127.0.0.1:8000');
type Msg = { role: 'user' | 'jarvis'; text: string };
type SpeechRecognitionLike = { lang:string; interimResults:boolean; onresult:((event:any)=>void)|null; onerror:(()=>void)|null; onend:(()=>void)|null; start:()=>void; stop:()=>void };

export default function App() {
  const [lang, setLang] = useState<'ar'|'en'>('ar');
  const [apiBase, setApiBase] = useState(() => localStorage.getItem('jarvis-api-base') || DEFAULT_API);
  const [deviceToken, setDeviceToken] = useState(() => localStorage.getItem('jarvis-device-token') || '');
  const API = apiBase.replace(/\/+$/, '');
  const wsBase = API.replace(/^http:/, 'ws:').replace(/^https:/, 'wss:');
  const [online, setOnline] = useState(false);
  const [stats, setStats] = useState({cpu_percent:0,ram_percent:0,battery_percent:100});
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input,setInput]=useState(''); const [busy,setBusy]=useState(false); const [speaking,setSpeaking]=useState(false); const [listening,setListening]=useState(false);
  const recognitionRef=useRef<SpeechRecognitionLike|null>(null);
  const [camera,setCamera]=useState(false); const [gesture,setGesture]=useState('—'); const [fish,setFish]=useState(false);
  const [settings,setSettings]=useState(false); const [provider,setProvider]=useState('groq'); const [groq,setGroq]=useState(''); const [gemini,setGemini]=useState(''); const [googleOAuthId,setGoogleOAuthId]=useState(''); const [googleOAuthSecret,setGoogleOAuthSecret]=useState(''); const [fishUrl,setFishUrl]=useState('http://127.0.0.1:8080'); const [settingsError,setSettingsError]=useState('');
  const ar=lang==='ar';
  const apiFetch=(path:string,init:RequestInit={})=>{
    const headers=new Headers(init.headers);
    if(deviceToken) headers.set('Authorization',`Bearer ${deviceToken}`);
    return fetch(`${API}${path}`,{...init,headers});
  };
  useEffect(()=>{
    if(!API || deviceToken) return;
    fetch(`${API}/api/local-pair`).then(r=>{if(!r.ok)throw Error('not local');return r.json()})
      .then(d=>{if(typeof d.device_token==='string'&&d.device_token.length>=32){setDeviceToken(d.device_token);localStorage.setItem('jarvis-device-token',d.device_token)}})
      .catch(()=>{});
  },[API,deviceToken]);
  useEffect(()=>{if(!API){setOnline(false);return;}let ws:WebSocket|undefined; let timer:number; let stopped=false;
    const connect=()=>{ if(stopped)return; ws=new WebSocket(`${wsBase}/ws/telemetry`,deviceToken?['jarvis-auth',deviceToken]:['jarvis-auth']); ws.onopen=()=>setOnline(true); ws.onmessage=e=>{try{const d=JSON.parse(e.data);if(d.stats)setStats(d.stats);if(d.vision){setCamera(!!d.vision.active);if(d.vision.gesture)setGesture(d.vision.gesture)}}catch{}}; ws.onclose=()=>{setOnline(false);timer=window.setTimeout(connect,3000)}; ws.onerror=()=>ws?.close()}; connect();
    apiFetch('/api/status').then(r=>r.json()).then(d=>{setFish(!!d.fish_audio_online);setProvider(d.primary_provider||'groq')}).catch(()=>{});
    return()=>{stopped=true;clearTimeout(timer);ws?.close()};
  },[wsBase,deviceToken,API]);
  const say=async(text:string)=>{
    setSpeaking(true);
    try{
      const r=await apiFetch('/api/tts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text})});
      if(!r.ok)throw Error();
      const a=new Audio(URL.createObjectURL(await r.blob()));
      a.onended=()=>setSpeaking(false);a.onerror=()=>setSpeaking(false);await a.play();
    }catch{
      if('speechSynthesis' in window){
        const utterance=new SpeechSynthesisUtterance(text);
        utterance.lang=ar?'ar-SA':'en-US';
        utterance.onend=()=>setSpeaking(false);utterance.onerror=()=>setSpeaking(false);
        window.speechSynthesis.speak(utterance);
      }else setSpeaking(false);
    }
  };
  const toggleListening=()=>{
    if(listening){recognitionRef.current?.stop();return;}
    const speechWindow=window as unknown as {SpeechRecognition?:new()=>SpeechRecognitionLike;webkitSpeechRecognition?:new()=>SpeechRecognitionLike};
    const Recognition=speechWindow.SpeechRecognition||speechWindow.webkitSpeechRecognition;
    if(!Recognition){alert(ar?'الإملاء الصوتي غير مدعوم في إصدار WebView الحالي. استخدم لوحة المفاتيح الصوتية في الجوال.':'Speech recognition is not available in this WebView. Use your phone keyboard voice input.');return;}
    const recognition=new Recognition();
    recognition.lang=ar?'ar-SA':'en-US';recognition.interimResults=false;
    recognition.onresult=(event)=>{const transcript=event.results?.[0]?.[0]?.transcript;if(transcript)setInput(transcript)};
    recognition.onerror=()=>setListening(false);
    recognition.onend=()=>setListening(false);
    recognitionRef.current=recognition;
    try{recognition.start();setListening(true)}catch{setListening(false)}
  };
  const send=async()=>{const text=input.trim();if(!text||busy)return;setInput('');setMessages(m=>[...m,{role:'user',text}]);setBusy(true);try{const r=await apiFetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text})});const d=await r.json();const reply=d.reply||'تم.';setMessages(m=>[...m,{role:'jarvis',text:reply}]);setBusy(false);void say(reply)}catch{setMessages(m=>[...m,{role:'jarvis',text:ar?'تعذر الاتصال بالخادم. تحقق من اتصال JARVIS.':'JARVIS is unreachable. Check the local connection.'}])}finally{setBusy(false)}};
  const checkGmail=async()=>{
    if(busy)return;
    setBusy(true);
    try{
      const r=await apiFetch('/api/gmail/messages?max_results=8');
      const data=await r.json();
      if(!r.ok)throw Error(data.detail||'Gmail is not connected.');
      const summary=data.messages.length
        ? data.messages.map((m:{from:string;subject:string;date:string;snippet:string})=>`من: ${m.from}\nالموضوع: ${m.subject}\nالتاريخ: ${m.date}\n${m.snippet}`).join('\n\n')
        : (ar?'لا توجد رسائل حديثة خلال آخر 30 يوماً.':'No recent messages found in the last 30 days.');
      setMessages(m=>[...m,{role:'jarvis',text:summary}]);
    }catch(e){
      const message=e instanceof Error?e.message:(ar?'تعذر قراءة Gmail.':'Could not read Gmail.');
      setMessages(m=>[...m,{role:'jarvis',text:message}]);
    }finally{setBusy(false)}
  };
  const connectGmail=async()=>{
    try{
      const r=await apiFetch('/api/gmail/connect');
      const data=await r.json();
      if(!r.ok)throw Error(data.detail||'Could not start Gmail authorization.');
      alert(data.message);
    }catch(e){alert(e instanceof Error?e.message:(ar?'تعذر بدء ربط Gmail.':'Could not start Gmail authorization.'))}
  };
  const toggleCamera=async()=>{try{const r=await apiFetch(`/api/camera/toggle?enabled=${!camera}`,{method:'POST'});if(!r.ok)throw Error();setCamera(!camera)}catch{alert(ar?'تعذر تشغيل الكاميرا.':'Unable to change camera state.')}};
  const save=async()=>{setSettingsError('');if(!API){setSettingsError(ar?'أدخل عنوان خادم اللابتوب أولاً.':'Enter the laptop server URL first.');return;}localStorage.setItem('jarvis-api-base',apiBase.replace(/\/+$/, ''));localStorage.setItem('jarvis-device-token',deviceToken);try{const r=await apiFetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({groq_api_key:groq||null,gemini_api_key:gemini||null,google_oauth_client_id:googleOAuthId||null,google_oauth_client_secret:googleOAuthSecret||null,primary_provider:provider,fish_audio_url:fishUrl})});if(!r.ok){const d=await r.json();throw Error(d.detail||`HTTP ${r.status}`)}setGroq('');setGemini('');setSettings(false)}catch(e){setSettingsError(e instanceof Error?e.message:(ar?'تعذر حفظ الإعدادات.':'Could not save settings.'))}};
  return <div className="shell" dir={ar?'rtl':'ltr'}>
    <header className="titlebar"><div className="brand"><span className="brand-mark">J</span><span>J.A.R.V.I.S <small>BLUE EDITION</small></span><span className={`pill ${online?'on':''}`}><i/>{online?(ar?'متصل':'ONLINE'):(ar?'غير متصل':'OFFLINE')}</span></div><div className="controls"><button onClick={()=>setLang(ar?'en':'ar')}>{ar?'EN':'عربي'}</button><button onClick={()=>setSettings(true)} aria-label="Settings"><Settings size={17}/></button></div></header>
    <main className="layout"><aside className="panel telemetry"><div className="eyebrow"><Activity size={15}/> {ar?'مؤشرات النظام':'SYSTEM TELEMETRY'}</div><Metric label="CPU" value={stats.cpu_percent}/><Metric label="RAM" value={stats.ram_percent}/><div className="battery"><span>{ar?'البطارية':'BATTERY'}</span><b>{stats.battery_percent}%</b></div><div className="divider"/><div className="eyebrow">{ar?'الأجهزة والخصوصية':'DEVICES & PRIVACY'}</div><div className="device"><Camera size={16}/><span>{ar?'الكاميرا':'Camera'}</span><b className={camera?'live':''}>{camera?(ar?'نشطة':'LIVE'):(ar?'متوقفة':'OFF')}</b></div><div className="device"><Volume2 size={16}/><span>Fish Audio</span><b className={fish?'live':''}>{fish?(ar?'متصل':'READY'):(ar?'غير متصل':'OFFLINE')}</b></div><div className="device"><Wifi size={16}/><span>{ar?'مزود الذكاء':'AI PROVIDER'}</span><b>{provider.toUpperCase()}</b></div><div className="device"><LockKeyhole size={16}/><span>{ar?'حماية Windows':'Windows security'}</span><b className="live">{ar?'محلي':'LOCAL'}</b></div><div className="divider"/><div className="eyebrow"><Cpu size={15}/> {ar?'الرؤية والإيماءات':'VISION & GESTURES'}</div><div className="gesture">{gesture}</div><button className="button secondary" onClick={toggleCamera}><Camera size={15}/>{camera?(ar?'إيقاف الكاميرا':'Disable camera'):(ar?'تشغيل تتبع اليد':'Enable hand tracking')}</button><button className="button ghost" onClick={()=>apiFetch('/api/security/lock',{method:'POST'})}>{ar?'قفل Windows':'Lock Windows'}</button></aside>
      <section className="center"><div className="center-meta"><span><i className={online?'dot green':'dot'}/>{ar?'المساعد':'ASSISTANT'} · {online?(ar?'جاهز':'READY'):(ar?'بانتظار الخادم':'WAITING FOR CORE')}</span><span>{ar?'جلسة محلية':'LOCAL SESSION'}</span></div><div className={`core-wrap ${speaking?'active':''} ${busy?'thinking':''}`}><div className="orbit orbit-a"/><div className="orbit orbit-b"/><div className="core"><div className="core-inner"><span className="core-j">J</span><span className="core-name">J.A.R.V.I.S</span><span className="core-state">{speaking?(ar?'يتحدث':'SPEAKING'):busy?(ar?'يفكر في طلبك':'THINKING'):(ar?'جاهز لك':'READY FOR YOU')}</span></div></div></div><div className="wave">{Array.from({length:38},(_,i)=><i key={i} style={{'--h':`${8+Math.abs(Math.sin(i*.71))*30}px`} as CSSProperties}/>)}</div><p className="welcome">{ar?'كيف أستطيع مساعدتك؟':'How can I help you?'}</p><p className="hint">{ar?'اكتب طلبك وسأتولى الباقي':'Type a request and I’ll take it from there'}</p></section>
      <section className="panel chat"><div className="chat-head"><div><div className="eyebrow">{ar?'المحادثة':'CONVERSATION'}</div><span>{ar?'سجل هذه الجلسة':'This session'}</span></div><button className="button secondary" onClick={checkGmail} disabled={busy}><Mail size={14}/>{ar?'فحص البريد':'Check Gmail'}</button><span className="chat-count">{messages.length.toString().padStart(2,'0')}</span></div><div className="messages">{messages.length===0&&<div className="empty"><span>◈</span><p>{ar?'ستظهر محادثتك هنا':'Your conversation will appear here'}</p></div>}{messages.map((m,i)=><article className={`message ${m.role}`} key={i}><label>{m.role==='user'?(ar?'أنت':'YOU'):'J.A.R.V.I.S'}</label><p>{m.text}</p></article>)}{busy&&<div className="typing"><i/><i/><i/></div>}</div><div className="composer"><input value={input} onChange={e=>setInput(e.target.value)} onKeyDown={e=>e.key==='Enter'&&send()} placeholder={ar?'اكتب رسالة...':'Write a message...'} /><button aria-label="Voice input" onClick={toggleListening} className={listening?'active':''}><Mic size={17}/></button><button aria-label="Send" onClick={send} disabled={busy||!input.trim()}><Send size={17}/></button></div><div className="chat-note"><Mic size={13}/>{ar?'المحادثة النصية نشطة':'Text chat ready'}</div></section></main>
    {settings&&<div className="backdrop" onMouseDown={e=>e.target===e.currentTarget&&setSettings(false)}><div className="settings panel"><div className="settings-title"><div><div className="eyebrow"><Settings size={15}/>{ar?'الإعدادات':'SETTINGS'}</div><p>{ar?'الاتصال والمزودات':'Providers and connections'}</p></div><button className="close" onClick={()=>setSettings(false)} aria-label={ar?'إغلاق':'Close'}><X size={18}/></button></div><label className="field-label">{ar?'عنوان خادم JARVIS':'JARVIS server URL'}</label><input value={apiBase} onChange={e=>setApiBase(e.target.value)} placeholder="http://192.168.1.10:8000" inputMode="url"/><p className="privacy">{ar?'للأندرويد: أدخل عنوان IP لجهاز الكمبيوتر الذي يشغّل JARVIS والمنفذ 8000، وتأكد أن الجهازين على الشبكة نفسها.':'Android: enter the IP address of the computer running JARVIS on port 8000. Both devices must be on the same network.'}</p><button className="button secondary" onClick={()=>{localStorage.setItem('jarvis-api-base',apiBase.replace(/\/+$/, ''));setSettingsError('');void apiFetch('/api/status').then(r=>{if(!r.ok)throw Error();setOnline(true)}).catch(()=>{setOnline(false);setSettingsError(ar?'تعذر الاتصال بالخادم. تحقق من العنوان والشبكة.':'Could not connect. Check the URL and network.')})}}>{ar?'حفظ واختبار الاتصال':'Save & test connection'}</button><label className="field-label">{ar?'رمز اقتران اللابتوب':'Laptop pairing token'}</label><input type="text" autoComplete="off" value={deviceToken} onChange={e=>{setDeviceToken(e.target.value);localStorage.setItem('jarvis-device-token',e.target.value)}} placeholder={ar?'الصق رمز الاقتران هنا':'Paste pairing token here'}/><button className="button secondary" onClick={()=>navigator.clipboard.writeText(deviceToken)} disabled={!deviceToken}>{ar?'نسخ رمز الاقتران':'Copy pairing token'}</button><p className="privacy">{ar?'انسخ الرمز من جهاز Windows والصقه هنا. لا تشاركه مع أحد.':'Copy the pairing token from Windows and paste it here. Keep it private.'}</p><label className="field-label">{ar?'مزود الذكاء الاصطناعي':'AI PROVIDER'}</label><select value={provider} onChange={e=>setProvider(e.target.value)}><option value="groq">Groq</option><option value="gemini">Google Gemini</option></select><label className="field-label">Groq API key</label><input type="password" autoComplete="off" value={groq} onChange={e=>setGroq(e.target.value)} placeholder="gsk_…"/><label className="field-label">Gemini API key</label><input type="password" autoComplete="off" value={gemini} onChange={e=>setGemini(e.target.value)} placeholder="AIza…"/><div className="divider"/><label className="field-label">Google OAuth Client ID (Gmail)</label><input value={googleOAuthId} onChange={e=>setGoogleOAuthId(e.target.value)} placeholder="...apps.googleusercontent.com"/><label className="field-label">Google OAuth Client Secret</label><input type="password" autoComplete="off" value={googleOAuthSecret} onChange={e=>setGoogleOAuthSecret(e.target.value)} placeholder="GOCSPX-…"/><button className="button secondary" onClick={connectGmail}><Mail size={14}/>{ar?'ربط Gmail للقراءة فقط':'Connect Gmail (read only)'}</button><p className="privacy">{ar?'يتطلب OAuth Client من نوع Desktop App. لن يستطيع JARVIS إرسال الرسائل.':'Requires a Google OAuth Desktop App client. JARVIS can read messages but cannot send them.'}</p><label className="field-label">Fish Audio URL</label><input value={fishUrl} onChange={e=>setFishUrl(e.target.value)}/><p className="privacy">{ar?'تُحفظ المفاتيح في مخزن بيانات الاعتماد المحلي لـ Windows.':'Keys are stored in the local Windows credential store.'}</p>{settingsError&&<p className="settings-error">{settingsError}</p>}<button className="button primary" onClick={save}>{ar?'حفظ الإعدادات':'Save settings'}</button></div></div>}
  </div>
}
function Metric({label,value}:{label:string,value:number}){return <div className="metric"><div><span>{label}</span><b>{value}%</b></div><div className="track"><i style={{width:`${Math.max(0,Math.min(100,value))}%`}}/></div></div>}
