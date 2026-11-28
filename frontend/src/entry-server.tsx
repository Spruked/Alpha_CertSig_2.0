import {renderToString} from 'react-dom/server'
import {StaticRouter} from 'react-router'
import App from './App'
export {catalog,publicPages,siteUrl} from './lib/catalog'
export function render(url:string){return renderToString(<StaticRouter location={url}><App/></StaticRouter>)}
