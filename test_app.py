import os
os.environ["TEST_DB"]="sqlite://"
from main import *
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
import main
main.engine=create_engine("sqlite://",poolclass=StaticPool,connect_args={"check_same_thread":False})
meta.create_all(main.engine)
def client():
    a=TestClient(app,headers={"x-omni":"1"})
    d=dict(email=uid()+"@example.org",password="demo-test",name="Lotus",modules=["commerce","crm","supply"])
    assert a.post("/api/auth/signup",json=d).is_success
    return a
def test_auth():
    a,b=client(),client()
    assert a.get("/api/me").json()["name"]=="Lotus"
    a.post("/api/auth/logout",json={})
    assert a.get("/api/me").status_code==401 and b.get("/api/me").is_success
def send(a):
    return a.post("/api/upload",files={"file":("demo.csv",open("samples/products.csv","rb").read())},data={"domain":"commerce","entity":"products"}).json()["id"]
def test_scope():
    a,b=client(),client()
    k=send(a)
    assert a.get("/api/run/"+k).json()["mapping"]["unit price"]["value"]=="price"
    assert b.get("/api/run/"+k).status_code==404
    assert b.get("/api/original/"+k).status_code==404
    assert b.get("/api/runs").json()==[]
