const $ = id => document.getElementById(id);
const control = $("lang"), toggle = $("toggle");
const scene = $("boxes");
let quantity = 14;
const spots = [];
for(let level=0;level<3;level++){
  for(let sum=0;sum<=4;sum++){
    for(let x=0;x<3;x++){
      const y=sum-x;
      if(y<0||y>2)continue;
      const el=document.createElementNS("http://www.w3.org/2000/svg","use");
      el.setAttribute("href","#box");
      el.setAttribute("x",270+(x-y)*62);
      el.setAttribute("y",147+sum*31-level*64);
      const order=level===0?sum*3+x:level===1?20+sum*3+x:40+sum*3+x;
      spots.push({el,order});
      scene.append(el);
    }
  }
}
spots.sort((a,b)=>a.order-b.order);
function render(){
  const es=document.documentElement.lang==="es";
  spots.forEach(({el},i)=>el.classList.toggle("show",i<quantity));
  $("minus").disabled=quantity===0;
  $("plus").disabled=quantity===spots.length;
  document.querySelector("output").textContent=quantity+" "+(es?"caja":"box")+(quantity===1?"":es?"s":"es");
}
$("minus").onclick=()=>{quantity--;render()};
$("plus").onclick=()=>{quantity++;render()};
function translate(lang){
  const es=lang==="es";
  document.documentElement.lang=lang;
  document.title="Jacobo Castillo · "+(es?"Software y datos":"Software & data");
  document.querySelectorAll("[data-es][data-en]").forEach(el=>el.textContent=el.dataset[lang]);
  control.textContent=es?"EN":"ES";
  control.setAttribute("aria-label",es?"Switch to English":"Cambiar a español");
  $("cv").href="cv/jacobo-castillo-"+lang+".pdf";
  toggle.setAttribute("aria-label",es?"Menú":"Menu");
  $("plus").setAttribute("aria-label",es?"Añadir una caja":"Add one box");
  $("minus").setAttribute("aria-label",es?"Quitar una caja":"Remove one box");
  render();
}
control.onclick=()=>{
  const lang=document.documentElement.lang==="es"?"en":"es";
  translate(lang);
  try{localStorage.setItem("portfolio-language",lang)}catch{}
};
let initial="es";
try{if(localStorage.getItem("portfolio-language")==="en")initial="en"}catch{}
translate(initial);
document.querySelector("aside").hidden=false;
function menu(open){
  toggle.setAttribute("aria-expanded",String(open));
  $("menu").classList.toggle("open",open);
  if(open)$("menu").querySelector("a").focus();
}
toggle.onclick=()=>menu(toggle.getAttribute("aria-expanded")!=="true");
document.addEventListener("keydown",e=>{
  if(e.key==="Escape"&&$("menu").classList.contains("open")){menu(false);toggle.focus()}
});
document.addEventListener("click",e=>{if(!toggle.contains(e.target))menu(false)});
document.addEventListener("focusin",e=>{if(!e.target.closest("header"))menu(false)});
