const $ = (selector) => document.querySelector(selector);
const state = {
  marketplace: [], installed: [], motorTimer: null, activeMotor: null,
  cameraStream: null, cameraBusy: false,
  motionTask: null, motionFrame: null, motionActive: false,
  motionBusy: false, motionLastSent: {}, motionLastSentAt: 0,
  motionLastPoseAt: 0, poseModule: null, handTask: null, faceTask: null,
  faceConnections: [], motionFrameCounter: 0,
  smoothedPose: null, smoothedHands: [], smoothedFace: null, smoothedDense: [], motionControlEnabled: false
};
const icons = {AI:"✧",Głos:"♫",Wizja:"◎",Robot:"⌘",Narzędzia:"⚙"};
const titles = {
  dashboard:"Pulpit", ai:"Rozmowa AI", voice:"Głos i języki",
  vision:"Kamera i wizja", memory:"Pamięć robota", emotions:"Emocje i mimika",
  behaviors:"Zachowania AI", marketplace:"Marketplace", manual:"Sterowanie ręczne",
  ide:"Programowanie", plugins:"Moje pluginy", about:"Informacje"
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
  if(name==="manual" || name==="emotions") loadRobotStatus();
  if(name==="marketplace") loadMarketplace();
  if(name==="ai") loadAIStatus();
  if(name==="voice") loadAIStatus();
  if(name==="memory") loadMemory();
  if(name==="behaviors") loadBehaviors();
  if(name==="ide") switchProgramTab("blocks");
}

function switchProgramTab(name) {
  const selected = name === "pybricks" ? "pybricks" : "blocks";
  document.querySelectorAll("[data-program-tab]").forEach(button => {
    const active = button.dataset.programTab === selected;
    button.classList.toggle("active", active);
    button.setAttribute("aria-selected", String(active));
    button.tabIndex = active ? 0 : -1;
  });
  $("#program-panel-blocks")?.classList.toggle("hidden", selected !== "blocks");
  $("#program-panel-pybricks")?.classList.toggle("hidden", selected !== "pybricks");
  if (selected === "blocks") {
    requestAnimationFrame(() => window.RobotBlocks?.resize());
    updatePythonPreview();
  } else {
    loadIDEStatus();
  }
}

document.querySelectorAll("[data-program-tab]").forEach(button => {
  button.addEventListener("keydown", event => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    const next = event.key === "ArrowRight" ? "pybricks" : "blocks";
    switchProgramTab(next);
    $("#tab-" + (next === "blocks" ? "blocks" : "pybricks"))?.focus();
  });
});

function updatePythonPreview() {
  const preview = $("#python-preview");
  if (!preview || !window.RobotBlocks) return;
  try {
    preview.textContent = window.RobotBlocks.toPython();
  } catch (error) {
    preview.textContent = "Nie można wygenerować kodu: " + error.message;
  }
}

async function loadIDEFrame() {
  const frame=$("#pybricks-ide");
  if(!frame || frame.dataset.loading==="true") return;
  frame.dataset.loading="true";
  $("#ide-load-state").textContent="Ładowanie…";
  $("#ide-loading").classList.remove("hidden");
  frame.src=frame.dataset.src || "/ide/";
}

async function loadIDEStatus() {
  const statusNode=$("#ide-status");
  if(!statusNode) return;
  try {
    const status=await api("/api/ide/status");
    if(status.available) {
      statusNode.textContent="Pybricks Code zbudowany lokalnie · upstream "+status.upstream_commit.slice(0,12);
      loadIDEFrame();
    } else {
      statusNode.textContent="Brak skompilowanego IDE. W katalogu projektu uruchom: python3 tools/build_pybricks_ide.py";
      $("#ide-load-state").textContent="Brak kompilacji";
      $("#ide-loading").textContent="Pybricks Code nie został zbudowany. Wykonaj instrukcję powyżej, a następnie odśwież IDE.";
    }
  } catch(error) {
    statusNode.textContent="Nie można sprawdzić stanu IDE: "+error.message;
    $("#ide-load-state").textContent="Błąd połączenia";
  }
}

$("#pybricks-ide")?.addEventListener("load",()=>{
  const frame=$("#pybricks-ide");
  if(frame.dataset.loading!=="true") return;
  $("#ide-loading").classList.add("hidden");
  $("#ide-load-state").textContent="Widok IDE załadowany";
});

$("#ide-reload")?.addEventListener("click",async()=>{
  try {
    const status=await api("/api/ide/status");
    if(!status.available) throw new Error("Najpierw zbuduj Pybricks Code.");
    const frame=$("#pybricks-ide");
    frame.dataset.loading="true";
    $("#ide-loading").classList.remove("hidden");
    $("#ide-loading").textContent="Ponowne ładowanie IDE…";
    $("#ide-load-state").textContent="Odświeżanie…";
    frame.src=(frame.dataset.src || "/ide/")+"?refresh="+Date.now();
  } catch(error) {
    toast(error.message);
  }
});

$("#ide-fullscreen")?.addEventListener("click",async()=>{
  const panel=$("#ide-frame-wrap");
  try {
    if(document.fullscreenElement) await document.exitFullscreen();
    else await panel.requestFullscreen();
  } catch(error) {
    toast("Nie można włączyć pełnego ekranu: "+error.message);
  }
});

async function loadRobotStatus() {
  try {
    const status=await api("/api/robot/status");
    const label=status.connected?"Połączono z hubem":"Robot niepołączony";
    if($("#robot-status")) $("#robot-status").textContent=label;
    if($("#emotion-robot-status")) $("#emotion-robot-status").textContent=label;
  } catch(error) {
    if($("#robot-status")) $("#robot-status").textContent=error.message;
    if($("#emotion-robot-status")) $("#emotion-robot-status").textContent=error.message;
  }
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
  const programTab=event.target.closest("[data-program-tab]");
  if(programTab) return switchProgramTab(programTab.dataset.programTab);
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
    if(event.target.closest("#emotion-connect")) {
      await post("/api/robot/connect");
      toast("Połączono z głównym hubem.");
      await loadRobotStatus(); return;
    }
    if(event.target.closest("#emotion-disconnect")) {
      await post("/api/robot/disconnect");
      toast("Rozłączono główny hub.");
      await loadRobotStatus(); return;
    }
    if(event.target.closest("#emotion-stop")) {
      await post("/api/robot/stop");
      toast("Wysłano awaryjny STOP.");
      await loadRobotStatus(); return;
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
      document.querySelectorAll(".emotion-tile").forEach(tile => {
        const active = tile === emotion;
        tile.classList.toggle("selected", active);
        tile.setAttribute("aria-pressed", String(active));
      });
      const label=emotion.dataset.label || emotion.textContent.trim();
      if($("#emotion-current")) $("#emotion-current").textContent="Wybrana emocja: "+label;
      toast("Wysłano emocję: "+label); return;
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
$("#camera-stop").addEventListener("click",async()=>{
  await stopMotionTracking(true,"Kamera została wyłączona.");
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
    const scale=Math.min(1,1280/video.videoWidth,720/video.videoHeight);
    canvas.width=Math.max(1,Math.round(video.videoWidth*scale));
    canvas.height=Math.max(1,Math.round(video.videoHeight*scale));
    const context=canvas.getContext("2d",{alpha:false});
    context.drawImage(video,0,0,canvas.width,canvas.height);
    let quality=0.82;
    let encoded=canvas.toDataURL("image/jpeg",quality).split(",")[1];
    const maxBase64Length=Math.ceil(5*1024*1024*4/3);
    for(let attempt=0;encoded.length>maxBase64Length&&attempt<5;attempt++) {
      canvas.width=Math.max(1,Math.round(canvas.width*0.8));
      canvas.height=Math.max(1,Math.round(canvas.height*0.8));
      quality=Math.max(0.5,quality-0.08);
      context.drawImage(video,0,0,canvas.width,canvas.height);
      encoded=canvas.toDataURL("image/jpeg",quality).split(",")[1];
    }
    if(encoded.length>maxBase64Length) throw new Error("Nie udało się zmniejszyć obrazu do limitu 5 MB.");
    $("#vision-result").textContent="Wysyłanie obrazu "+canvas.width+" × "+canvas.height+"…";
    const data=await post("/api/ai/vision",{image:encoded,prompt:$("#vision-prompt").value.trim()});
    $("#vision-result").textContent=data.result;
  } catch(error) { $("#vision-result").textContent=error.message; }
  finally { state.cameraBusy=false; }
});

async function loadPoseModel() {
  if(state.poseModule) return state.poseModule;
  const moduleUrl="https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/+esm";
  const vision=await import(moduleUrl);
  const fileset=await vision.FilesetResolver.forVisionTasks(
    "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm"
  );
  state.poseModule=await vision.PoseLandmarker.createFromOptions(fileset,{
    baseOptions:{
      modelAssetPath:"https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task"
    },
    runningMode:"VIDEO",
    numPoses:1,
    minPoseDetectionConfidence:Number($("#motion-confidence").value),
    minPosePresenceConfidence:Number($("#motion-confidence").value),
    minTrackingConfidence:Number($("#motion-confidence").value),
    outputSegmentationMasks:true
  });
  return state.poseModule;
}
async function loadHandModel() {
  if(state.handTask) return state.handTask;
  const moduleUrl="https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/+esm";
  const vision=await import(moduleUrl);
  const fileset=await vision.FilesetResolver.forVisionTasks(
    "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm"
  );
  state.handTask=await vision.HandLandmarker.createFromOptions(fileset,{
    baseOptions:{
      modelAssetPath:"https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
    },
    runningMode:"VIDEO",
    numHands:2,
    minHandDetectionConfidence:0.5,
    minHandPresenceConfidence:0.5,
    minTrackingConfidence:0.5
  });
  return state.handTask;
}
async function loadFaceModel() {
  if(state.faceTask) return state.faceTask;
  const moduleUrl="https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/+esm";
  const vision=await import(moduleUrl);
  const fileset=await vision.FilesetResolver.forVisionTasks(
    "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm"
  );
  state.faceConnections=vision.FaceLandmarker.FACE_LANDMARKS_TESSELATION || [];
  state.faceTask=await vision.FaceLandmarker.createFromOptions(fileset,{
    baseOptions:{
      modelAssetPath:"https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
    },
    runningMode:"VIDEO",
    numFaces:1,
    outputFaceBlendshapes:false,
    outputFacialTransformationMatrixes:false,
    minFaceDetectionConfidence:Number($("#motion-confidence").value),
    minFacePresenceConfidence:Number($("#motion-confidence").value),
    minTrackingConfidence:Number($("#motion-confidence").value)
  });
  return state.faceTask;
}
function smoothLandmarkSet(points, previous, alpha) {
  if(!points) return null;
  if(!previous||previous.length!==points.length) return points.map(point=>({...point}));
  return points.map((point,index)=>{
    const old=previous[index];
    return {
      ...point,
      x:old.x+(point.x-old.x)*alpha,
      y:old.y+(point.y-old.y)*alpha,
      z:(old.z??0)+((point.z??0)-(old.z??0))*alpha,
      visibility:point.visibility===undefined?old.visibility:
        (old.visibility??point.visibility)+((point.visibility??0)-(old.visibility??0))*alpha
    };
  });
}
function poseAngle(a,b,c) {
  const first=[a.x-b.x,a.y-b.y], second=[c.x-b.x,c.y-b.y];
  const lengthA=Math.hypot(first[0],first[1]), lengthB=Math.hypot(second[0],second[1]);
  if(!lengthA||!lengthB) return null;
  const cosine=Math.max(-1,Math.min(1,(first[0]*second[0]+first[1]*second[1])/(lengthA*lengthB)));
  return Math.acos(cosine)*180/Math.PI;
}
function mapPoseAngle(value,min,max,invert=false) {
  let ratio=Math.max(0,Math.min(1,value/180));
  if(invert) ratio=1-ratio;
  return Math.round(min+ratio*(max-min));
}
const POSE_CONNECTIONS = [
  [0,1],[1,2],[2,3],[3,7],[0,4],[4,5],[5,6],[6,8],
  [9,10],[11,12],[11,13],[13,15],[15,17],[15,19],[15,21],
  [17,19],[12,14],[14,16],[16,18],[16,20],[16,22],[18,20],
  [11,23],[12,24],[23,24],[23,25],[25,27],[27,29],[29,31],
  [27,31],[24,26],[26,28],[28,30],[30,32],[28,32]
];
const HAND_CONNECTIONS=[[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],[9,13],[13,14],[14,15],[15,16],[13,17],[17,18],[18,19],[19,20],[0,17]];
function sampleSilhouettePoints(mask,landmarks) {
  if(!mask||!landmarks||!mask.getAsFloat32Array) return [];
  const w=mask.width,h=mask.height,data=mask.getAsFloat32Array();
  if(!w||!h||!data||data.length<w*h) return [];
  const p=i=>landmarks[i],ok=v=>v&&(v.visibility??1)>=0.35;
  const mid=(a,b)=>({x:(a.x+b.x)/2,y:(a.y+b.y)/2});
  const sl=p(11),sr=p(12),hl=p(23),hr=p(24);
  if(![sl,sr,hl,hr].every(ok)) return [];
  const top=mid(sl,sr),bottom=mid(hl,hr),tw=Math.abs(sl.x-sr.x),out=[];
  const band=(cx,y,half,tag)=>{
    const row=Math.max(0,Math.min(h-1,Math.round(y*(h-1))));
    const x0=Math.max(0,Math.floor((cx-half)*(w-1))),x1=Math.min(w-1,Math.ceil((cx+half)*(w-1)));
    let first=-1,last=-1;
    for(let x=x0;x<=x1;x++){if(data[row*w+x]>=0.5){if(first<0)first=x;last=x;}}
    if(first<0||last<=first)return;
    out.push({x:first/(w-1),y:row/(h-1),visibility:1,region:tag});
    out.push({x:Math.round((first+last)/2)/(w-1),y:row/(h-1),visibility:1,region:tag});
    out.push({x:last/(w-1),y:row/(h-1),visibility:1,region:tag});
  };
  for(let i=1;i<=12;i++){const t=i/13,y=top.y+(bottom.y-top.y)*t,cx=top.x+(bottom.x-top.x)*t;band(cx,y,Math.max(tw*0.42,0.025),"klatka");}
  for(const [side,hi,ki,ai] of [["L",23,25,27],["P",24,26,28]]){
    const hip=p(hi),knee=p(ki),ankle=p(ai);if(![hip,knee,ankle].every(ok))continue;
    for(let i=1;i<=10;i++){const t=i/11,a=t<0.5?hip:knee,b=t<0.5?knee:ankle,u=t<0.5?t*2:(t-0.5)*2;band(a.x+(b.x-a.x)*u,a.y+(b.y-a.y)*u,Math.max(Math.abs(hl.x-hr.x)*0.1,0.012),"noga"+side);}
  }
  return out;
}
function drawPose(landmarks,hands=[],face=null,dense=[]) {
  const canvas=$("#pose-overlay"), video=$("#camera-preview");
  if(!canvas||!video.videoWidth) return;
  if(canvas.width!==video.videoWidth||canvas.height!==video.videoHeight) {
    canvas.width=video.videoWidth;
    canvas.height=video.videoHeight;
  }
  const ctx=canvas.getContext("2d");
  const dotsOnly=$("#motion-view-mode")?.value==="dots";
  ctx.clearRect(0,0,canvas.width,canvas.height);
  if(dotsOnly) {
    ctx.fillStyle="#000000";
    ctx.fillRect(0,0,canvas.width,canvas.height);
  }
  const visible=point=>(point?.visibility??1)>=0.5;
  const px=point=>point.x*canvas.width, py=point=>point.y*canvas.height;
  ctx.lineWidth=Math.max(2,canvas.width/420);
  ctx.lineCap="round";
  ctx.strokeStyle="#73d6ad";
  if(!dotsOnly) for(const [a,b] of POSE_CONNECTIONS) {
    if(!visible(landmarks[a])||!visible(landmarks[b])) continue;
    ctx.beginPath();
    ctx.moveTo(px(landmarks[a]),py(landmarks[a]));
    ctx.lineTo(px(landmarks[b]),py(landmarks[b]));
    ctx.stroke();
  }
  ctx.fillStyle="#8eb5ff";
  for(const point of landmarks) {
    if(!visible(point)) continue;
    ctx.beginPath();
    ctx.arc(px(point),py(point),Math.max(3,canvas.width/240),0,Math.PI*2);
    ctx.fill();
  }
  let bodyCount=landmarks.filter(visible).length;
  let handCount=0;
  ctx.lineWidth=Math.max(2,canvas.width/520);
  ctx.strokeStyle="#f2bd72";
  ctx.fillStyle="#ffd49a";
  for(const hand of hands) {
    if(!dotsOnly) for(const [a,b] of HAND_CONNECTIONS) {
      if(!hand[a]||!hand[b]) continue;
      ctx.beginPath();
      ctx.moveTo(px(hand[a]),py(hand[a]));
      ctx.lineTo(px(hand[b]),py(hand[b]));
      ctx.stroke();
    }
    for(const point of hand) {
      ctx.beginPath();
      ctx.arc(px(point),py(point),Math.max(2,canvas.width/360),0,Math.PI*2);
      ctx.fill();
    }
    handCount+=hand.length;
  }
  let faceCount=0;
  if(face?.length) {
    ctx.lineWidth=Math.max(1,canvas.width/1000);
    ctx.strokeStyle="rgba(115,190,255,0.38)";
    if(!dotsOnly) for(const edge of state.faceConnections) {
      const from=face[edge.start], to=face[edge.end];
      if(!from||!to) continue;
      ctx.beginPath();
      ctx.moveTo(px(from),py(from));
      ctx.lineTo(px(to),py(to));
      ctx.stroke();
    }
    ctx.fillStyle="#b9d8ff";
    const stride=face.length>300?2:1;
    for(let i=0;i<face.length;i+=stride) {
      const point=face[i];
      ctx.beginPath();
      ctx.arc(px(point),py(point),Math.max(1.2,canvas.width/900),0,Math.PI*2);
      ctx.fill();
    }
    faceCount=face.length;
  }
  ctx.fillStyle="#ff8d8d";
  for(const point of dense){ctx.beginPath();ctx.arc(px(point),py(point),Math.max(1.8,canvas.width/520),0,Math.PI*2);ctx.fill();}
  const status=$("#pose-detection-status");
  if(status) {
    status.textContent="CIAŁO "+bodyCount+"/33 · DODATKOWE "+dense.length+" · DŁONIE "+handCount+"/42 · TWARZ "+faceCount+"/478 PUNKTÓW";
    status.classList.add("detected");
  }
}
function updateJointReadout(landmarks) {
  const output=$("#motion-joints");
  if(!output) return;
  const confidence=Number($("#motion-confidence").value);
  const joints=[
    ["Bark L",23,11,13],["Łokieć L",11,13,15],
    ["Biodro L",11,23,25],["Kolano L",23,25,27],["Kostka L",25,27,31],
    ["Bark P",24,12,14],["Łokieć P",12,14,16],
    ["Biodro P",12,24,26],["Kolano P",24,26,28],["Kostka P",26,28,32]
  ];
  const values=joints.map(([name,a,b,c])=>{
    const points=[landmarks[a],landmarks[b],landmarks[c]];
    if(points.some(point=>!point||(point.visibility??1)<confidence)) return name+": —";
    const angle=poseAngle(points[0],points[1],points[2]);
    return name+": "+(angle===null?"—":Math.round(angle)+"°");
  });
  output.textContent=values.join("  ·  ");
}
function buildPoseCommands(landmarks) {
  const min=Number($("#motion-min-angle").value), max=Number($("#motion-max-angle").value);
  if(!Number.isFinite(min)||!Number.isFinite(max)||min < -90||max > 90||min>=max) {
    throw new Error("Zakres kątów musi być rosnący i mieścić się w -90..90.");
  }
  const commands=[];
  const sides=[
    {name:"lewe",channel:4,shoulder:11,elbow:13,wrist:15,hip:23},
    {name:"prawe",channel:3,shoulder:12,elbow:14,wrist:16,hip:24}
  ];
  for(const side of sides) {
    const points=[landmarks[side.shoulder],landmarks[side.elbow],landmarks[side.wrist],landmarks[side.hip]];
    const confidence=Number($("#motion-confidence").value);
    if(points.some(point=>(point.visibility??1)<confidence)) continue;
    const shoulderAngle=poseAngle(points[3],points[0],points[1]);
    const elbowAngle=poseAngle(points[0],points[1],points[2]);
    if(shoulderAngle===null||elbowAngle===null) continue;
    const invert=$(side.name==="lewe"?"#motion-invert-left":"#motion-invert-right").checked;
    commands.push(
      {target:side.channel,motor:0,angle:mapPoseAngle(shoulderAngle,min,max,invert)},
      {target:side.channel,motor:3,angle:mapPoseAngle(elbowAngle,min,max,invert)}
    );
  }
  return commands;
}
async function stopMotionTracking(sendStop=true,message="Motion Tracking zatrzymany.") {
  const wasActive=state.motionActive;
  const shouldStopRobot=wasActive&&sendStop&&state.motionControlEnabled;
  state.motionActive=false;
  state.motionControlEnabled=false;
  if(state.motionFrame!==null) cancelAnimationFrame(state.motionFrame);
  state.motionFrame=null;
  if(state.motionTask) {
    try { state.motionTask.close(); } catch {}
    try { state.handTask?.close(); } catch {}
    try { state.faceTask?.close(); } catch {}
    state.motionTask=null;
    state.handTask=null;
    state.faceTask=null;
    state.smoothedPose=null;
    state.smoothedHands=[];
    state.smoothedFace=null;
    state.smoothedDense=[];
    state.faceConnections=[];
    state.poseModule=null;
  }
  const canvas=$("#pose-overlay");
  if(canvas) canvas.getContext("2d")?.clearRect(0,0,canvas.width,canvas.height);
  $("#motion-start").disabled=false;
  $("#motion-stop").disabled=true;
  $("#motion-status").textContent=message;
  if(shouldStopRobot) {
    try { await post("/api/robot/stop",{}); }
    catch(error) { $("#motion-status").textContent+=" STOP: "+error.message; }
  }
}
async function motionTrackingFrame() {
  if(!state.motionActive||!state.motionTask) return;
  state.motionFrame=requestAnimationFrame(motionTrackingFrame);
  const video=$("#camera-preview");
  if(video.readyState<2||video.currentTime===state.motionLastVideoTime) return;
  state.motionLastVideoTime=video.currentTime;
  let result;
  try { result=state.motionTask.detectForVideo(video,performance.now()); }
  catch(error) {
    await stopMotionTracking(true,"Błąd detekcji pozy: "+error.message);
    return;
  }
  const landmarks=result.landmarks?.[0];
  if(!landmarks) {
    state.smoothedPose=null;
    state.smoothedHands=[];
    state.smoothedFace=null;
    state.smoothedDense=[];
    const overlay=$("#pose-overlay");
    if(overlay) overlay.getContext("2d")?.clearRect(0,0,overlay.width,overlay.height);
    const jointOutput=$("#motion-joints");
    if(jointOutput) jointOutput.textContent="Nie wykryto sylwetki — brak wiarygodnych kątów stawów.";
    const poseStatus=$("#pose-detection-status");
    if(poseStatus) {
      poseStatus.textContent="SZUKAM SYLWETKI…";
      poseStatus.classList.remove("detected");
    }
    if(Date.now()-state.motionLastPoseAt>1000) {
      const message=state.motionControlEnabled
        ?"Nie wykryto sylwetki przez ponad sekundę. Silniki zatrzymane."
        :"Nie wykryto sylwetki. Podgląd nadal szuka osoby.";
      if(state.motionControlEnabled) await stopMotionTracking(true,message);
      else $("#motion-status").textContent=message;
    } else {
      $("#motion-status").textContent="Szukam sylwetki…";
    }
    return;
  }
  state.motionLastPoseAt=Date.now();
  const alpha=Number($("#motion-smoothing").value);
  state.smoothedPose=smoothLandmarkSet(landmarks,state.smoothedPose,alpha);
  const densePoints=sampleSilhouettePoints(result.segmentationMasks?.[0]||null,state.smoothedPose);
  state.smoothedDense=smoothLandmarkSet(densePoints,state.smoothedDense,alpha)||[];
  let hands=[];
  try {
    const handResult=state.handTask?.detectForVideo(video,performance.now());
    hands=handResult?.landmarks||[];
  } catch(error) {
    $("#motion-status").textContent="Śledzenie dłoni chwilowo niedostępne: "+error.message;
  }
  state.smoothedHands=hands.map((hand,index)=>smoothLandmarkSet(hand,state.smoothedHands[index],alpha));
  state.motionFrameCounter+=1;
  if(state.faceTask && state.motionFrameCounter%2===0) {
    try {
      const faceResult=state.faceTask.detectForVideo(video,performance.now());
      const face=faceResult.faceLandmarks?.[0]||null;
      state.smoothedFace=face?smoothLandmarkSet(face,state.smoothedFace,alpha):null;
    } catch(error) {
      $("#motion-status").textContent="Śledzenie twarzy chwilowo niedostępne: "+error.message;
    }
  }
  drawPose(state.smoothedPose,state.smoothedHands,state.smoothedFace,state.smoothedDense);
  updateJointReadout(state.smoothedPose);
  if(!state.motionControlEnabled||state.motionBusy||Date.now()-state.motionLastSentAt<220) return;
  let commands;
  try { commands=buildPoseCommands(state.smoothedPose); }
  catch(error) {
    await stopMotionTracking(true,error.message);
    return;
  }
  commands=commands.filter(item=>{
    const key=item.target+":"+item.motor;
    return state.motionLastSent[key]===undefined||Math.abs(state.motionLastSent[key]-item.angle)>=3;
  });
  if(!commands.length) return;
  state.motionBusy=true;
  state.motionLastSentAt=Date.now();
  try {
    await post("/api/robot/motion/pose",{commands});
    for(const item of commands) state.motionLastSent[item.target+":"+item.motor]=item.angle;
    $("#motion-status").textContent="Sylwetka śledzona. Sterowanie barkami i łokciami aktywne.";
  } catch(error) {
    await stopMotionTracking(true,"Sterowanie przerwane: "+error.message);
  } finally { state.motionBusy=false; }
}
$("#motion-start").addEventListener("click",async()=>{
  if(state.motionActive) return;
  if(!state.cameraStream||$("#camera-preview").readyState<2) {
    toast("Najpierw włącz kamerę i poczekaj na obraz.");
    return;
  }
  const controlEnabled=$("#motion-enable-robot").checked;
  if(controlEnabled&&!$("#motion-consent").checked) {
    toast("Potwierdź zgodę na fizyczny ruch robota.");
    return;
  }
  const min=Number($("#motion-min-angle").value), max=Number($("#motion-max-angle").value);
  if(!Number.isFinite(min)||!Number.isFinite(max)||min < -90||max > 90||min>=max) {
    toast("Nieprawidłowy zakres kątów silników.");
    return;
  }
  $("#motion-start").disabled=true;
  $("#motion-status").textContent=controlEnabled
    ?"Sprawdzam połączenie z robotem…"
    :"Uruchamiam lokalny podgląd szkieletu — hub nie jest wymagany…";
  try {
    if(controlEnabled) {
      const robot=await api("/api/robot/status");
      if(!robot.connected) throw new Error("Aby sterować silnikami, najpierw połącz robota z hubem w panelu Sterowanie ręczne.");
    }
    $("#motion-status").textContent="Ładowanie modelu pozy (wymaga internetu przy pierwszym uruchomieniu)…";
    state.motionTask=await loadPoseModel();
    await loadHandModel();
    await loadFaceModel();
    state.smoothedPose=null;
    state.smoothedHands=[];
    state.smoothedFace=null;
    state.motionFrameCounter=0;
    state.motionControlEnabled=controlEnabled;
    state.motionLastSent={};
    state.motionLastSentAt=0;
    state.motionLastPoseAt=Date.now();
    state.motionLastVideoTime=-1;
    state.motionActive=true;
    $("#motion-stop").disabled=false;
    $("#motion-status").textContent=controlEnabled
      ?"Model gotowy. Śledzę sylwetkę i steruję ramionami robota."
      :"Podgląd aktywny — szkielet jest rysowany lokalnie. Hub nie jest potrzebny.";
    state.motionFrame=requestAnimationFrame(motionTrackingFrame);
  } catch(error) {
    $("#motion-start").disabled=false;
    $("#motion-status").textContent="Nie udało się uruchomić śledzenia: "+error.message;
    toast(error.message);
    if(state.motionTask) { try { state.motionTask.close(); } catch {} state.motionTask=null; }
    if(state.handTask) { try { state.handTask.close(); } catch {} state.handTask=null; }
    if(state.faceTask) { try { state.faceTask.close(); } catch {} state.faceTask=null; }
    state.smoothedPose=null; state.smoothedHands=[]; state.smoothedFace=null; state.faceConnections=[]; state.poseModule=null;
  }
});
["motion-smoothing","motion-confidence"].forEach(id=>{
  const input=$("#"+id), output=input?.parentElement.querySelector("output");
  if(!input||!output) return;
  input.addEventListener("input",()=>output.value=Number(input.value).toFixed(2));
});
$("#motion-view-mode").addEventListener("change",event=>{
  $(".camera-stage")?.classList.toggle("dots-only",event.target.value==="dots");
});
$("#motion-stop").addEventListener("click",()=>stopMotionTracking(true));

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
$("#visual-run")?.addEventListener("click", async () => {
  try {
    const program=window.RobotBlocks?.toProgram()||JSON.parse($("#visual-program").value);
    const distance=Number($("#visual-distance").value);
    if(!Number.isFinite(distance)||distance<0||distance>500) throw new Error("Odległość testowa musi mieścić się w zakresie 0–500 cm.");
    const result=await post("/api/visual-programming/simulate",{program,distance_cm:distance});
    $("#visual-output").textContent=JSON.stringify(result.result,null,2);
    updatePythonPreview();
  } catch(error) {
    $("#visual-output").textContent="Błąd: "+error.message;
  }
});
$("#visual-reset")?.addEventListener("click",()=>{
  window.RobotBlocks?.reset();
  updatePythonPreview();
});
$("#python-generate")?.addEventListener("click",updatePythonPreview);
$("#python-copy")?.addEventListener("click",async()=>{
  try {
    const code=window.RobotBlocks.toPython();
    await navigator.clipboard.writeText(code);
    toast("Skopiowano kod Python.");
  } catch(error) { toast("Nie udało się skopiować kodu: "+error.message); }
});
$("#python-download")?.addEventListener("click",()=>{
  try {
    const code=window.RobotBlocks.toPython();
    const blob=new Blob([code],{type:"text/x-python;charset=utf-8"});
    const url=URL.createObjectURL(blob);
    const link=document.createElement("a");
    link.href=url; link.download="robot_studio_program.py"; link.click();
    URL.revokeObjectURL(url);
  } catch(error) { toast("Nie udało się wygenerować pliku: "+error.message); }
});
$("#gaze-control")?.addEventListener("input",event=>{
  if($("#gaze-value")) $("#gaze-value").textContent=event.target.value;
});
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
  if(state.activeMotor||state.motionActive) navigator.sendBeacon("/api/robot/stop",new Blob(["{}"],{type:"application/json"}));
});
refresh().catch(error=>{$("#connection").textContent="Brak połączenia";toast(error.message);});
