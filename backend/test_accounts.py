import os
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from backend import accounts as a
from backend.app.main import app

class AccountTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.previous=(a.DATA,a.ENABLED,a.KEY,a.ORIGIN)
        a.DATA=Path(self.temp.name);a.ENABLED=True;a.KEY="ab"*32;a.ORIGIN="https://test.example"
        self.client=TestClient(app,base_url=a.ORIGIN,follow_redirects=False)
        self.headers={"origin":a.ORIGIN}
    def tearDown(self):
        self.client.close()
        a.DATA,a.ENABLED,a.KEY,a.ORIGIN=self.previous
        self.temp.cleanup()
    def post(self,path,data):return self.client.post(path,data=data,headers=self.headers)
    def test_default_closed_and_private(self):
        a.ENABLED=False
        self.assertEqual(self.client.get("/account/register").status_code,503)
        a.ENABLED=True
        self.assertEqual(self.client.get("/account/dashboard").status_code,303)
        self.assertEqual(self.client.post("/account/register",data={}).status_code,403)
    def test_registration_verification_application(self):
        email="synthetic@example.test";password="synthetic-long-password"
        self.assertEqual(self.post("/account/register",dict(email=email,password=password,consent="yes",preferred_down="250000",preferred_term="18")).status_code,200)
        self.assertEqual(self.post("/account/login",dict(email=email,password=password)).status_code,400)
        with a.db() as c:
            row=c.execute("SELECT * FROM accounts").fetchone();ident=row["id"]
            self.assertNotIn(email.encode(),row["email"])
            c.execute("UPDATE accounts SET verification_hash=?,verification_expires=? WHERE id=?",(a.secret_hash("test-code"),int(__import__("time").time())+300,ident))
        self.assertEqual(self.post("/account/verify",dict(email=email,code="test-code")).status_code,303)
        self.assertEqual(self.post("/account/login",dict(email=email,password=password)).status_code,303)
        self.assertIn("2500.00",self.client.get("/account/application").text)
        with a.db() as c: csrf=c.execute("SELECT csrf FROM sessions").fetchone()[0]
        profile={k:"synthetic" for k in a.FIELDS}
        profile.update(method="finance",attest="yes",csrf=csrf)
        self.assertEqual(self.post("/account/application",profile).status_code,303)
        self.assertEqual(self.post("/account/submit",{"csrf":csrf}).status_code,400)
        refs={"csrf":csrf}
        for i in range(10):
            for k,v in dict(name=f"Reference {i}",relationship="coworker",length="2 years",phone=f"555000{i:04}",email="",consent="yes").items():refs[f"{i}_{k}"]=v
        self.assertEqual(self.post("/account/references",refs).status_code,303)
        self.assertEqual(self.post("/account/submit",{"csrf":csrf}).status_code,303)
        self.assertEqual(self.post("/account/application",profile).status_code,409)
        self.assertEqual(self.post("/account/logout",{"csrf":csrf}).status_code,303)
        self.assertEqual(self.client.get("/account/application-status").status_code,303)
if __name__=="__main__":unittest.main()
