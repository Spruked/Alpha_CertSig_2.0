"""Local OS-authorized administrative review; no network admin endpoint."""
import argparse
import getpass
import json
import secrets
import time
from .accounts import db, init, key_bytes, email_index, secret_hash, decrypt, encrypt, event

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="action",required=True)
    v=sub.add_parser("verification-code");v.add_argument("email")
    sub.add_parser("list")
    s=sub.add_parser("review");s.add_argument("account")
    d=sub.add_parser("decide");d.add_argument("account");d.add_argument("decision",choices=["approved","declined","waitlisted","information_required"])
    args=p.parse_args(); key_bytes();init()
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        if args.action=="verification-code":
            row=c.execute("SELECT id,verified FROM accounts WHERE email_hash=?",(email_index(args.email.strip().lower()),)).fetchone()
            if not row or row["verified"]: raise SystemExit("No unverified account.")
            token=secrets.token_urlsafe(24)
            c.execute("UPDATE accounts SET verification_hash=?,verification_expires=? WHERE id=?",(secret_hash(token),int(time.time())+1800,row["id"]))
            event(c,row["id"],"verification_code_created","local_admin")
            print("Deliver this code privately to the verified destination email. Expires in 30 minutes:",token)
        elif args.action=="list":
            for row in c.execute("SELECT account,status,updated FROM applications ORDER BY updated"):
                print(dict(row))
        elif args.action=="review":
            row=c.execute("SELECT * FROM applications WHERE account=?",(args.account,)).fetchone()
            if not row: raise SystemExit("No application.")
            print(json.dumps({"status":row["status"],"profile":decrypt(row["profile"],args.account+":profile"),"references":decrypt(row["references_blob"],args.account+":references") if row["references_blob"] else []},indent=2))
        else:
            row=c.execute("SELECT status FROM applications WHERE account=?",(args.account,)).fetchone()
            if not row or row["status"] not in ("submitted","waitlisted"): raise SystemExit("Application is not awaiting review.")
            reason=getpass.getpass("Document decision reason (not displayed): ").strip()
            if not reason or len(reason)>2000: raise SystemExit("Reason required.")
            c.execute("UPDATE applications SET status=?,decision_reason=?,updated=? WHERE account=?",(args.decision,encrypt(reason,args.account+":decision"),int(time.time()),args.account))
            event(c,args.account,"decision:"+args.decision,"local_admin")
            print("Decision recorded. No license, financing contract, seat or payment was activated.")
if __name__=="__main__":main()
