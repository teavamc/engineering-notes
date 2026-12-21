package server

import "testing"

// The same A -> C fixture as TestTaskHandoffRecoversSavedDeliveryAfterParentOutage.
// Read all three objects without draining the outbox.
func TestNoteProjectionTrace(t *testing.T) {
    h, store, leader, _ := taskPlanFixture(t)
    input := planRequest()
    input.Nodes = []taskPlanNode{input.Nodes[0], {ID:"C", AssignedTo:"second-cr", Spec:"Verify output", DependsOn:[]string{"A"}}}
    if w:=callPlan(h,leader,input); w.Code!=200 { t.Fatal(w.Body.String()) }
    fault := &handoffProjectionFailure{reviewProjectionFailure:&reviewProjectionFailure{Memory:store,fail:true}}
    h.oss=fault
    a:=taskPlanExecutionID("alpha","main","A")
    c:=taskPlanExecutionID("alpha","main","C")
    read:=func(id string)map[string]any {
        m,err:=h.coordination.read(t.Context(),"teams/alpha/shared/tasks/"+id+"/meta.json")
        if err!=nil { t.Fatal(err) }
        return m
    }
    sid:=submitPlannedCandidate(t,h,store,a,"worker-cr","Delivered once")
    var first string
    snapshot:=func(stage string, expected bool) {
        child,main,next:=read(a),read("main"),read(c)
        committed:=false
        for _,n:=range main["tasks"].([]any) {
            node:=n.(map[string]any)
            if node["task_id"]==a && node["submission_id"]==sid { committed=true }
        }
        txn:=coordinationString(next,"notifyTxn")
        t.Logf("TRACE %s A=%v same=%v handoff=%v review=%v projected=%v C=%v txn=%t sameTxn=%t",stage,child["status"],child["submission_id"]==sid,child["task_handoff"]!=nil,child["task_review"]!=nil,committed,next["status"],txn!="",first!=""&&txn==first)
        if child["submission_id"]!=sid || child["task_review"]!=nil || child["task_handoff"]==nil || committed!=expected { t.Fatal(stage) }
        if expected {
            if next["status"]!="assigned" || txn=="" { t.Fatal("expected a dispatched assignment") }
            if first=="" {first=txn} else if txn!=first {t.Fatal("transaction changed")}
        } else { assertPlannedTaskWaiting(t,store,"teams/alpha/shared/tasks/"+c+"/meta.json") }
    }
    snapshot("blocked",false)
    fault.fail=false
    snapshot("restored",false)
    h.recoverTaskNotifications(t.Context())
    snapshot("scan1",true)
    h.recoverTaskNotifications(t.Context())
    snapshot("scan2",true)
}