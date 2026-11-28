export const FEES: Readonly<Record<number,number>>;
export function cents(input:string):number|null;
export interface Quote{price:number;down:number;months:number;principal:number;fee:number;balance:number;payment:number;finalPayment:number;total:number}
export function quote(price:number,down:number,months:number):Quote;
