"use strict";
(() => {
  const ids = ["pair","kit","approve"];
  let mode, candidate, working = false;
  const say = text => { el("status").textContent = text; };
  const validId = s => /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(s);
  const message = text => { throw new Error(text); };
  function clear() {
    if (candidate) candidate.keys.privateKey.fill(0);
    candidate = null;
    for (const id of ["pair-text","kit-data","account-token","vault-id"]) el(id).value = "";
    el("steps").hidden = true;
    for (const id of ids) el("open-"+id).disabled = false;
  }
  function open(which) {
    if (busy) return;
    clear();
    el("unlock").disabled = true;
    mode = which;
    for (const id of ids) el("open-"+id).disabled = true;
    el("steps").hidden = false;
    el("step-title").textContent = el("open-"+mode).textContent;
    el("pair-field").hidden = mode !== "approve";
    el("pair-text").readOnly = false;
    el("account-fields").hidden = mode === "approve";
    el("kit-field").hidden = mode !== "kit";
    el("device-action").textContent = {pair:"Request approval",kit:"Recover workspace",approve:"Approve matched device"}[mode];
    (mode === "approve" ? el("pair-text") : el("vault-id")).focus();
    say("");
  }
  for (const id of ids) el("open-"+id).onclick = () => open(id);
  el("device-cancel").onclick = () => {
    clear();
    el("unlock").disabled = Boolean(key);
    el("open-"+mode).focus();
    say("Setup closed. Pending requests expire after ten minutes.");
  };
  async function request(v, token, credential, path, payload) {
    const response = await fetch("/api/v1/vaults/"+v+path,{
      method:payload ? "POST":"GET", redirect:"error",
      headers:{Authorization:"Bearer "+token,"X-Device-Credential":credential,"Content-Type":"application/json"},
      body:payload ? JSON.stringify(payload):undefined
    });
    if (!response.ok) {
      const error = {401:"Sign in again and enter a fresh account token.",403:"Access denied. Check the kit or use a currently trusted device.",
        404:"Check the workspace and device ID.",409:"Request already handled or expired. Check on the replacement device.",
        410:"Pairing expired. Cancel and start a new request."};
      message(error[response.status] || "Request failed. Check the local service.");
    }
    return response.status === 204 ? null : response.json();
  }
  async function submit() {
    if (!window.sodium) message("Device library missing. Run npm ci in private-sync.");
    await sodium.ready;
    if (mode === "approve") {
      const [id, expected,...extra] = el("pair-text").value.trim().split(".");
      if (!validId(id) || !expected || extra.length) message("Paste the full pairing text from the other device.");
      const call = (path,body) => request(vault,accessToken,deviceCredential,path,body);
      const info = await call("/devices/"+id);
      if (info.public !== expected) message("Public keys differ. Compare the text again.");
      const wrapped = enc64(sodium.crypto_box_seal(sessionBytes,dec64(expected)));
      await call("/devices/"+id+"/approve",{public:expected,wrapped});
      clear(); el("open-approve").focus(); say("Device approved. Check approval on the replacement device."); return;
    }
    if (key || pending) message("Open a separate browser tab to replace a device. This Inbox stays open.");
    const v = el("vault-id").value.trim(), token = el("account-token").value.trim();
    if (!validId(v) || !token) message("Enter the workspace ID and account access token.");
    if (candidate && candidate.vault !== v) message("Cancel before switching workspaces.");
    candidate ||= {id:crypto.randomUUID(),vault:v,keys:sodium.crypto_box_keypair(),cred:enc64(crypto.getRandomValues(new Uint8Array(32)))};
    const c = candidate;
    const details = {device:c.id,public:enc64(c.keys.publicKey),credential:c.cred};
    const call = (path,body) => request(v,token,c.cred,path,body);
    let bytes;
    if (mode === "pair") {
      if (!c.sent) {
        await call("/devices",details); c.sent=true;
        el("pair-field").hidden=false; el("pair-text").readOnly=true;
        el("pair-text").value=c.id+"."+details.public;
        el("device-action").textContent="Check approval"; el("pair-text").focus();
        say("Pending. Compare pairing text on a trusted device."); return;
      }
      if ((await call("/approval-status")).state !== "approved") { say("Still pending. Ask your trusted device to approve."); return; }
      bytes=sodium.crypto_box_seal_open(dec64((await call("/key")).wrapped),c.keys.publicKey,c.keys.privateKey);
    } else {
      let kit, sk;
      try {
        kit=JSON.parse(el("kit-data").value); sk=dec64(kit.private);
        if (kit.vault!==v || sk.length!==32 || dec64(kit.credential).length!==32) throw Error();
      } catch { message("Paste the complete offline kit for this workspace."); }
      try {
        const result=await call("/recover",{recovery_credential:kit.credential});
        try { bytes=sodium.crypto_box_seal_open(dec64(result.wrapped),sodium.crypto_scalarmult_base(sk),sk); }
        catch { message("This kit cannot unlock the workspace. Check your saved copy."); }
        await call("/recover-device",{...details,wrapped:enc64(sodium.crypto_box_seal(bytes,c.keys.publicKey)),recovery_credential:kit.credential});
      } finally { sk.fill(0); }
    }
    vault=v; accessToken=token; deviceCredential=c.cred;
    key=await crypto.subtle.importKey("raw",bytes,"AES-GCM",false,["encrypt","decrypt"]);
    sessionBytes=bytes;
    try { await load(true, false); }
    catch (e) { key=null; sessionBytes.fill(0); sessionBytes=null; throw e; }
    clear(); el("open-approve").hidden=false; el("unlock").disabled=true;
    say("Replacement device unlocked. Inbox ready.");
  }
  el("device-action").onclick=async () => {
    if (working) return;
    working=true; el("device-action").setAttribute("aria-disabled","true"); el("device-cancel").disabled=true;
    try { await submit(); } catch(e) { say(e.message || "Unable to continue. Check the local service."); }
    finally { working=false; el("device-action").removeAttribute("aria-disabled"); el("device-cancel").disabled=false; }
  };
})();
