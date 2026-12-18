const $ = id => document.getElementById(id);
let currentAction = null;
function addStep(step){
  const el=document.createElement("div"); el.className=`step ${step.status||""}`;
  const title=document.createElement("strong"); title.textContent=step.type;
  const msg=document.createElement("div"); msg.textContent=step.message;
  const meta=document.createElement("small"); meta.textContent=`Tokens: ${step.tokens||0} · Status: ${step.status||"complete"}`;
  el.append(title,msg,meta); $("timeline").append(el);
}
async function run(){
  const goal=$("goal").value.trim();
  if(goal.length<3){$("status").textContent="Please enter at least 3 characters.";return;}
  $("runBtn").disabled=true; $("timeline").innerHTML=""; $("approval").classList.add("hidden");
  $("decision").textContent=""; $("answer").textContent="Waiting for agent…";
  $("tokens").textContent="—"; $("cost").textContent="—"; $("status").textContent="Starting…";
  try{
    const response=await fetch("/api/runs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({goal})});
    const data=await response.json(); if(!response.ok) throw new Error(data.detail||"Could not start run");
    $("runId").textContent=`Run: ${data.run_id.slice(0,8)}`;
    const source=new EventSource(`/api/runs/${data.run_id}/events`);
    source.addEventListener("step",e=>{addStep(JSON.parse(e.data));});
    source.addEventListener("summary",e=>{
      const summary=JSON.parse(e.data); $("tokens").textContent=summary.tokens;
      $("cost").textContent=`$${Number(summary.cost_usd||0).toFixed(6)}`;
      if(summary.status==="blocked") $("status").textContent="Blocked by safety guard";
      else if(summary.status==="pending_approval") $("status").textContent="Waiting for human approval";
      else $("status").textContent="Completed";
      if(summary.answer) $("answer").textContent=summary.answer;
    });
    source.addEventListener("done",()=>source.close());
    source.onerror=()=>{source.close();$("status").textContent="Stream ended or connection failed.";};
    if(data.pending_action){
      currentAction=data.pending_action.id; $("approvalText").textContent=data.pending_action.description;
      $("approval").classList.remove("hidden");
    }
    if(data.status==="blocked") $("answer").textContent=data.answer;
    if(data.status==="completed") $("answer").textContent=data.answer;
  }catch(err){$("status").textContent=`Error: ${err.message}`;$("answer").textContent="The run could not be completed. Check the server terminal.";}
  finally{$("runBtn").disabled=false;}
}
async function decide(approved){
  if(!currentAction)return;
  $("approveBtn").disabled=$("rejectBtn").disabled=true;
  try{
    const r=await fetch(`/api/actions/${currentAction}/decision`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({approved})});
    const data=await r.json();if(!r.ok)throw new Error(data.detail||"Decision failed");
    $("decision").textContent=data.answer;$("answer").textContent=data.answer;$("status").textContent=data.status;
    addStep({type:"approval",message:data.answer,tokens:0,status:data.status});
  }catch(e){$("decision").textContent=`Error: ${e.message}`;}
  finally{$("approveBtn").disabled=$("rejectBtn").disabled=false;currentAction=null;}
}
$("runBtn").addEventListener("click",run);
$("approveBtn").addEventListener("click",()=>decide(true));
$("rejectBtn").addEventListener("click",()=>decide(false));
