const $ = (selector) => document.querySelector(selector);
const state = { marketplace: [], installed: [], motorTimer: null, activeMotor: null };
const icons = {AI:"✧",Głos:"♫",Wizja:"◎",Robot:"⌘",Narzędzia:"⚙"};
function escapeHtml(value) { return String(value ?? "").replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char])); }
function toast(message) { const node=$("#toast"); node.textContent=message; node.classList.add("show"); setTimeout(()=>node.classList.remove("show"),2600); }
async function api(path, options={}) {
  const response=await fetch(path,{headers:{"Content-Type":"application/json"},...options});
  const data=await response.json();
  if(!response.ok || data.ok===false) throw new Error(data.error || "Wystąpił błąd.");
  return data;
}
function switchView(name) {
  document.querySelectorAll(".view").forEach(node=>node.classList.add("hidden"));
  $("#view-"+name).classList.remove("hidden");
  document.querySelectorAll(".nav").forEach(node=>node.classList.toggle("active",node.dataset.view===name));
  $("#page-title").textContent=({dashboard:"Pulpit",marketplace:"Marketplace",plugins:"Moje pluginy",manual:"Sterowanie ręczne",about:"Informacje"})[name];
  if(name==="plugins") loadInstalled();
  if(name==="manual") loadRobotStatus();
  if(name==="marketplace") loadMarketplace();
}

async function loadRobotStatus() {
  try {
    const status = await api("/api/robot/status");
    $("#robot-status").textContent = status.connected ? "Połączono z hubem" : "Robot niepołączony";
  } catch (error) {
    $("#robot-status").textContent = error.message;
  }
}
async function sendMotor(target, motor, speed) {
  await api("/api/robot/motor", {method:"POST", body:JSON.stringify({target, motor, speed})});
}
async function stopActiveMotor() {
  if (!state.activeMotor) return;
  clearInterval(state.motorTimer);
  state.motorTimer = null;
  const active = state.activeMotor;
  state.activeMotor = null;
  try { await sendMotor(active.target, active.motor, 0); } catch(error) { toast(error.message); }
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
  $("#installed-list").innerHTML=data.plugins.map(plugin=>`<article class="installed-item"><div class="plugin-icon">${icons[plugin.category]||"◇"}</div><div class="plugin-info"><h3>${escapeHtml(plugin.name)}</h3><p>${escapeHtml(plugin.description)}</p><span class="state ${plugin.enabled?"on":""}">${plugin.enabled?"● Włączony":"○ Wyłączony"} · ${plugin.permissions.length?"Wymaga: "+escapeHtml(plugin.permissions.join(", ")):"Bez dodatkowych uprawnień"}</span></div><button class="action ${plugin.enabled?"secondary":""}" data-toggle="${escapeHtml(plugin.id)}" data-enabled="${plugin.enabled}">${plugin.enabled?"Wyłącz":"Włącz"}</button><button class="action danger" data-remove="${escapeHtml(plugin.id)}">Usuń</button></article>`).join("") || '<div class="empty">Nie masz jeszcze zainstalowanych pluginów. Otwórz Marketplace, aby znaleźć rozszerzenia.</div>';
  $("#stat-installed").textContent=data.plugins.length;
  $("#stat-enabled").textContent=data.plugins.filter(item=>item.enabled).length;
}
async function refresh() {
  const [status]=await Promise.all([api("/api/status"),loadMarketplace(),loadInstalled()]);
  $("#connection").textContent="Połączono";
  $("#market-count").textContent=status.marketplace_count;
}
document.addEventListener("click",async event=>{
  const nav=event.target.closest("[data-view]");
  if(nav) return switchView(nav.dataset.view);
  const go=event.target.closest("[data-go]");
  if(go) return switchView(go.dataset.go);

  const githubInstall=event.target.closest("#github-install");
  if(githubInstall){
    try{
      const repository=$("#github-repo").value.trim();
      const ref=$("#github-ref").value.trim() || "main";
      const subdirectory=$("#github-path").value.trim();
      await api("/api/plugins/install-github",{method:"POST",body:JSON.stringify({repository,ref,subdirectory})});
      toast("Plugin pobrany z GitHuba i zainstalowany jako wyłączony.");
      await refresh();
    }catch(error){toast(error.message);}
    return;
  }
  if(event.target.closest("#robot-connect")){
    try{await api("/api/robot/connect",{method:"POST",body:"{}"});toast("Połączono z hubem.");await loadRobotStatus();}
    catch(error){toast(error.message);}
    return;
  }
  if(event.target.closest("#robot-stop")){
    if(state.motorTimer) clearInterval(state.motorTimer);
    state.motorTimer=null;
    state.activeMotor=null;
    try{await api("/api/robot/stop",{method:"POST",body:"{}"});toast("Wysłano STOP do wszystkich hubów.");}
    catch(error){toast(error.message);}
    return;
  }
  const install=event.target.closest("[data-install]");
  const toggle=event.target.closest("[data-toggle]");
  const remove=event.target.closest("[data-remove]");
  try {
    if(install){await api("/api/plugins/install",{method:"POST",body:JSON.stringify({id:install.dataset.install})});toast("Plugin został zainstalowany.");await refresh();if(!$("#view-plugins").classList.contains("hidden"))loadInstalled();}
    if(toggle){
      const plugin=state.installed.find(item=>item.id===toggle.dataset.toggle);
      if(toggle.dataset.enabled==="true") await api("/api/plugins/disable",{method:"POST",body:JSON.stringify({id:plugin.id})});
      else {
        const accepted=confirm("Plugin wymaga uprawnień: "+(plugin.permissions.join(", ")||"brak")+". Czy przyznać wszystkie wymagane uprawnienia?");
        if(!accepted)return;
        await api("/api/plugins/enable",{method:"POST",body:JSON.stringify({id:plugin.id,granted_permissions:plugin.permissions})});
      }
      toast("Zmieniono stan pluginu.");await loadInstalled();
    }
    if(remove){if(!confirm("Usunąć ten plugin z komputera?"))return;await api("/api/plugins/uninstall",{method:"POST",body:JSON.stringify({id:remove.dataset.remove})});toast("Plugin został usunięty.");await refresh();}
  } catch(error){toast(error.message);}
});
let searchTimer;
$("#search").addEventListener("input",()=>{clearTimeout(searchTimer);searchTimer=setTimeout(()=>loadMarketplace().catch(error=>toast(error.message)),180);});
$("#category").addEventListener("change",()=>loadMarketplace().catch(error=>toast(error.message)));
refresh().catch(error=>{ $("#connection").textContent="Brak połączenia";toast(error.message); });

$("#manual-speed").addEventListener("input", event => {
  $("#manual-speed-value").textContent = event.target.value;
});
document.addEventListener("pointerdown", async event => {
  const button = event.target.closest("[data-motor]");
  if (!button || state.activeMotor) return;
  const [target, motor] = button.dataset.motor.split(":").map(Number);
  const direction = Number(button.dataset.direction);
  const speed = Number($("#manual-speed").value) * direction;
  state.activeMotor = {target, motor, speed};
  button.setPointerCapture?.(event.pointerId);
  try {
    await sendMotor(target, motor, speed);
    if (!state.activeMotor) return;
    state.motorTimer = setInterval(() => {
      if (state.activeMotor) sendMotor(target, motor, speed).catch(error => {
        toast(error.message);
        stopActiveMotor();
      });
    }, 300);
  } catch(error) {
    state.activeMotor = null;
    toast(error.message);
  }
});
document.addEventListener("pointerup", stopActiveMotor);
document.addEventListener("pointercancel", stopActiveMotor);
window.addEventListener("blur", stopActiveMotor);
