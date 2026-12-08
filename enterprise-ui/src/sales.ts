import {createApp, defineComponent, h, nextTick, ref} from "vue";
import {init, use, type EChartsType} from "echarts/core";
import {BarChart} from "echarts/charts";
import {GridComponent, TooltipComponent} from "echarts/components";
import {CanvasRenderer} from "echarts/renderers";
import Papa from "papaparse";

use([BarChart, GridComponent, TooltipComponent, CanvasRenderer]);
type Sale = {date: string; branch: string; product: string; cents: number; currency: string};
const datePattern = /^\d{4}-\d{2}-\d{2}$/;
function parseSales(text: string): Sale[] {
    const parsed = Papa.parse<Record<string,string>>(text, {header:true, skipEmptyLines:"greedy"});
    if (parsed.errors.length || !parsed.data.length) throw Error("Revisa el formato del CSV.");
    return parsed.data.map((row, i) => {
        const price = row.precio?.trim() ?? "";
        const units = Number(row.cantidad);
        const [whole, fraction = ""] = price.split(".");
        const cents = (Number(whole) * 100 + Number(fraction.padEnd(2,"0"))) * units;
        const valid = datePattern.test(row.fecha) && Number.isFinite(Date.parse(row.fecha)) &&
            new Date(row.fecha).toISOString().slice(0,10) === row.fecha &&
            row.sucursal?.trim() && row.producto?.trim() && /^[A-Z]{3}$/.test(row.moneda) &&
            /^\d+(\.\d{1,2})?$/.test(price) && Number.isSafeInteger(units) && units > 0 &&
            Number.isSafeInteger(cents);
        if (!valid) throw Error("Revisa los campos de la fila " + (i + 2));
        return {date:row.fecha, branch:row.sucursal.trim(), product:row.producto.trim(), currency:row.moneda,cents};
    });
}
createApp(defineComponent({
    setup() {
        const sales = ref<Sale[]>([]), currency = ref(""), branch = ref(""), selected = ref("");
        const status = ref(""), plot = ref<HTMLElement>(), updated = ref("");
        let chart: EChartsType | undefined;
        const scoped = () => sales.value.filter(s => s.currency === currency.value && (!branch.value || s.branch === branch.value));
        async function draw() {
            await nextTick();
            if (!plot.value) return;
            const totals = new Map<string,number>();
            for (const sale of scoped()) totals.set(sale.product,(totals.get(sale.product) ?? 0) + sale.cents);
            const ordered = [...totals].sort((a,b) => b[1]-a[1]).slice(0,12);
            if (!chart) {
                chart = init(plot.value);
                chart.on("click", event => { selected.value = event.name; });
                new ResizeObserver(() => chart?.resize()).observe(plot.value);
            }
            chart.setOption({grid:{containLabel:true,left:8,right:24},tooltip:{renderMode:"richText"},
                xAxis:{type:"value"},yAxis:{type:"category",inverse:true,data:ordered.map(([name]) => name)},
                series:[{type:"bar",data:ordered.map(([,amount]) => amount/100),itemStyle:{color:"#295e83"}}]});
        }
        async function load(event: Event) {
            const file = (event.target as HTMLInputElement).files?.[0];
            if (!file) return;
            try {
                if (file.size > 10_000_000) throw Error("El límite para este análisis local es 10 MB.");
                const rows = parseSales(await file.text());
                sales.value = rows; currency.value = rows[0].currency; branch.value = ""; selected.value = "";
                updated.value = new Date().toLocaleString("es"); status.value = ""; await draw();
            } catch (error) {status.value = (error as Error).message;}
        }
        function select(label: string, value: string, values: string[], change: (v:string)=>void) {
            return h("label",[label,h("select",{value,onChange:(event:Event)=>{change((event.target as HTMLSelectElement).value);void draw();}},
                values.map(v=>h("option",{value:v},v || "Todas")))]);
        }
        return () => {
            const rows = scoped(), dates = rows.map(r=>r.date).sort();
            const detail = rows.filter(r => !selected.value || r.product === selected.value);
            return h("div",[
                h("h2","Ingresos por sucursal"),h("p","Carga fecha, sucursal, producto, cantidad, precio y moneda. Selecciona un producto para revisar sus ventas."),
                h("a",{href:"ventas-sucursales.csv",download:""},"Descargar CSV de ejemplo"),
                h("label",["Archivo de ventas",h("input",{type:"file",accept:".csv",onChange:load})]),
                h("p",{role:"status"},status.value),
                sales.value.length ? h("div",[
                    h("div",{class:"actions"},[
                        select("Moneda",currency.value,[...new Set(sales.value.map(s=>s.currency))],v=>{currency.value=v;branch.value="";selected.value="";}),
                        select("Sucursal",branch.value,["",...new Set(sales.value.filter(s=>s.currency===currency.value).map(s=>s.branch))],v=>{branch.value=v;selected.value="";})]),
                    h("p",dates[0]+" — "+dates.at(-1)+" · Actualizado "+updated.value),
                    h("strong","Ingresos: "+(rows.reduce((sum,r)=>sum+r.cents,0)/100).toLocaleString("es",{style:"currency",currency:currency.value})),
                    h("div",{ref:plot,style:"height:320px"}),select("Producto",selected.value,["",...new Set(rows.map(s=>s.product))],v=>selected.value=v),
                    h("p",detail.length+" ventas · Primeras 100 filas"),
                    h("div",{class:"scroll"},[h("table",[h("thead",[h("tr",["Fecha","Sucursal","Producto","Ingreso"].map(v=>h("th",v)))]),
                        h("tbody",detail.slice(0,100).map(r=>h("tr",[r.date,r.branch,r.product,(r.cents/100).toFixed(2)].map(v=>h("td",v)))))])])
                ]) : null
            ]);
        };
    }
})).mount("#branch-sales");
