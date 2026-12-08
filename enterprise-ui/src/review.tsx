import React, {useState} from "react";
import {createRoot} from "react-dom/client";
import Papa from "papaparse";

type Change = {clave:string; cambio:string; campo:string; anterior:string; actual:string};
function Review() {
    const [rows,setRows] = useState<Change[]>([]);
    const [filter,setFilter] = useState("");
    const [message,setMessage] = useState("");
    async function load(file?:File) {
        if (!file) return;
        if (file.size > 10_000_000) {setMessage("La vista previa admite archivos de hasta 10 MB.");return;}
        const parsed = Papa.parse<Change>(await file.text(),{header:true,skipEmptyLines:"greedy"});
        const fields = parsed.meta.fields ?? [];
        if (parsed.errors.length || !["clave","cambio","campo","anterior","actual"].every(x=>fields.includes(x))) {
            setMessage("Selecciona un CSV de diferencias exportado por el panel de empresa.");return;
        }
        setRows(parsed.data);setFilter("");setMessage(parsed.data.length+" diferencias cargadas.");
    }
    const visible = rows.filter(row=> !filter || row.cambio===filter);
    return <><h2>Revisar un resultado del servidor</h2>
        <label>CSV de diferencias<input type="file" accept=".csv" onChange={e=>void load(e.target.files?.[0])}/></label>
        <p role="status">{message}</p>
        {rows.length > 0 && <><label>Cambio<select value={filter} onChange={e=>setFilter(e.target.value)}>
            <option value="">Todos</option>{[...new Set(rows.map(r=>r.cambio))].map(v=><option key={v}>{v}</option>)}
        </select></label><p>{visible.length} diferencias · Primeras 100 filas</p>
        <div className="scroll"><table><thead><tr>{["Clave","Cambio","Campo","Antes","Después"].map(v=><th key={v}>{v}</th>)}</tr></thead>
        <tbody>{visible.slice(0,100).map((r,i)=><tr key={i}>{[r.clave,r.cambio,r.campo,r.anterior,r.actual].map((v,j)=><td key={j}>{v}</td>)}</tr>)}</tbody>
        </table></div></>}</>;
}
createRoot(document.getElementById("server-review")!).render(<Review/>);
