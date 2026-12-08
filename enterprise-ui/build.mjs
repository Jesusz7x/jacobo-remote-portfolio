import {build} from "esbuild";
for (const [entry, product] of [
    ["stock.tsx","stockpilot"],["sales.ts","business-sales-dashboard"],["review.tsx","python-office-tools"]
]) {
    await build({entryPoints:["src/"+entry],bundle:true,minify:true,define:{"process.env.NODE_ENV":'"production"'},
        outfile:"../apps/"+product+"/enterprise.js",target:"es2022"});
}
