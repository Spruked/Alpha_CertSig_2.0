import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
const root=path.dirname(fileURLToPath(import.meta.url))
const out=path.join(root,'dist')
const {render,catalog,publicPages,siteUrl:defaultUrl}=await import(pathToFileURL(path.join(root,'dist-ssr','entry-server.js')).href)
const origin=new URL(process.env.SITE_URL||defaultUrl)
if(origin.protocol!=='https:'||origin.pathname!=='/'||origin.search||origin.hash||origin.username||origin.password)throw new Error('SITE_URL must be a HTTPS origin')
const siteUrl=origin.origin
const template=fs.readFileSync(path.join(out,'index.html'),'utf8')
const escape=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')
const home={path:'/',title:'Alpha CertSig Elite',description:'Licensed sovereign mint infrastructure, operator applications, certificate assurance and financing.'}
function write(page,url,filename,noindex=false){
 const title=page.path==='/'?page.title+' | Licensed Sovereign Mint Infrastructure':page.title+' | Alpha CertSig Elite'
 const tags=['<title>'+escape(title)+'</title>','<meta name="description" content="'+escape(page.description)+'"/>','<meta property="og:title" content="'+escape(title)+'"/>','<meta property="og:description" content="'+escape(page.description)+'"/>','<meta property="og:type" content="website"/>']
 if(noindex)tags.push('<meta name="robots" content="noindex,nofollow"/>')
 else tags.push('<link rel="canonical" href="'+escape(siteUrl+page.path)+'"/>','<meta property="og:url" content="'+escape(siteUrl+page.path)+'"/>')
 const file=path.join(out,filename);fs.mkdirSync(path.dirname(file),{recursive:true})
 fs.writeFileSync(file,template.replace('<!--head-tags-->',()=>tags.join('\n')).replace('<!--app-html-->',()=>render(url)))
}
for(const p of [home,...catalog])write(p,p.path,p.path==='/'?'index.html':p.path.slice(1)+'.html',(p.path.startsWith('/account/')||p.path==='/studio'))
write({path:'/404',title:'Page not found',description:'The requested page is not available.'},'/__missing__','404.html',true)
fs.writeFileSync(path.join(out,'sitemap.xml'),'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+[home,...publicPages].map(p=>'<url><loc>'+escape(siteUrl+p.path)+'</loc></url>').join('\n')+'\n</urlset>\n')
fs.writeFileSync(path.join(out,'robots.txt'),'User-agent: *\nAllow: /\nDisallow: /account/\nDisallow: /api/\nDisallow: /admin/\nDisallow: /studio\nSitemap: '+siteUrl+'/sitemap.xml\n')
console.log('Prerendered '+(publicPages.length+1)+' public pages, account entry previews and 404')
