from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]
ROLES=['analyst','diligence','ic','integration','finance','legal','admin']
resources={};rules={}
def f(kind='string',**kw):return {'type':kind,**kw}
def ref(resource):return f('reference',references='adl.acquisition.acquisition.'+resource,required=True,immutable=True)
def actor():return f(immutable=True)
def resource(name,fields,role,states=None,initial='draft',collection=None):
 obj={'id':f('uuid',primaryKey=True,allowUserProvided=True),**fields}
 r={'collection':collection or name+'s','object':obj,'permissions':{'list':ROLES,'get':ROLES,'create':role,'update':role,'delete':['maintenance']},'features':{'audit':True}}
 if states:
  obj['status']=f(default=initial,required=True)
  r['stateMachine']={'field':'status','initial':initial,'states':{state:{'transitions':trans} if trans else {} for state,trans in states.items()}}
  r['history']={'events':{action:{'trigger':'transition','transition':action,'capture':list(fields)+['status'],'label':name+' '+action,'severity':'info'} for transitions in states.values() for action in transitions},'display':{'endpoint':True}}
 resources[name]=r
 return r

def tr(to,roles,required=(),sets=None,guard=None):
 d={'to':to,'guards':roles}
 if required:d['requiredFields']=list(required)
 if sets:d['sets']=sets
 if guard:d['guard']=guard
 return d

def rule(name,res,condition,message,events=('transition',),transition=None):
 trigger={'resource':res,'events':list(events)}
 if transition:trigger['transition']=transition
 rules[name]={'trigger':trigger,'condition':condition,'action':'reject','severity':'error','message':message}

def freeze(res,fields,condition="$previous.status != 'draft'"):
 rule(res+'EvidenceFrozen',res,'('+condition+') && ('+' || '.join('$record.'+x+' != $previous.'+x for x in fields)+')','Recorded decision evidence cannot be rewritten.',('update','transition'))

resource('target',{'code':f(required=True,unique=True),'name':f(required=True),'category':f(enum=['productivity','media','events','consumer','devtools','marketing'],required=True),'arr':f('decimal',required=True,min=0),'mau':f('integer',min=0,default=0),'askingEv':f('decimal',required=True,min=0),'ndaSigned':f('boolean',default=False),'owner':f(required=True),'enteredAt':f('datetime',autoNow='create',immutable=True)},['analyst','admin'],{
 'sourced':{'screen':tr('screening',['analyst'])},
 'screening':{'recordNda':tr('nda',['analyst'],sets={'ndaSigned':True}),'passTarget':tr('passed',['analyst'])},
 'nda':{'startDiligence':tr('diligence',['analyst'])},
 'diligence':{'requestIc':tr('ic_review',['analyst']),'passTarget':tr('passed',['analyst'])},
 'ic_review':{'approveTarget':tr('approved',['ic','admin']),'passTarget':tr('passed',['ic'])},
 'approved':{'openLoi':tr('loi',['analyst'])},
 'loi':{'markSigned':tr('signed',['legal','admin']),'returnApproved':tr('approved',['admin'])},
 'signed':{'markClosed':tr('closed',['legal','admin'])},'closed':{},'passed':{}},initial='sourced')
for state in resources['target']['stateMachine']['states'].values():
 for transition in state.get('transitions',{}).values():transition.setdefault('sets',{})['enteredAt']='now()'
resources['target']['permissions']['update']=['analyst','ic','legal','admin']
resource('diligenceitem',{'target':ref('target'),'stream':f(required=True,enum=['financial','legal','technical','security','product','people']),'summary':f('text',required=True),'raisedBy':actor(),'waivedBy':actor(),'justification':f('text')},['diligence','legal'],{
 'open':{'clearItem':tr('cleared',['diligence','legal']),'raiseFlag':tr('red_flag',['diligence','legal'],sets={'raisedBy':'$user.id'})},
 'red_flag':{'waiveFlag':tr('waived',['diligence','legal'],['justification'],{'waivedBy':'$user.id'},'$user.id != $record.raisedBy')},'cleared':{},'waived':{}},initial='open',collection='diligence-items')
resource('icmemo',{'target':ref('target'),'title':f(required=True),'rationale':f('text',required=True),'approvedMaxEv':f('decimal',required=True,min=1),'authorId':actor()},['analyst','ic'],{
 'draft':{'submitMemo':tr('voting',['analyst','ic'],sets={'authorId':'$user.id'})},
 'voting':{'approveMemo':tr('approved',['ic'])},'approved':{}},collection='ic-memos')
resource('icvote',{'memo':ref('icmemo'),'decision':f(required=True,enum=['approve','veto']),'voterId':actor(),'note':f('text',required=True)},['ic'],{
 'draft':{'castVote':tr('cast',['ic'],sets={'voterId':'$user.id'})},'cast':{}},collection='ic-votes')
resources['icvote']['indexes']=[{'fields':['memo','voterId'],'unique':True}]
resource('loi',{'target':ref('target'),'exclusivityEnds':f('datetime',required=True),'terms':f('text',required=True)},['analyst','legal'],{
 'draft':{'issueLoi':tr('active',['analyst','legal'])},'active':{'signLoi':tr('signed',['legal']),'lapseLoi':tr('lapsed',['admin'])},'signed':{},'lapsed':{}},collection='lois')
resources['loi']['permissions']['update'].append('admin')
resource('deal',{'target':ref('target'),'memo':ref('icmemo'),'loi':ref('loi'),'signedEv':f('decimal',required=True,min=1),'regulatoryThreshold':f('decimal',required=True,min=1,default=100000000),'regulatoryCleared':f('boolean',default=False,immutable=True),'clearanceEvidence':f('text'),'signedBy':actor(),'closedBy':actor()},['legal'],{
 'draft':{'signDeal':tr('signed',['legal'],sets={'signedBy':'$user.id'})},'signed':{'recordClearance':tr('cleared',['legal'],['clearanceEvidence'],{'regulatoryCleared':True}),'closeDeal':tr('closed',['legal'],sets={'closedBy':'$user.id'})},'cleared':{'closeDeal':tr('closed',['legal'],sets={'closedBy':'$user.id'})},'closed':{}})
resource('integrationplan',{'target':ref('target'),'deal':ref('deal'),'name':f(required=True),'owner':f(required=True)},['integration'],collection='integration-plans')
resource('workstream',{'plan':ref('integrationplan'),'kind':f(required=True,enum=['auth','billing','infra','data','support'],immutable=True),'summary':f('text',required=True),'backupVerified':f('boolean',default=False),'backupEvidence':f('text'),'rollbackPlan':f('text'),'readyBy':actor(),'approvedBy':actor(),'rollbackReason':f('text')},['integration'],{
 'planned':{'startWork':tr('in_progress',['integration'])},'in_progress':{'markReady':tr('cutover_ready',['integration'],sets={'readyBy':'$user.id'})},'cutover_ready':{'cutover':tr('cutover',['integration'],sets={'approvedBy':'$user.id'},guard='$user.id != $record.readyBy')},'cutover':{'completeWork':tr('done',['integration']),'rollBack':tr('rolled_back',['integration'],['rollbackReason'])},'done':{},'rolled_back':{}},initial='planned')
resources['workstream']['indexes']=[{'fields':['plan','kind'],'unique':True}]
resource('pricingchange',{'target':ref('target'),'title':f(required=True),'increasePercent':f('decimal',required=True,min=0),'cutsFreeTier':f('boolean',default=False),'grandfatheringDecision':f('text'),'financeBy':actor(),'legalBy':actor(),'noticeSentAt':f('datetime'),'noticeEvidence':f('text'),'effectiveAt':f('datetime',required=True)},['finance','legal'],{
 'draft':{'financeApprove':tr('finance_approved',['finance'],sets={'financeBy':'$user.id'}),'recordNotice':tr('notified',['legal'],['noticeSentAt','noticeEvidence'],guard='$record.increasePercent <= 20 && !$record.cutsFreeTier')},
 'finance_approved':{'legalApprove':tr('approved',['legal'],sets={'legalBy':'$user.id'})},
 'approved':{'recordNotice':tr('notified',['legal'],['noticeSentAt','noticeEvidence'])},'notified':{'makeEffective':tr('effective',['finance'])},'effective':{}},collection='pricing-changes')
resource('kpicheckpoint',{'target':ref('target'),'plan':ref('integrationplan'),'reviewDate':f('date',required=True),'arr':f('decimal',min=0,required=True),'retentionPercent':f('decimal',min=0,max=100,required=True),'notes':f('text',required=True)},['finance','integration'],collection='kpi-checkpoints')

rule('ndaBeforeDiligence','target','!$record.ndaSigned','Record a signed NDA before diligence.',transition='startDiligence')
streams=['financial','legal','technical','security','product','people']
cond="len(query('diligenceitem', { target: $record.id, status: 'red_flag' })) > 0 || "+' || '.join("!some(query('diligenceitem', { target: $record.id, stream: '"+s+"' }), d => d.status == 'cleared' || d.status == 'waived')" for s in streams)
rule('allWorkstreamsDiligenced','target',cond,'Clear or independently waive every diligence stream before IC review.',transition='requestIc')
rule('redFlagWaiverNeedsTwo','diligenceitem','$record.waivedBy == $record.raisedBy || $record.justification == null || len($record.justification) < 8','A different reviewer and a written justification are required.',transition='waiveFlag')
rule('authorCannotVote','icvote',"!some(query('icmemo', { id: $record.memo }), m => m.status == 'voting' && m.authorId != $user.id)",'Only non-authors may vote on an open IC memo.',transition='castVote')
rule('icQuorum','icmemo',"len(query('icvote', { memo: $record.id, status: 'cast', decision: 'approve' })) < 3 || len(query('icvote', { memo: $record.id, status: 'cast', decision: 'veto' })) > 0",'Approval needs three distinct approving voters and zero vetoes.',transition='approveMemo')
rule('memoRequiresIcTarget','icmemo',"!some(query('target', { id: $record.target }), t => t.status == 'ic_review')",'Send the fully diligenced target to IC first.',transition='submitMemo')
rule('targetRequiresApprovedMemo','target',"!some(query('icmemo', { target: $record.id, status: 'approved' }), m => m.approvedMaxEv > 0)",'An approved IC memo is required.',transition='approveTarget')
rule('loiNeedsApprovedTarget','loi',"!some(query('target', { id: $record.target }), t => t.status == 'approved')",'An LOI requires an approved target.',transition='issueLoi')
rule('loiNeedsActiveRecord','target',"len(query('loi', { target: $record.id, status: 'active' })) == 0",'Issue an active LOI first.',transition='openLoi')
rule('loiMustBeExpired','loi','$record.exclusivityEnds >= now()','Only an expired active LOI may lapse.',transition='lapseLoi')
rule('targetReturnNeedsLapsedLoi','target',"len(query('loi', { target: $record.id, status: 'lapsed' })) == 0",'A lapsed LOI is required before returning to approved.',transition='returnApproved')
rule('signWithinMandate','deal',"!some(query('icmemo', { id: $record.memo }), m => m.target == $record.target && m.status == 'approved' && $record.signedEv <= m.approvedMaxEv)",'Signed enterprise value must stay within this target’s approved IC mandate.',transition='signDeal')
rule('signRequiresActiveLoi','deal',"!some(query('loi', { id: $record.loi }), l => l.target == $record.target && l.status == 'active' && l.exclusivityEnds > now())",'Signing requires an active, unexpired LOI for this target.',transition='signDeal')
rule('regulatoryClearanceOverThreshold','deal','$record.signedEv > $record.regulatoryThreshold && !$record.regulatoryCleared','Record regulatory clearance before closing above the configured threshold.',transition='closeDeal')
rule('targetSignatureBackedByDeal','target',"len(query('deal', { target: $record.id, status: 'signed' })) == 0",'Sign a deal before marking the target signed.',transition='markSigned')
rule('targetCloseBackedByDeal','target',"len(query('deal', { target: $record.id, status: 'closed' })) == 0",'Close the deal before marking the target closed.',transition='markClosed')
rule('integrationAfterClose','integrationplan',"!some(query('deal', { id: $record.deal }), d => d.target == $record.target && d.status == 'closed')",'Integration starts only after the target’s deal closes.',events=('create','update'))
rule('cutoverFourEyes','workstream','!$record.backupVerified || $record.backupEvidence == null || $record.rollbackPlan == null || len($record.rollbackPlan) < 8 || $record.approvedBy == $record.readyBy','Cutover needs backup evidence, a rollback plan and an independent approver.',transition='cutover')
rule('billingAfterAuth','workstream',"$record.kind == 'billing' && len(query('workstream', { plan: $record.plan, kind: 'auth', status: 'done' })) == 0",'Finish the authentication workstream before billing cutover.',transition='cutover')
rule('pricingNeedsSignoffAndNotice','pricingchange',"(($record.increasePercent > 20 || $record.cutsFreeTier) && ($record.financeBy == null || $record.legalBy == null)) || ($record.cutsFreeTier && ($record.grandfatheringDecision == null || len($record.grandfatheringDecision) < 8)) || $record.noticeSentAt == null || dateDiff(now(), $record.noticeSentAt, 'day') < 30 || now() < $record.effectiveAt",'Pricing needs required sign-offs, grandfathering for free-tier cuts, and 30 elapsed notice days.',transition='makeEffective')
rule('noticeDateValid','pricingchange','$record.noticeSentAt > now() || dateDiff($record.effectiveAt, $record.noticeSentAt, \'day\') < 30','Record a past notice date and an effective date at least 30 days later.',transition='recordNotice')
freeze('icmemo',['target','approvedMaxEv','rationale','authorId'])
freeze('icvote',['memo','decision','voterId'])
freeze('diligenceitem',['target','stream','summary','raisedBy'],"$previous.status != 'open'")
freeze('deal',['target','memo','loi','signedEv','regulatoryThreshold'],"$previous.status != 'draft'")
freeze('pricingchange',['target','increasePercent','cutsFreeTier','effectiveAt'],"$previous.status != 'draft'")
rule('noticeEvidenceFrozen','pricingchange',"($previous.status == 'notified' || $previous.status == 'effective') && ($record.noticeSentAt != $previous.noticeSentAt || $record.noticeEvidence != $previous.noticeEvidence || $record.grandfatheringDecision != $previous.grandfatheringDecision)",'Notice and customer-treatment evidence is fixed once recorded.',events=('update','transition'))
for name,r in resources.items():
 actors=[k for k,v in r['object'].items() if v.get('immutable') and v['type']=='string' and k.endswith(('By','Id'))]
 if actors:rule(name+'ActorsAreServerAssigned',name,' || '.join('$record.'+k+' != null' for k in actors),'Workflow actors are assigned by the server.',events=('create',))

rule('clearanceMustBeRecorded','deal','$record.regulatoryCleared','Record clearance through the legal review step.',events=('create',))
freeze('workstream',['backupVerified','backupEvidence','rollbackPlan','readyBy','approvedBy'],"$previous.status == 'cutover' || $previous.status == 'done' || $previous.status == 'rolled_back'")
rule('waiverEvidenceFrozen','diligenceitem',"$previous.status == 'waived' && ($record.justification != $previous.justification || $record.waivedBy != $previous.waivedBy)",'A recorded waiver cannot be rewritten.',events=('update','transition'))

workflow={'lapsedLoiReopensTarget':{'trigger':{'resource':'loi','event':'transition','transition':'lapseLoi'},'steps':[{'name':'returnTarget','action':'transition','resource':'target','transition':'returnApproved','target':'$trigger.record.target'}]}}
domain={'domain':{'name':'acquisition','version':'1.0.0','description':'Fictional Larkspur Software Group acquisition and integration workflows.','resources':resources,'rules':rules,'schedules':{'expireExclusivity':{'recurrence':'daily at 01:10','source':{'resource':'loi','filter':"status == 'active' && exclusivityEnds < now()"},'action':'transition','transition':'lapseLoi'}},'workflows':workflow}}
def normalize_transitions(value):
 if isinstance(value,dict):
  for key,item in list(value.items()):
   if key=='transitions':value[key]={name.lower():body for name,body in item.items()}
   elif key=='transition' and isinstance(item,str):value[key]=item.lower()
   normalize_transitions(value[key])
 elif isinstance(value,list):
  for item in value:normalize_transitions(item)
normalize_transitions(domain)
(ROOT/'backend/domain.yaml').write_text('# Fictional demonstration. Source: scripts/build-domain.py.\n'+yaml.safe_dump(domain,sort_keys=False,allow_unicode=True))
(ROOT/'suite.yaml').write_text(yaml.safe_dump({'adl':'0.6.0','suite':{'name':'acquisition','version':'1.0.0','domains':['./backend/domain.yaml']}},sort_keys=False))
