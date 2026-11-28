import {catalog} from './lib/catalog'
import {retainedSections} from './lib/retained'
import {content} from './lib/content'
import Calculator from './components/Calculator'
import Studio from './Studio'
type PageInfo=(typeof catalog)[number]
export default function Page({page:p}:{page:PageInfo}){
 const key=p.path.slice(1),Body=content[key],Retained=retainedSections[key];
 if(!Retained && !Body && key!=='payment-calculator' && key!=='studio')throw new Error('Missing page content: '+p.path)
 return <><div className="container page-intro"><nav className="breadcrumbs" aria-label="Breadcrumb"><a href="/">Home</a>{key.startsWith('operators/')&&<a href="/operators">Operators</a>}<span aria-current="page">{p.title}</span></nav><h1 id="page-title">{p.title}</h1><p>{p.description}</p></div><div className="page-body">{key==='studio'?<Studio/>:Retained?<Retained/>:<section className="container prose">{key==='payment-calculator'?<Calculator/>:<Body/>}</section>}</div></>
}
