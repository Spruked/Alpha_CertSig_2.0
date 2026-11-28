import React from 'react'
import { createRoot } from 'react-dom/client'
import Home from './Home'
import Studio from './Studio'
import './styles.css'

createRoot(document.getElementById('root')).render(
  ['/studio','/studio/'].includes(window.location.pathname) ? <Studio /> : <Home />
)
