import type { Metadata } from 'next'
import Link from 'next/link'
import {notFound} from 'next/navigation'
import {catalog,findPage} from '../lib/catalog'
import {retainedSections} from '../lib/retained'
import {content} from '../lib/content'
import Calculator from '../components/Calculator'
export const dynamicParams=false
export function generateStaticParams(){return catalog.map(p=>({slug:p.path.slice(1).split('/')}))}
export function generateMetadata({params}:{params:{slug:string[]}}):Metadata{
 const p=findPage(params.slug); if(!p)return {};
 return {title:p.title+' | Alpha CertSig Elite',description:p.description,alternates:{canonical:p.path},robots:p.path.startsWith('/account/')?{index:false,follow:false}:{index:true,follow:true},openGraph:{title:p.title+' | Alpha CertSig Elite',description:p.description,url:p.path,type:'website'}}
}
export default function Page({params}:{params:{slug:string[]}}){
 const p=findPage(params.slug);if(!p)notFound();
 const key=p.path.slice(1),Body=content[key],Retained=retainedSections[key];
 return <><div className="container page-intro"><nav className="breadcrumbs" aria-label="Breadcrumb"><Link href="/">Home</Link>{key.startsWith('operators/')&&<Link href="/operators">Operators</Link>}<span aria-current="page">{p.title}</span></nav><h1 id="page-title">{p.title}</h1><p>{p.description}</p></div><div className="page-body">{Retained?<Retained/>:<section className="container prose">{key==='payment-calculator'?<Calculator/>:Body?<Body/>:null}</section>}</div></>
}
