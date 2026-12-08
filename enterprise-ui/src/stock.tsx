import React, {useState} from "react";
import {createRoot} from "react-dom/client";

function BalanceSearch() {
    const [query,setQuery] = useState("");
    function filter(value:string) {
        setQuery(value);
        for (const row of document.querySelectorAll<HTMLTableRowElement>("#balances tr")) {
            row.hidden = !row.cells[0].textContent?.toLowerCase().includes(value.trim().toLowerCase());
        }
    }
    React.useEffect(()=>{
        const observer = new MutationObserver(()=>filter(query));
        const table = document.querySelector("#balances");
        if (table) observer.observe(table,{childList:true});
        return ()=>observer.disconnect();
    },[query]);
    return <label>Buscar existencias por SKU<input type="search" value={query} onChange={event=>filter(event.target.value)}/></label>;
}
createRoot(document.getElementById("balance-search")!).render(<BalanceSearch/>);
