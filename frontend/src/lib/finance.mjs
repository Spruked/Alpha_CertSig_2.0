export const FEES = Object.freeze({6:38800,12:68800,18:98800});
export function cents(input){
 if(typeof input!=='string'||!/^\d{1,8}(?:\.\d{1,2})?$/.test(input.trim())) return null;
 const [a,b='']=input.trim().split('.'); const x=Number(a)*100+Number(b.padEnd(2,'0')); return Number.isSafeInteger(x)?x:null;
}
export function quote(price,down,months){
 if(!Number.isSafeInteger(price)||price<=0||price>9999999999||!Number.isSafeInteger(down)||down<Math.ceil(price/4)||down>price||!Object.hasOwn(FEES,months)) throw new RangeError('Invalid price, down payment or term');
 if(down===price)return {price,down,months:0,principal:0,fee:0,balance:0,payment:0,finalPayment:0,total:price};
 const principal=price-down,fee=FEES[months],balance=principal+fee,payment=Math.floor(balance/months);
 return {price,down,months,principal,fee,balance,payment,finalPayment:balance-payment*(months-1),total:price+fee};
}
