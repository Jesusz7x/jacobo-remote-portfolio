const assert=require('node:assert/strict');
const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
 try {
  const page=await browser.newPage({viewport:{width:390,height:844}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const base='http://127.0.0.1:3817/apps/';
  await page.goto(base+'business-sales-dashboard/');
  await page.locator('#branch-sales input').setInputFiles('apps/business-sales-dashboard/ventas-sucursales.csv');
  await page.locator('#branch-sales strong').waitFor();
  assert.match(await page.locator('#branch-sales strong').innerText(),/319[,.]50/);
  await page.locator('#branch-sales select').nth(1).selectOption('Norte');
  assert.match(await page.locator('#branch-sales strong').innerText(),/88/);
  await page.goto(base+'python-office-tools/');
  await page.locator('#server-review input').setInputFiles({name:'resultado.csv',mimeType:'text/csv',buffer:Buffer.from('clave,cambio,campo,anterior,actual\nA,modificación,precio,3,5\nC,alta,precio,,4\n')});
  await page.locator('#server-review select').selectOption('alta');
  assert.equal(await page.locator('#server-review tbody tr').count(),1);
  await page.goto(base+'stockpilot/');
  await page.locator('[name=sku]').fill('CI-001');
  await page.locator('[name=units]').fill('4');
  await page.locator('#movement button').click();
  await page.getByText('Movimiento registrado.').waitFor();
  await page.reload();
  await page.locator('#balances tr').first().waitFor();
  assert.equal(await page.locator('#balances tr').innerText(),'CI-001\t4');
  assert.deepEqual(errors,[]);
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
