import React, { useEffect, useState } from 'react'

export default function Studio() {
  const [status, setStatus] = useState('Checking engine configuration…')
  const [ready, setReady] = useState(false)
  const [owner, setOwner] = useState('Demonstration Operator')
  const [token, setToken] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  useEffect(() => {
    fetch('/api/status', {cache:'no-store'}).then(r => {
      if (!r.ok) throw Error('unavailable')
      return r.json()
    }).then(s => {setReady(s.operator_demo_enabled === true); setStatus(s.operator_demo_enabled ? 'Operator demonstration enabled. No authoritative issuance or NFT minting.' : 'Demonstration is not configured on this origin.')})
      .catch(() => setStatus('Backend unavailable.'))
  }, [])
  async function generate(event) {
    event.preventDefault()
    if (busy) return
    setBusy(true); setMessage('')
    try {
      const res = await fetch('/api/demo/operator', {
        method:'POST', headers:{'Content-Type':'application/json','Authorization':'Bearer '+token},
        body:JSON.stringify({owner})
      })
      if (!res.ok) {setMessage('Demonstration could not be generated (HTTP '+res.status+'). Check operator access and engine setup.');return}
      const url=URL.createObjectURL(await res.blob())
      const a=document.createElement('a');a.href=url;a.download='alpha-operator-demonstration.zip';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)
      setMessage('Demonstration package generated. It contains no issued license or minted NFT.')
    } catch {setMessage('The demonstration service could not be reached.')}
    finally {setBusy(false);setToken('')}
  }
  return <section className="container prose"><p>Generate an engine-rendered, demonstration-only P13 KL certificate and NFT image using temporary signing keys. No rights are granted, no certificate is registered, and no token is minted. Use a fictional name unless authorized.</p>
    <p role="status" className="lead">{status}</p>
    <form onSubmit={generate} style={{maxWidth:520,display:'grid',gap:16}}>
      <label>Demonstration operator name<input required maxLength={40} value={owner} onChange={e=>setOwner(e.target.value)} style={{display:'block',width:'100%',padding:12,marginTop:8}}/></label>
      <label>Operator demonstration access token<input required type="password" autoComplete="off" value={token} onChange={e=>setToken(e.target.value)} style={{display:'block',width:'100%',padding:12,marginTop:8}}/></label>
      <button className="button primary" type="submit" disabled={!ready||busy}>{busy?'Generating…':'Generate demonstration package'}</button>
    </form><p role="status" className="lead">{message}</p><a className="text-link" href="/">Return to Alpha CertSig →</a></section>
}
