import datetime as dt
from collections import Counter
from statistics import median
from time import perf_counter

import pytest

from backend import roadmap, preparation, evidence, catalog
from backend.test_phase4 import client, JAVA
from backend.test_phase5 import java, snapshot


@pytest.mark.parametrize("days,hours,period",[(7,5,"week"),(14,1,"day"),(30,7,"week"),(60,2,"day"),(9,0,"day")])
def test_activity_schedule(days,hours,period):
    p=preparation.Preferences(days=days,hours=hours,period=period)
    r=roadmap.generate(java(),"java-backend",p,"Mandatory first",0)
    by_day=Counter()
    for t in r["timeline"]:
        by_day[t["date"]]+=t["hours"]
        assert (dt.date.fromisoformat(t["date"])-dt.date.fromisoformat(r["start"])).days < days
    assert all(v<=hours/(7 if period=="week" else 1)+1e-8 for v in by_day.values())
    assert sum(by_day.values())==pytest.approx(r["total_hours"])
    assert r["total_hours"]<=r["budget"]
    for s in r["steps"]:
        assert s["resources"] and s["project"]["delivery"] and s["checkpoint"]


def test_custom_fallback_alternatives_and_recalculation():
    s=snapshot(["Next.js or React","JUnit","Hibernate","Uncatalogued Widget"])
    p=preparation.Preferences(days=30,hours=3,period="day")
    r=roadmap.generate(s,"java-backend",p,"Balanced",1)
    names=[x["skill"] for x in r["steps"]]
    assert names.count("Java")==1 and names.index("Java")<names.index("JUnit")
    custom=next(x for x in r["steps"] if x["skill"]=="Uncatalogued Widget")
    assert custom["resources"][0]["access"]=="Included offline"
    custom.update(status="done",spent=2,difficulty="hard")
    revised=roadmap.generate(s,"java-backend",p,"Balanced",1,r)
    assert custom in revised["steps"] and any(x["category"]=="Revision" for x in revised["steps"])
    assert not any(t["activity"]==custom["id"] for t in revised["timeline"])
    r["steps"][names.index("Java")]["status"]="skipped"
    assert "JUnit" in roadmap.generate(s,"java-backend",p,"Balanced",1,r)["deferred"]
    assert all(x["status"]=="todo" for x in roadmap.generate(s,"java-backend",p,"Balanced",2,r)["steps"])
    assert not roadmap.generate(snapshot(["Python"],sections={"projects":["Built a Python reporting service."]}),
                                 "ml-engineer",p,"Balanced",0)["steps"]


def test_saved_roadmap_api_and_timings(client):
    def save():
        return client.post("/api/analyses",json={"title":"Sample","kind":"Placement notice","raw":JAVA,
                                                "target":evidence.parse_target(JAVA)}).json()["id"]
    a,b=save(),save()
    url=f"/api/analyses/{a}/roadmap"
    body={"preferences":{"days":14,"period":"day","hours":1},"analysis_revision":0}
    before=client.get("/api/analyses/"+a+"/insights").json()
    plan=client.post(url,json=body).json()
    step=plan["steps"][0]
    change={"step_id":step["id"],"status":"done","spent":1,"difficulty":"hard","revision":0}
    assert client.patch("/api/roadmaps/"+plan["id"],json=change).is_success
    assert client.patch("/api/roadmaps/"+plan["id"],json=change).status_code==409
    samples={}
    def measure(label,fn):
        times=[]
        for _ in range(5):
            start=perf_counter();v=fn();times.append(1000*(perf_counter()-start))
            if hasattr(v,"is_success"):assert v.is_success
        samples[label]=(round(median(times),3),round(max(times),3))
    p=preparation.Preferences(days=14,hours=1,period="day")
    measure("generation",lambda:roadmap.generate(java(),"java-backend",p,"Balanced",0))
    measure("resources",lambda:roadmap.study_resources("Java",[]))
    measure("schedule",lambda:roadmap.timetable(plan["steps"],dt.date.today(),1))
    measure("recalculate",lambda:roadmap.generate(java(),"java-backend",p,"Balanced",0,plan))
    measure("progress HTTP",lambda:client.get(url))
    measure("generate HTTP",lambda:client.post(url,json=body))
    print("Phase 6 median/max ms",samples)
    assert client.get(url).json()["progress"]["done"]==1
    assert client.get(f"/api/analyses/{b}/roadmap").status_code==404
    assert client.get("/api/analyses/"+a+"/insights").json()==before
    assert client.post(url,json={"preferences":{"days":-1}}).status_code==422
    assert client.post(url,json={"analysis_revision":3}).status_code==409
    assert client.post("/api/logout").is_success
    assert client.post("/api/auth/register",json={"email":"second@example.invalid","password":"Second-Audit-9367"}).is_success
    assert client.get(url).status_code==404
