const ledgerForm = document.querySelector("#movement");
const ledgerStatus = document.querySelector("#movement-status");
const balances = document.querySelector("#balances");
const historyBody = document.querySelector("#movements");
const openLedger = indexedDB.open("stockpilot-ledger", 1);
let ledger;
openLedger.onupgradeneeded = () => {
  openLedger.result.createObjectStore("balances", {keyPath: "sku"});
  openLedger.result.createObjectStore("movements", {keyPath: "id", autoIncrement: true});
};
openLedger.onerror = () => ledgerStatus.textContent = "No se pudo abrir el almacén local.";
openLedger.onsuccess = () => {ledger = openLedger.result; ledgerForm.querySelector("button").disabled = false; showLedger();};
function cells(body, values) {
  const row = body.insertRow();
  for (const value of values) row.insertCell().textContent = value;
}
function showLedger() {
  const tx = ledger.transaction(["balances","movements"]);
  const stock = tx.objectStore("balances").getAll();
  stock.onsuccess = () => {balances.replaceChildren(); for (const item of stock.result) cells(balances,[item.sku,item.quantity]);};
  const latest = tx.objectStore("movements").openCursor(null,"prev");
  historyBody.replaceChildren();
  latest.onsuccess = () => {
    const cursor = latest.result;
    if (!cursor || historyBody.rows.length >= 50) return;
    const item = cursor.value;
    cells(historyBody,[new Date(item.at).toLocaleString("es"),item.sku,item.delta,item.after,item.reference]);
    cursor.continue();
  };
}
ledgerForm.onsubmit = event => {
  event.preventDefault();
  const values = new FormData(ledgerForm);
  const sku = values.get("sku").trim().toUpperCase();
  const units = Number(values.get("units"));
  if (!sku || !Number.isSafeInteger(units) || units <= 0) {ledgerStatus.textContent="Revisa el SKU y las unidades.";return;}
  const delta = values.get("kind") === "issue" ? -units : units;
  const reference = values.get("reference").trim();
  const tx = ledger.transaction(["balances","movements"],"readwrite");
  const stocks = tx.objectStore("balances");
  const get = stocks.get(sku);
  let reason = "No se pudo guardar el movimiento.";
  get.onsuccess = () => {
    const after = (get.result?.quantity || 0) + delta;
    if (after < 0 || !Number.isSafeInteger(after)) {reason="Saldo insuficiente o fuera de rango.";tx.abort();return;}
    stocks.put({sku,quantity:after});
    tx.objectStore("movements").add({sku,delta,after,reference,at:new Date().toISOString()});
  };
  tx.onabort = () => ledgerStatus.textContent = reason;
  tx.oncomplete = () => {ledgerStatus.textContent="Movimiento registrado.";ledgerForm.reset();showLedger();};
};
document.querySelector("#export-ledger").onclick=()=>{
  if(!ledger)return;
  const query=ledger.transaction("movements").objectStore("movements").getAll();
  query.onerror=()=>ledgerStatus.textContent="No se pudo leer el historial.";
  query.onsuccess=()=>{
    const fields=["sku","movimiento","saldo","fecha","referencia"];
    const safe=s=>'"'+String(s).replace(/^[=+@\t\r-]/,m=>"'"+m).replaceAll('"','""')+'"';
    const rows=query.result.map(r=>[safe(r.sku),r.delta,r.after,safe(r.at),safe(r.reference)].join(","));
    const url=URL.createObjectURL(new Blob(["\uFEFF",fields.join(",")+"\r\n"+rows.join("\r\n")],{type:"text/csv;charset=utf-8"}));
    const a=document.createElement("a");a.href=url;a.download="stockpilot-movimientos.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
};