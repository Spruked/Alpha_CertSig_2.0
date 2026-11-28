import {Routes,Route} from 'react-router'
import Layout from './Layout'
import Home from './Home'
import Page from './Page'
import NotFound from './NotFound'
import {catalog} from './lib/catalog'
export default function App(){return <Layout><Routes><Route path="/" element={<Home/>}/>{catalog.map(p=><Route key={p.path} path={p.path} element={<Page page={p}/>}/>)}<Route path="*" element={<NotFound/>}/></Routes></Layout>}
