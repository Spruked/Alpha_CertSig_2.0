import type { MetadataRoute } from 'next'
import {publicPages,siteUrl} from './lib/catalog'
export const dynamic='force-static'
export default function sitemap():MetadataRoute.Sitemap{return [{url:siteUrl+'/'},...publicPages.map(p=>({url:siteUrl+p.path}))]}
