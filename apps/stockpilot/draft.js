// Store the unsent movement independently from accepted ledger entries.
const movementForm = document.getElementById("movement");
const draftStatus = document.getElementById("draft-status");
const fields = ["sku", "kind", "units", "reference"];
const openDraft = indexedDB.open("stockpilot-drafts", 1);
openDraft.onupgradeneeded = () => openDraft.result.createObjectStore("forms");
openDraft.onerror = () => { draftStatus.textContent = "El borrador local no está disponible."; };
openDraft.onsuccess = () => {
    const database = openDraft.result;
    const restore = database.transaction("forms").objectStore("forms").get("movement");
    restore.onsuccess = () => {
        if (!restore.result || movementForm.elements.sku.value || movementForm.elements.units.value) return;
        for (const field of fields) movementForm.elements[field].value = restore.result[field];
        draftStatus.textContent = "Borrador recuperado de este navegador.";
    };
    movementForm.addEventListener("input", () => {
        const values = Object.fromEntries(fields.map(name => [name, movementForm.elements[name].value]));
        const tx = database.transaction("forms", "readwrite");
        tx.objectStore("forms").put(values, "movement");
        tx.oncomplete = () => { draftStatus.textContent = "Borrador guardado en este navegador."; };
        tx.onabort = () => { draftStatus.textContent = "No se pudo guardar el borrador."; };
    });
    movementForm.addEventListener("reset", () => {
        const tx = database.transaction("forms", "readwrite");
        tx.objectStore("forms").delete("movement");
        tx.oncomplete = () => { draftStatus.textContent = ""; };
    });
};
