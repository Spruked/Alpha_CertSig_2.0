'use client'
import {useState} from 'react'
import {cents,quote,FEES} from '../lib/finance.mjs'
const fmt=(n:number)=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(n/100)
export default function Calculator(){
 const [price,setPrice]=useState('10000.00'),[down,setDown]=useState('2500.00'),[term,setTerm]=useState(12)
 const p=cents(price),d=cents(down),min=p===null?0:Math.ceil(p/4)
 let q:ReturnType<typeof quote>|null=null
 if(p!==null&&d!==null){try{q=quote(p,d,term)}catch{}}
 const slider=p&&d!==null?Math.min(100,Math.max(25,d/p*100)):25
 return <><p className="notice">Illustrative estimate, not a financing offer. The starting $10,000 amount is an example, not an approved license price. No periodic interest; mandatory administrative financing fees apply. The cost of financing is not zero. Taxes, cash discounts and any legally required annualized disclosures are not included. Subject to approval and signed agreements.</p>
 <div className="calculator" id="payment-calculator">
 <section className="calc-panel" aria-labelledby="calc-input-heading"><h2 id="calc-input-heading">Configure estimate</h2>
 <label htmlFor="license-price">Illustrative license price ($)</label><input id="license-price" inputMode="decimal" value={price} onChange={e=>{setPrice(e.target.value);const v=cents(e.target.value);if(v!==null)setDown((Math.ceil(v/4)/100).toFixed(2))}}/>
 <label htmlFor="down-slider">Down payment percentage — {slider.toFixed(1)}%</label><input id="down-slider" type="range" min="25" max="100" step="1" value={slider} onChange={e=>{if(p!==null)setDown((Math.ceil(p*Number(e.target.value)/100)/100).toFixed(2))}}/>
 <label htmlFor="down-amount">Down payment ($)</label><input id="down-amount" inputMode="decimal" value={down} onChange={e=>setDown(e.target.value)} aria-describedby="down-min"/><p id="down-min">Minimum {fmt(min)} (25% of price only).</p>
 <fieldset><legend>Repayment term</legend>{[6,12,18].map(n=><label key={n}><input type="radio" name="term" value={n} checked={term===n} onChange={()=>setTerm(n)}/>{n} months — {fmt(FEES[n])} total administrative fee</label>)}</fieldset>
 <div className="action-row no-print"><button type="button" className="button" onClick={()=>{setPrice('10000.00');setDown('2500.00');setTerm(12)}}>Reset estimate</button></div></section>
 <section className="calc-panel" aria-labelledby="estimate-heading" aria-live="polite"><h2 id="estimate-heading">Estimated obligation</h2>{!q?<p className="error" role="alert">Enter a valid price and down payment between 25% and 100%.</p>:<>
 {q.months===0?<p className="payment">Paid in full</p>:<><p className="payment">{fmt(q.payment)} / month</p><p>{q.months-1} regular installments and one final installment of {fmt(q.finalPayment)}.</p></>}
 <dl>{[['Purchase price',q.price],['Down payment',q.down],['Remaining purchase balance',q.principal],['Administrative fee',q.fee],['Installment balance',q.balance],['Total outlay before taxes',q.total]].map(([label,n])=><div key={String(label)}><dt>{label}</dt><dd>{fmt(Number(n))}</dd></div>)}</dl>
 {q.months===0?<p>Applicable approved cash discount is not included. No financing fee.</p>:<p>Administrative fee is included in installments, not the down payment.</p>}
 <div className="action-row no-print"><button className="button" type="button" onClick={()=>window.print()}>Print / save estimate</button><a href={'/account/register?price='+q.price+'&down='+q.down+'&term='+q.months}>Create account to apply</a></div></>}</section></div>
 {q&&q.months>0&&<div className="pricing-table-wrap"><table className="pricing-table"><caption>Compare all three terms at your selected down payment</caption><thead><tr><th>Term</th><th>Fee</th><th>Regular payment</th><th>Final payment</th><th>Total outlay</th></tr></thead><tbody>{[6,12,18].map(n=>{const x=quote(q!.price,q!.down,n);return <tr key={n}><th>{n} months</th><td>{fmt(x.fee)}</td><td>{fmt(x.payment)}</td><td>{fmt(x.finalPayment)}</td><td>{fmt(x.total)}</td></tr>})}</tbody></table></div>}</>
}
