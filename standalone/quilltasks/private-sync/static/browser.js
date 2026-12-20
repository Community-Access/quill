"use strict";
const el = id => document.getElementById(id);
const encoder = new TextEncoder();
const dec64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const enc64 = bytes => btoa(String.fromCharCode(...bytes));
let sessionBytes, key, vault, pending, accessToken, deviceCredential;
const credentials = () => ({Authorization:"Bearer "+accessToken,"X-Device-Credential":deviceCredential});
const aad = id => encoder.encode("quill-demo-v1/" + vault + "/" + id);
const url = () => "/api/v1/vaults/" + vault + "/events";

async function load(focusId, announce = true) {
  const rows = [];
  let after = 0;
  while (true) {
    const response = await fetch(url()+"?after="+after,{headers:credentials(),redirect:"error"});
    if (!response.ok) throw Error();
    const page = await response.json();
    rows.push(...page.events);
    if (!page.more) break;
    after = rows[rows.length-1].sequence;
  }
  const events = new Map();
  const superseded = new Set();
  for (const {id, blob} of rows) {
    const raw = dec64(blob);
    const plain = await crypto.subtle.decrypt({name:"AES-GCM", iv:raw.slice(0,12),
      additionalData:aad(id)}, key, raw.slice(12));
    const event = JSON.parse(new TextDecoder().decode(plain));
    events.set(id,event);
    event.parents.forEach(p => superseded.add(p));
  }
  const heads = [...events.keys()].filter(id => !superseded.has(id)).sort();
  const fragment = document.createDocumentFragment();
  let conflicts = false;
  for (const id of heads) {
    const row = events.get(id);
    const conflict = heads.some(other => other !== id && events.get(other).task === row.task);
    conflicts ||= conflict;
    const item = document.createElement("li");
    const label = document.createElement("label");
    label.textContent = (conflict ? "Conflicting version. " : "") +
      (row.done ? "Completed. " : "Open. ") + "Edit title: " + row.title;
    const input = document.createElement("input");
    input.maxLength = 500;
    input.id = "title-" + id;
    label.htmlFor = input.id;
    input.value = row.title;
    const save = document.createElement("button");
    save.textContent = "Save title";
    save.setAttribute("aria-label","Save title for " + row.title);
    save.onclick = () => run(async () => {
      if (pending) { el("status").textContent = "Retry pending save with Refresh tasks first."; return; }
      const title = input.value.trim();
      if (!title) { input.focus(); el("status").textContent = "Enter a task title."; return; }
      const eid = crypto.randomUUID();
      const iv = crypto.getRandomValues(new Uint8Array(12));
      const body = encoder.encode(JSON.stringify({...row,title,parents:[id]}));
      const data = new Uint8Array(await crypto.subtle.encrypt({name:"AES-GCM",iv,additionalData:aad(eid)},key,body));
      const bytes = new Uint8Array(12 + data.length);
      bytes.set(iv); bytes.set(data,12);
      pending = {id:eid,blob:enc64(bytes)};
      await retry();
    });
    item.append(label,input,save);
    fragment.append(item);
  }
  el("tasks").replaceChildren(fragment);
  el("workspace").hidden = false;
  if (announce) el("status").textContent = conflicts ? "Conflicting versions retained. Review both titles." :
    heads.length + " tasks. Up to date.";
  if (focusId) (el("title-"+focusId) || el("refresh")).focus();
}

async function retry() {
  const response = await fetch(url(),{method:"POST",redirect:"error",headers:{...credentials(),"Content-Type":"application/json"},
    body:JSON.stringify(pending)});
  if (!response.ok) throw Error();
  const id = pending.id;
  await load(id);
  pending = null;
}
let busy = false;
async function run(fn) {
  if (busy) return;
  busy = true;
  try { await fn(); }
  catch { el("status").textContent = pending ? "Save status unknown. Use Refresh tasks to retry before closing." :
    "Unable to unlock or sync. Check enrollment and connection."; }
  finally { busy = false; }
}
el("unlock").onclick = () => run(async () => {
  if (key) return;
  const [v, k] = el("code").value.trim().split(".");
  if (!/^[a-f0-9-]{36}$/.test(v)) throw Error();
  vault = v;
  accessToken=el("identity").value.trim();
  deviceCredential=el("device").value.trim();
  key = await crypto.subtle.importKey("raw",dec64(k),"AES-GCM",false,["encrypt","decrypt"]);
  try { await load(true); } catch (error) { key = null; throw error; }
  sessionBytes = dec64(k);
  el("open-approve").hidden = false;
  for (const id of ["code","identity","device"]) el(id).value = "";
  el("unlock").disabled = true;
});
el("refresh").onclick = () => run(() => pending ? retry() : load());
