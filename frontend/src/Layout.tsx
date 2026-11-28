import { publicPages } from './lib/catalog'
const groups = [
 {label:'Operators',links:['/operators','/operators/founding-50','/operators/qualifications','/licensing','/operator-pricing','/business-integrity']},
 {label:'Products',links:['/certificates','/certificate-gallery','/assurance-levels','/certificate-pricing','/axiom','/forensic-layers','/encryption']},
 {label:'Financing',links:['/financing','/payment-calculator']},
 {label:'Resources',links:['/governance','/architecture','/workflow','/operator-manual','/faq','/release-status']},
 {label:'Company',links:['/about','/contact','/privacy','/terms','/refund-policy']}
]
export default function Layout({children}:{children:React.ReactNode}){
 return <div className="site-shell">
 <a className="skip-link" href="#main">Skip to main content</a>
 <header className="nav"><a className="brand" href="/" id="nav-home"><img src="/alpha-crest.png" alt="" width={42} height={42}/><span>ALPHA CERTSIG <em>ELITE</em></span></a>
 <nav aria-label="Primary navigation" className="primary-nav"><a href="/operators" id="nav-operators">Operators</a><a href="/certificates" id="nav-certificates">Certificates</a><a href="/financing" id="nav-financing">Financing</a><a href="/payment-calculator" id="nav-calculator">Calculator</a><a href="/architecture" id="nav-architecture">Architecture</a><a href="/operator-manual" id="nav-manual">Manual</a></nav>
 <a href="/account/login" className="nav-cta" id="nav-account">Operator account</a></header>
 <main id="main">{children}</main>
 <footer className="footer"><div className="container"><div className="footer-brand">ALPHA CERTSIG <em>ELITE</em></div><p>Pro Prime Series AI LLC · Licensed sovereign mint infrastructure · Preview until qualified.</p><nav className="footer-sitemap" aria-label="Site directory">{groups.map(g=><div key={g.label}><h2>{g.label}</h2>{g.links.map(path=>{const p=publicPages.find(x=>x.path===path);return p?<a key={path} href={p.path}>{p.title}</a>:null})}</div>)}</nav><p>© 2026 Pro Prime Series AI LLC. All rights reserved.</p></div></footer>
 </div>
}
