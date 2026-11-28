import type { Metadata } from 'next'
import Link from 'next/link'
import { publicPages, siteUrl } from './lib/catalog'
import './globals.css'
export const metadata: Metadata = {metadataBase:new URL(siteUrl),title:'Alpha CertSig Elite | Licensed Sovereign Mint Infrastructure',description:'Alpha CertSig Elite commercial operator program, certificate assurance and governed mint architecture.',alternates:{canonical:'/'}}
const groups = [
 {label:'Operators',links:['/operators','/operators/founding-50','/operators/qualifications','/licensing','/operator-pricing','/business-integrity']},
 {label:'Products',links:['/certificates','/certificate-gallery','/assurance-levels','/certificate-pricing','/axiom','/forensic-layers','/encryption']},
 {label:'Financing',links:['/financing','/payment-calculator']},
 {label:'Resources',links:['/governance','/architecture','/workflow','/operator-manual','/faq','/release-status']},
 {label:'Company',links:['/about','/contact','/privacy','/terms','/refund-policy']}
]
export default function RootLayout({children}:{children:React.ReactNode}){
 return <html lang="en"><body><div className="site-shell">
 <a className="skip-link" href="#main">Skip to main content</a>
 <header className="nav"><Link className="brand" href="/" id="nav-home"><img src="/alpha-crest.png" alt="" width={42} height={42}/><span>ALPHA CERTSIG <em>ELITE</em></span></Link>
 <nav aria-label="Primary navigation" className="primary-nav"><Link href="/operators" id="nav-operators">Operators</Link><Link href="/certificates" id="nav-certificates">Certificates</Link><Link href="/financing" id="nav-financing">Financing</Link><Link href="/payment-calculator" id="nav-calculator">Calculator</Link><Link href="/architecture" id="nav-architecture">Architecture</Link><Link href="/operator-manual" id="nav-manual">Manual</Link></nav>
 <Link href="/account/login" className="nav-cta" id="nav-account">Operator account</Link></header>
 <main id="main">{children}</main>
 <footer className="footer"><div className="container"><div className="footer-brand">ALPHA CERTSIG <em>ELITE</em></div><p>Pro Prime Series AI LLC · Licensed sovereign mint infrastructure · Preview until qualified.</p><nav className="footer-sitemap" aria-label="Site directory">{groups.map(g=><div key={g.label}><h2>{g.label}</h2>{g.links.map(path=>{const p=publicPages.find(x=>x.path===path);return p?<Link key={path} href={p.path}>{p.title}</Link>:null})}</div>)}</nav><p>© 2026 Pro Prime Series AI LLC. All rights reserved.</p></div></footer>
 </div></body></html>
}
