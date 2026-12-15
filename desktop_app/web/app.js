const $ = (selector) => document.querySelector(selector);
const state = {
  marketplace: [], installed: [], motorTimer: null, activeMotor: null,
  cameraStream: null, cameraBusy: false
};
const icons = {AI:"✧",Głos:"♫",Wizja:"◎",Robot:"⌘",Narzędzia:"⚙"};
const titles = {
  dashboard:"Pulpit", ai:"Rozmowa AI", voice:"Głos i języki",
  vision:"Kamera i wizja", memory:"Pamięć robota", behaviors:"Zachowania AI", marketplace:"Marketplace",
  manual:"Sterowanie ręczne", plugins:"Moje pluginy", about:"Informacje"
};
function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, char =>
    ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
}
function toast(message) {
  const node=$("#toast");
  node.textContent=message;
  node.classList.add("show");
  setTimeout(()=>node.classList.remove("show"),3000);
}
async function api(path, options={}) {
  const response=await fetch(path,{headers:{"Content-Type":"application/json"},...options});
  let data;
  try { data=await response.json(); }
  catch { throw new Error("Serwer zwrócił nieprawidłową odpowiedź."); }
  if(!response.ok || data.ok===false) throw new Error(data.error || "Wystąpił błąd.");
  return data;
}
function post(path, payload={}) {
  return api(path,{method:"POST",body:JSON.stringify(payload)});
}
function switchView(name) {
  document.querySelectorAll(".view").forEach(node=>node.classList.add("hidden"));
  $("#view-"+name)?.classList.remove("hidden");
  document.querySelectorAll(".nav").forEach(node=>node.classList.toggle("active",node.dataset.view===name));
  $("#page-title").textContent=titles[name] || name;
  if(name==="plugins") loadInstalled();
  if(name==="manual") loadRobotStatus();
  if(name==="marketplace") loadMarketplace();
  if(name==="ai") loadAIStatus();
  if(name==="voice") loadAIStatus();
  if(name==="memory") loadMemory();
  if(name==="behaviors") loadBehaviors();
}
async function loadRobotStatus() {
  try {
    const status=await api("/api/robot/status");
    $("#robot-status").textContent=status.connected?"Połączono z hubem":"Robot niepołączony";
  } catch(error) { $("#robot-status").textContent=error.message; }
}
async function sendMotor(target,motor,speed) {
  return post("/api/robot/motor",{target,motor,speed});
}
async function stopActiveMotor() {
  if(!state.activeMotor) return;
  clearInterval(state.motorTimer);
  state.motorTimer=null;
  const active=state.activeMotor;
  state.activeMotor=null;
  try { await sendMotor(active.target,active.motor,0); }
  catch(error) { toast(error.message); }
}
function pluginCard(plugin) {
  const installed=plugin.installed;
  return `<article class="plugin-card"><div class="plugin-head"><div class="plugin-icon">${icons[plugin.category]||"◇"}</div><div><h3>${escapeHtml(plugin.name)}</h3><span class="category">${escapeHtml(plugin.category)} · v${escapeHtml(plugin.version)}</span></div></div><p>${escapeHtml(plugin.description)}</p><div class="plugin-meta"><span>${plugin.permissions.length?plugin.permissions.length+" uprawn.":"Bez uprawnień"}</span><button class="action ${installed?"secondary":""}" data-install="${escapeHtml(plugin.id)}" ${installed?"disabled":""}>${installed?"Zainstalowano":"Zainstaluj"}</button></div></article>`;
}
async function loadMarketplace() {
  const params=new URLSearchParams({q:$("#search").value,category:$("#category").value});
  const data=await api("/api/marketplace?"+params);
  state.marketplace=data.plugins;
  $("#marketplace-list").innerHTML=data.plugins.map(pluginCard).join("") || '<div class="empty">Nie znaleziono pluginów dla podanych kryteriów.</div>';
  $("#result-count").textContent=data.plugins.length+" wyników";
  $("#market-count").textContent=data.plugins.length;
  $("#stat-market").textContent=data.plugins.length;
  $("#featured").innerHTML=data.plugins.slice(0,3).map(pluginCard).join("");
}
async function loadInstalled() {
  const data=await api("/api/plugins");
  state.installed=data.plugins;
  $("#installed-list").innerHTML=data.plugins.map(plugin=>`<article class="installed-item plugin-runtime-card" data-plugin-card="${escapeHtml(plugin.id)}"><div class="plugin-icon">${icons[plugin.category]||"◇"}</div><div class="plugin-info"><h3>${escapeHtml(plugin.name)}</h3><p>${escapeHtml(plugin.description)}</p><span class="state ${plugin.enabled?"on":""}">${plugin.enabled?"● Włączony":"○ Wyłączony"} · ${plugin.permissions.length?"Uprawnienia: "+escapeHtml(plugin.permissions.join(", ")):"Bez dodatkowych uprawnień"}</span><p class="runtime-state">${plugin.execution_approved?"Kod: zatwierdzony do uruchamiania":"Kod: wymaga osobnego zatwierdzenia"}</p></div><div class="plugin-controls"><button class="action ${plugin.enabled?"secondary":""}" data-toggle="${escapeHtml(plugin.id)}">${plugin.enabled?"Wyłącz":"Włącz"}</button><button class="action ${plugin.execution_approved?"secondary":"warning"}" data-approve-exec="${escapeHtml(plugin.id)}" data-approved="${plugin.execution_approved}">${plugin.execution_approved?"Cofnij zgodę na kod":"Zaufaj i zezwól na kod"}</button><button class="action danger" data-remove="${escapeHtml(plugin.id)}">Usuń</button></div><div class="plugin-runner"><label>Akcja<input class="plugin-action" value="run" maxlength="80"></label><label>Dane wejściowe JSON<textarea class="plugin-payload" rows="2">{}</textarea></label><button class="action" data-run-plugin="${escapeHtml(plugin.id)}" ${(!plugin.enabled||!plugin.execution_approved)?"disabled":""}>Uruchom plugin</button><pre class="plugin-output" id="plugin-output-${escapeHtml(plugin.id)}">Wynik pojawi się tutaj.</pre></div></article>`).join("") || '<div class="empty">Brak zainstalowanych pluginów.</div>';
  $("#stat-installed").textContent=data.plugins.length;
  $("#stat-enabled").textContent=data.plugins.filter(item=>item.enabled).length;
}
async function loadAIStatus() {
  try {
    const status=await api("/api/ai/status");
    $("#ai-provider").value=status.active_provider;
    $("#ai-fallback").checked=status.fallback_enabled;
    $("#tts-provider").value=status.tts.provider;
    $("#tts-language").value=status.tts.language;
    $("#tts-enabled").checked=status.tts_enabled;
    const available=Object.entries(status.tts.available).filter(([,ok])=>ok).map(([name])=>name);
    $("#tts-status").textContent="Dostępne silniki: "+(available.join(", ")||"brak")+
      ". Lokalne języki: "+(status.tts.local_languages.join(", ")||"brak wykrytych");
  } catch(error) {
    if($("#tts-status")) $("#tts-status").textContent=error.message;
    toast(error.message);
  }
}
function addChatMessage(role,text) {
  const node=document.createElement("div");
  node.className="chat-message "+role;
  node.textContent=text;
  $("#chat-log").append(node);
  $("#chat-log").scrollTop=$("#chat-log").scrollHeight;
}
async function loadMemory() {
  try {
    const data=await api("/api/ai/memory");
    $("#memory-facts").innerHTML=data.facts.map(([category,content])=>
      `<article class="memory-item"><strong>${escapeHtml(category)}</strong><p>${escapeHtml(content)}</p></article>`).join("") || '<p class="muted">Brak zapisanych faktów.</p>';
    $("#memory-history").innerHTML=data.recent_messages.map(([role,content])=>
      `<article class="memory-item"><strong>${role==="user"?"Użytkownik":"Robot"}</strong><p>${escapeHtml(content)}</p></article>`).join("") || '<p class="muted">Brak historii.</p>';
  } catch(error) { toast(error.message); }
}
async function loadBehaviors() {
  try {
    const pair = await Promise.all([api("/api/personality"), api("/api/skills")]);
    $("#personality-profile").value = pair[0].profile;
    $("#proactive-enabled").checked = pair[0].proactive_enabled;
    $("#skill-list").innerHTML = pair[1].skills.map(skill => "<article class=\"memory-item\"><strong>" + escapeHtml(skill.name) + "</strong><p>" + escapeHtml(skill.description) + " · " + skill.steps.length + " kroków</p></article>").join("") || '<p class="muted">Brak zapisanych umiejętności.</p>';
  } catch(error) { toast(error.message); }
}
async function refresh() {
  const [status]=await Promise.all([api("/api/status"),loadMarketplace(),loadInstalled()]);
  $("#connection").textContent="Panel działa";
  $("#market-count").textContent=status.marketplace_count;
  $("#stat-market").textContent=status.marketplace_count;
}
document.addEventListener("click",async event=>{
  const nav=event.target.closest("[data-view]");
  if(nav) return switchView(nav.dataset.view);
  const go=event.target.closest("[data-go]");
  if(go) return switchView(go.dataset.go);
  try {
    if(event.target.closest("#github-install")) {
      const repository=$("#github-repo").value.trim();
      const ref=$("#github-ref").value.trim()||"main";
      const subdirectory=$("#github-path").value.trim();
      await post("/api/plugins/install-github",{repository,ref,subdirectory});
      toast("Plugin pobrany i zainstalowany jako wyłączony.");
      await refresh(); return;
    }
    if(event.target.closest("#robot-connect")) {
      await post("/api/robot/connect"); toast("Połączono z hubem."); await loadRobotStatus(); return;
    }
    if(event.target.closest("#robot-disconnect")) {
      await post("/api/robot/disconnect"); toast("Rozłączono hub."); await loadRobotStatus(); return;
    }
    if(event.target.closest("#robot-stop")) {
      clearInterval(state.motorTimer); state.motorTimer=null; state.activeMotor=null;
      await post("/api/robot/stop"); toast("Wysłano STOP."); return;
    }
    const emotion=event.target.closest("[data-emotion]");
    if(emotion) {
      await post("/api/robot/emotion",{emotion:emotion.dataset.emotion});
      toast("Wysłano emocję: "+emotion.dataset.emotion); return;
    }
    if(event.target.closest("#gaze-send")) {
      await post("/api/robot/gaze",{offset:Number($("#gaze-control").value)});
      toast("Zaktualizowano spojrzenie."); return;
    }
    const install=event.target.closest("[data-install]");
    const toggle=event.target.closest("[data-toggle]");
    const remove=event.target.closest("[data-remove]");
    const approve=event.target.closest("[data-approve-exec]");
    const runPlugin=event.target.closest("[data-run-plugin]");
    if(approve) {
      const approved=approve.dataset.approved!=="true";
      const warning="UWAGA: zatwierdzasz wykonywanie obcego kodu Pythona na swoim koncie systemowym. Osobny proces i limity czasu nie blokują dostępu do plików ani sieci. Uruchamiaj wyłącznie kod, któremu ufasz. Kontynuować?";
      if(approved&&!confirm(warning)) return;
      await post("/api/plugins/approve-execution",{id:approve.dataset.approveExec,approved});
      toast(approved?"Zezwolono na uruchamianie kodu pluginu.":"Cofnięto zgodę na uruchamianie kodu.");
      await loadInstalled(); return;
    }
    if(runPlugin) {
      const card=runPlugin.closest("[data-plugin-card]");
      let payload;
      try { payload=JSON.parse(card.querySelector(".plugin-payload").value||"{}"); }
      catch { throw new Error("Dane pluginu muszą być poprawnym JSON-em."); }
      const action=card.querySelector(".plugin-action").value.trim()||"run";
      const output=card.querySelector(".plugin-output");
      output.textContent="Plugin pracuje…";
      try {
        const result=await post("/api/plugins/run",{id:runPlugin.dataset.runPlugin,action,payload});
        output.textContent=JSON.stringify(result.result,null,2);
      } catch(error) { output.textContent="Błąd: "+error.message; throw error; }
      return;
    }
    if(install) {
      await post("/api/plugins/install",{id:install.dataset.install});
      toast("Plugin został zainstalowany."); await refresh(); return;
    }
    if(toggle) {
      const plugin=state.installed.find(item=>item.id===toggle.dataset.toggle);
      if(!plugin) return;
      if(plugin.enabled) await post("/api/plugins/disable",{id:plugin.id});
      else {
        const accepted=confirm("Plugin deklaruje uprawnienia: "+(plugin.permissions.join(", ")||"brak")+". Przyznać je?");
        if(!accepted) return;
        await post("/api/plugins/enable",{id:plugin.id,granted_permissions:plugin.permissions});
      }
      toast("Zmieniono stan pluginu."); await loadInstalled(); return;
    }
    if(remove) {
      if(!confirm("Usunąć plugin z komputera?")) return;
      await post("/api/plugins/uninstall",{id:remove.dataset.remove});
      toast("Plugin został usunięty."); await refresh(); return;
    }
  } catch(error) { toast(error.message); }
});
$("#chat-form").addEventListener("submit",async event=>{
  event.preventDefault();
  const message=$("#chat-input").value.trim();
  if(!message) return;
  $("#chat-input").value="";
  addChatMessage("user",message);
  try {
    const data=await post("/api/ai/chat",{message});
    addChatMessage("assistant",data.result.response||"Brak odpowiedzi.");
  } catch(error) { addChatMessage("system","Błąd: "+error.message); }
});
$("#ai-provider").addEventListener("change",async event=>{
  try { await post("/api/ai/provider",{name:event.target.value}); toast("Zmieniono providera AI."); }
  catch(error) { toast(error.message); await loadAIStatus(); }
});
$("#ai-fallback").addEventListener("change",async event=>{
  try { await post("/api/ai/fallback",{enabled:event.target.checked}); }
  catch(error) { toast(error.message); event.target.checked=!event.target.checked; }
});
$("#voice-listen").addEventListener("click",async()=>{
  const button=$("#voice-listen");
  button.disabled=true; button.textContent="Nasłuchiwanie…";
  $("#voice-result").textContent="Mów teraz do mikrofonu.";
  try {
    const data=await post("/api/ai/voice",{language:$("#mic-language").value.trim()||"auto",provider:$("#mic-provider").value});
    $("#voice-result").textContent=data.result.transcript ? "Rozpoznano: "+data.result.transcript : data.result.response;
    if(data.result.response) addChatMessage("assistant",data.result.response);
  } catch(error) { $("#voice-result").textContent=error.message; }
  finally { button.disabled=false; button.textContent="Nagraj i rozpoznaj"; }
});
$("#tts-stop").addEventListener("click",async()=>{
  try {
    const data=await post("/api/ai/tts/stop",{});
    $("#tts-status").textContent=data.result.stopped?"Przerwano odtwarzanie.":"Nie wykryto aktywnej syntezy.";
  } catch(error) { toast(error.message); }
});
$("#tts-save").addEventListener("click",async()=>{
  try {
    const data=await post("/api/ai/tts",{
      enabled:$("#tts-enabled").checked,
      provider:$("#tts-provider").value,
      language:$("#tts-language").value.trim()||"auto"
    });
    $("#tts-status").textContent="Zapisano. Aktywny silnik: "+data.result.status.provider;
    toast("Zapisano ustawienia TTS.");
  } catch(error) { toast(error.message); }
});
$("#camera-start").addEventListener("click",async()=>{
  try {
    if(!navigator.mediaDevices?.getUserMedia) throw new Error("Przeglądarka nie udostępnia API kamery.");
    state.cameraStream=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:1280},height:{ideal:720}},audio:false});
    $("#camera-preview").srcObject=state.cameraStream;
    $("#vision-result").textContent="Kamera aktywna. Podgląd pozostaje lokalny.";
  } catch(error) { toast("Nie można uruchomić kamery: "+error.message); }
});
$("#camera-stop").addEventListener("click",()=>{
  if(state.cameraStream) state.cameraStream.getTracks().forEach(track=>track.stop());
  state.cameraStream=null; $("#camera-preview").srcObject=null;
  $("#vision-result").textContent="Kamera jest wyłączona.";
});
$("#camera-analyze").addEventListener("click",async()=>{
  const video=$("#camera-preview");
  if(!state.cameraStream || !video.videoWidth) { toast("Najpierw włącz kamerę."); return; }
  if(state.cameraBusy) return;
  state.cameraBusy=true;
  $("#vision-result").textContent="Analizowanie obrazu przez Gemini…";
  try {
    const canvas=document.createElement("canvas");
    canvas.width=video.videoWidth; canvas.height=video.videoHeight;
    canvas.getContext("2d").drawImage(video,0,0);
    const image=canvas.toDataURL("image/jpeg",0.82).split(",")[1];
    const data=await post("/api/ai/vision",{image,prompt:$("#vision-prompt").value.trim()});
    $("#vision-result").textContent=data.result;
  } catch(error) { $("#vision-result").textContent=error.message; }
  finally { state.cameraBusy=false; }
});
$("#memory-form").addEventListener("submit",async event=>{
  event.preventDefault();
  const content=$("#memory-input").value.trim();
  if(!content) return;
  try {
    await post("/api/ai/memory",{content});
    $("#memory-input").value=""; toast("Zapisano fakt w lokalnej pamięci."); await loadMemory();
  } catch(error) { toast(error.message); }
});
$("#memory-reset").addEventListener("click",async()=>{
  if(!confirm("Wyczyścić historię rozmów? Zapisane fakty pozostaną.")) return;
  try { await post("/api/ai/reset"); toast("Wyczyszczono historię."); await loadMemory(); }
  catch(error) { toast(error.message); }
});
$("#personality-save").addEventListener("click", async () => { try { await post("/api/personality/profile", {profile:$("#personality-profile").value}); toast("Zapisano osobowość AI."); } catch(error) { toast(error.message); } });
$("#proactive-save").addEventListener("click", async () => { try { await post("/api/personality/proactive", {enabled:$("#proactive-enabled").checked}); toast("Zapisano ustawienie."); } catch(error) { toast(error.message); } });
$("#visual-run").addEventListener("click", async () => { try { const program=JSON.parse($("#visual-program").value); const result=await post("/api/visual-programming/simulate", {program,distance_cm:Number($("#visual-distance").value)}); $("#visual-output").textContent=JSON.stringify(result.result,null,2); } catch(error) { $("#visual-output").textContent="Błąd: "+error.message; } });
$("#skill-save").addEventListener("click", async () => { try { const steps=JSON.parse($("#skill-steps").value); await post("/api/skills/save", {name:$("#skill-name").value,description:$("#skill-description").value,steps}); toast("Zapisano demonstrację. Nie jest wykonywalna."); await loadBehaviors(); } catch(error) { toast(error.message); } });
let searchTimer;
$("#search").addEventListener("input",()=>{
  clearTimeout(searchTimer);
  searchTimer=setTimeout(()=>loadMarketplace().catch(error=>toast(error.message)),180);
});
$("#category").addEventListener("change",()=>loadMarketplace().catch(error=>toast(error.message)));
$("#manual-speed").addEventListener("input",event=>$("#manual-speed-value").textContent=event.target.value);
document.addEventListener("pointerdown",async event=>{
  const button=event.target.closest("[data-motor]");
  if(!button || state.activeMotor) return;
  const [target,motor]=button.dataset.motor.split(":").map(Number);
  const speed=Number($("#manual-speed").value)*Number(button.dataset.direction);
  state.activeMotor={target,motor,speed};
  try {
    await sendMotor(target,motor,speed);
    if(!state.activeMotor) return;
    state.motorTimer=setInterval(()=>{
      if(state.activeMotor) sendMotor(target,motor,speed).catch(error=>{toast(error.message);stopActiveMotor();});
    },300);
  } catch(error) { state.activeMotor=null; toast(error.message); }
});
document.addEventListener("pointerup",stopActiveMotor);
document.addEventListener("pointercancel",stopActiveMotor);
window.addEventListener("blur",stopActiveMotor);
window.addEventListener("beforeunload",()=>{
  if(state.cameraStream) state.cameraStream.getTracks().forEach(track=>track.stop());
  if(state.activeMotor) navigator.sendBeacon("/api/robot/stop",new Blob(["{}"],{type:"application/json"}));
});
refresh().catch(error=>{$("#connection").textContent="Brak połączenia";toast(error.message);});
