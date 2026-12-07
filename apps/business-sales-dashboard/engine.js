const mode=document.body.dataset.project;
const required=document.body.dataset.columns.split(",").filter(Boolean);
const label=document.body.dataset.metric;
const results=document.querySelector("#results"), statusLine=document.querySelector("#status"), download=document.querySelector("#download");
let output=[];
function parseCSV(text){
  text=text.replace(/^\uFEFF/,"");
  const rows=[];let row=[],field="",quoted=false,closed=false;
  function endRow(){row.push(field);if(row.length>1||field!=="")rows.push(row);row=[];field="";closed=false;}
  for(let i=0;i<text.length;i++){
    const c=text[i];
    if(quoted){if(c!=='"')field+=c;else if(text[i+1]==='"'){field+='"';i++;}else{quoted=false;closed=true;}continue;}
    if(c===","){row.push(field);field="";closed=false;}
    else if(c==="\n"||c==="\r"){if(c==="\r"&&text[i+1]==="\n")i++;endRow();}
    else if(c==='"'&&!field&&!closed)quoted=true;
    else if(closed||c==='"')throw Error("Comillas inválidas en el CSV.");
    else field+=c;
  }
  if(quoted)throw Error("Falta cerrar un campo entre comillas.");
  endRow();
  if(!rows.length)throw Error("El archivo está vacío.");
  const heads=rows[0].map(h=>h.trim());
  if(heads.some(h=>!h)||new Set(heads).size!==heads.length)throw Error("Revisa los encabezados vacíos o repetidos.");
  if(rows.some(r=>r.length!==heads.length))throw Error("Hay filas con diferente número de columnas.");
  return [heads,...rows.slice(1)];
}
async function run(files,other){
  if(!files.length)throw Error("Selecciona un archivo.");
  if(mode==="automation-toolkit"){
    const groups=new Map();
    for(const f of files){const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",await f.arrayBuffer())),x=>x.toString(16).padStart(2,"0")).join("");if(!groups.has(hash))groups.set(hash,[]);groups.get(hash).push(f.name);}
    return [["Archivo","SHA-256"],...Array.from(groups).flatMap(([hash,names])=>names.length>1?names.map(n=>[n,hash]):[])];
  }
  const [headers,...rows]=parseCSV(await files[0].text());
  if(mode==="python-office-tools"){
    if(!other)throw Error("Selecciona el segundo archivo.");
    const [nextHeaders,...nextRows]=parseCSV(await other.text());
    function index(list){
      const map=new Map();
      list.forEach((row,i)=>{
        const key=row[0].trim();
        if(!key || map.has(key)) throw Error("Clave vacía o duplicada en el registro "+(i+1)+": "+key);
        map.set(key,row);
      });
      return map;
    }
    const first=index(rows), second=index(nextRows);
    const columns=new Set([...headers.slice(1),...nextHeaders.slice(1)]);
    const report=[["Clave","Estado","Campo","Anterior","Actual"]];
    for(const key of new Set([...first.keys(),...second.keys()])){
      const left=first.get(key),right=second.get(key);
      if(!left||!right){report.push([key,left?"Solo en primero":"Solo en segundo","","",""]);continue;}
      let changed=false;
      for(const column of columns){
        const before=left[headers.indexOf(column)],after=right[nextHeaders.indexOf(column)];
        if(before!==after){report.push([key,"Modificado",column,before??"(sin columna)",after??"(sin columna)"]);changed=true;}
      }
      if(!changed)report.push([key,"Sin cambios","","",""]);
    }
    return report;
  }
  const seen=new Set(),report=[];
  if(mode==="csv-data-cleaner"||mode==="qa-lab"){
    rows.forEach((r,i)=>{const clean=r.map(v=>v.trim()),key=JSON.stringify(clean);
      if(mode==="csv-data-cleaner"){if(!seen.has(key))report.push(clean);}
      else{if(seen.has(key))report.push([i+1,"Fila duplicada"]);clean.forEach((v,j)=>{if(!v)report.push([i+1,"Campo vacío · "+headers[j]]);});}seen.add(key);});
    return [mode==="csv-data-cleaner"?headers:["Registro","Incidencia"],...report];
  }
  const indices=required.map(h=>headers.findIndex(x=>x.toLowerCase()===h));
  if(indices.includes(-1))throw Error("Encabezados requeridos: "+required.join(", "));
  const totals=new Map();
  rows.forEach((row,i)=>{const [key,...raw]=indices.map(j=>row[j].trim());
    const nums=raw.map(Number);
    if(!key||raw.some(v=>!v)||nums.some(n=>!Number.isFinite(n)))throw Error("Revisa el registro "+(i+1)+".");
    const [a,b]=nums;
    if(mode!=="stockpilot"&&nums.some(n=>n<0))throw Error("Se esperaba un valor positivo o cero en el registro "+(i+1)+".");
    const amount=mode==="business-sales-dashboard"?a*b:mode==="inventory-system"?b-a:a;
    const total=(totals.get(key)||0)+amount;
    if(!Number.isFinite(total))throw Error("Total fuera de rango.");totals.set(key,total);
  });
  return [[required[0],label],...Array.from(totals,([key,n])=>[key,Number(n.toFixed(4))])];
}
function render(){
  if(mode==="business-sales-dashboard"){
    const sales=output.slice(1).sort((a,b)=>b[1]-a[1]);
    document.querySelector("#sales-summary").hidden=!sales.length;
    const format=n=>new Intl.NumberFormat("es",{maximumFractionDigits:2}).format(n);
    document.querySelector("#sales-total").textContent="Ingresos totales: "+format(sales.reduce((sum,row)=>sum+row[1],0))+" · Productos: "+sales.length;
    document.querySelector("#top-products").replaceChildren(...sales.slice(0,5).map(([name,total])=>{const li=document.createElement("li");
      li.textContent=name+" · "+format(total);
      const bar=document.createElement("meter");
      bar.min=0; bar.max=sales[0][1]||1; bar.value=total;
      bar.setAttribute("aria-label","Ingresos de "+name);li.append(bar);return li;}));
  }
  results.replaceChildren();output.slice(0,101).forEach((row,i)=>{const tr=results.insertRow();for(const value of row){const cell=document.createElement(i?"td":"th");cell.textContent=value;tr.append(cell);}});
}
document.querySelector('input[name="source"]').form.onsubmit=async event=>{
  event.preventDefault();const form=event.currentTarget,button=form.querySelector("button");button.disabled=true;download.disabled=true;output=[];render();statusLine.textContent="Procesando…";
  try{output=await run(Array.from(form.elements.source.files),form.elements.other?.files[0]);render();download.disabled=false;statusLine.textContent=(output.length-1)+" resultados. Vista previa de hasta 100 filas.";}
  catch(error){statusLine.textContent=error.message;}finally{button.disabled=false;}
};
download.onclick=()=>{const quote=v=>'"'+String(v).replace(/^[=+@\t\r]/,s=>"'"+s).replace(/^-(?!\d+(?:\.\d+)?$)/,"'-").replaceAll('"','""')+'"';
const blob=new Blob(["\uFEFF",output.map(row=>row.map(quote).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=mode+"-resultado.csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);};
const historyPanel=document.createElement("section");historyPanel.id="history";
historyPanel.innerHTML='<h2>Informes guardados</h2><p>Guarda el resultado para volver a abrirlo en este navegador.</p><div class="actions"><button type="button" disabled>Guardar resultado</button><label>Informe<select></select></label><button type="button" disabled>Abrir informe</button></div><p role="status"></p>';
document.querySelector("main footer").before(historyPanel);
const [saveReport,openReport]=historyPanel.querySelectorAll("button");
const reportList=historyPanel.querySelector("select"), historyStatus=historyPanel.querySelector('[role="status"]');
const reportDB=indexedDB.open("project-reports-"+mode,1);
reportDB.onupgradeneeded=()=>reportDB.result.createObjectStore("reports",{keyPath:"id",autoIncrement:true});
function listReports(){
  reportList.replaceChildren();
  const query=reportDB.result.transaction("reports").objectStore("reports").openCursor(null,"prev");
  query.onsuccess=()=>{const cursor=query.result;if(cursor){const r=cursor.value;reportList.add(new Option(r.name+" · "+new Date(r.at).toLocaleString("es"),r.id));cursor.continue();}openReport.disabled=!reportList.length;};
}
reportDB.onsuccess=()=>{saveReport.disabled=download.disabled;listReports();};
reportDB.onerror=()=>historyStatus.textContent="Almacenamiento local no disponible.";
new MutationObserver(()=>{saveReport.disabled=download.disabled||reportDB.readyState!=="done"||!!reportDB.error;}).observe(download,{attributes:true,attributeFilter:["disabled"]});
saveReport.onclick=()=>{
  if(!output.length)return;
  const tx=reportDB.result.transaction("reports","readwrite");
  tx.objectStore("reports").add({name:document.querySelector('[name="source"]').files[0]?.name||"Informe",at:Date.now(),rows:output});
  tx.oncomplete=()=>{historyStatus.textContent="Informe guardado.";listReports();};
  tx.onabort=()=>historyStatus.textContent="No se pudo guardar. Puedes descargar el CSV.";
};
openReport.onclick=()=>{
  const get=reportDB.result.transaction("reports").objectStore("reports").get(Number(reportList.value));
  get.onsuccess=()=>{if(get.result){output=get.result.rows;render();download.disabled=false;statusLine.textContent=(output.length-1)+" resultados recuperados.";historyStatus.textContent="Informe abierto.";}};};