#!/usr/bin/env python3
"""Deterministic fictional records; decisions run as the actual role user."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
import json,uuid,yaml
ROOT=Path(__file__).resolve().parents[1]
NS=uuid.UUID('8c210d9d-3454-4f99-8a23-661f3a78bcec')
uid=lambda r,k:str(uuid.uuid5(NS,r+':'+k))
ref=lambda r,k:'adl.acquisition.acquisition.'+r+':'+uid(r,k)
now=datetime.now(timezone.utc).replace(hour=12,minute=0,second=0,microsecond=0)
iso=lambda d:d.strftime('%Y-%m-%dT%H:%M:%SZ')
users={'analyst1':['analyst'],'diligence1':['diligence'],'diligence2':['diligence'],'ic1':['ic'],'ic2':['ic'],'ic3':['ic'],'ic4':['ic'],'integration1':['integration'],'integration2':['integration'],'finance1':['finance'],'legal1':['legal'],'admin':['admin']}
data=[]
def act(r,k,action,actor,**body):
 data.append({'action':f'adl.acquisition.acquisition_v1.{r}.{action.lower()}','as':actor,'privileges':'user','data':{'id':uid(r,k),**body}})
def create(r,k,actor,**body):act(r,k,'create',actor,**body)
def go(r,k,t,actor,**body):act(r,k,t,actor,**body)
companies=[('quillmark','Quillmark Notes','productivity',4800000,24000000),('reelhaven','Reelhaven Video','media',11000000,66000000),('huddlewise','Huddlewise Events','events',2100000,10500000),('tallyform','Tallyform','devtools',1800000,9000000),('ledgerleaf','Ledgerleaf','marketing',750000,4500000),('astertrail','Astertrail Workspace','productivity',3200000,19000000)]
streams=['financial','legal','technical','security','product','people']
for key,name,category,arr,ev in companies:
 create('target',key,'analyst1',code=key.upper(),name=name,category=category,arr=str(arr),mau=25000,askingEv=str(ev),owner='Morgan Vale')
 go('target',key,'screen','analyst1')
 if key=='ledgerleaf':go('target',key,'passTarget','analyst1');continue
 if key=='astertrail':continue
 go('target',key,'recordNda','analyst1');go('target',key,'startDiligence','analyst1')
 for stream in streams:
  k=key+'-'+stream
  create('diligenceitem',k,'diligence1',target=ref('target',key),stream=stream,summary='Fictional '+stream+' review for '+name)
  go('diligenceitem',k,'raiseFlag' if key=='huddlewise' and stream=='security' else 'clearItem','diligence1')
 if key=='huddlewise':continue
 go('target',key,'requestIc','analyst1')
 create('icmemo',key,'analyst1',target=ref('target',key),title=name+' investment review',rationale='Fictional recurring revenue and integration assessment.',approvedMaxEv=str(ev))
 go('icmemo',key,'submitMemo','analyst1')
 for voter in (['ic1','ic2'] if key=='reelhaven' else ['ic1','ic2','ic3']):
  vote=key+'-'+voter
  create('icvote',vote,voter,memo=ref('icmemo',key),decision='veto' if key=='reelhaven' and voter=='ic2' else 'approve',note='Fictional committee vote; review evidence is on file.')
  go('icvote',vote,'castVote',voter)
 if key=='reelhaven':continue
 go('icmemo',key,'approveMemo','ic3');go('target',key,'approveTarget','ic3')
 create('loi',key,'analyst1',target=ref('target',key),exclusivityEnds=iso(now+timedelta(days=-1 if key=='tallyform' else 30)),terms='Fictional exclusivity agreement with no external effect.')
 go('loi',key,'issueLoi','analyst1');go('target',key,'openLoi','analyst1')
 if key=='tallyform':
  create('deal',key,'legal1',target=ref('target',key),memo=ref('icmemo',key),loi=ref('loi',key),signedEv=str(ev+1000000),regulatoryThreshold='10000000')
  continue
 create('deal',key,'legal1',target=ref('target',key),memo=ref('icmemo',key),loi=ref('loi',key),signedEv=str(ev),regulatoryThreshold='10000000')
 go('deal',key,'signDeal','legal1');go('target',key,'markSigned','legal1')
 go('deal',key,'recordClearance','legal1',clearanceEvidence='Fictional clearance receipt CL-001')
 go('deal',key,'closeDeal','legal1');go('target',key,'markClosed','legal1')
 create('integrationplan',key,'integration1',target=ref('target',key),deal=ref('deal',key),name=name+' integration plan',owner='Casey Rowan')
 for kind in ['auth','billing','infra','data','support']:
  k=key+'-'+kind
  create('workstream',k,'integration1',plan=ref('integrationplan',key),kind=kind,summary='Move '+kind+' onto the fictional shared platform.',backupVerified=kind in ['auth','billing'],backupEvidence='Snapshot QA-01 verified' if kind in ['auth','billing'] else '',rollbackPlan='Restore the verified snapshot and prior deployment.' if kind in ['auth','billing'] else '')
  if kind in ['auth','billing']:
   go('workstream',k,'startWork','integration1');go('workstream',k,'markReady','integration1')
 create('pricingchange',key,'finance1',target=ref('target',key),title='Quillmark plan update',increasePercent='25',cutsFreeTier=True,grandfatheringDecision='Existing customers keep the prior free allowance for twelve months.',effectiveAt=iso(now+timedelta(days=3)))
 go('pricingchange',key,'financeApprove','finance1');go('pricingchange',key,'legalApprove','legal1')
 go('pricingchange',key,'recordNotice','legal1',noticeSentAt=iso(now-timedelta(days=27)),noticeEvidence='Fictional customer-notice archive NT-027; no notice was sent by this demo.')
 create('kpicheckpoint',key,'finance1',target=ref('target',key),plan=ref('integrationplan',key),reviewDate=str((now+timedelta(days=90)).date()),arr=str(arr),retentionPercent='96.2',notes='Fictional initial baseline for the 90-day review.')
manifest={'version':'1.0.0','roles':[{'name':r} for r in ['analyst','diligence','ic','integration','finance','legal','admin']], 'users':[{'username':u,'email':u+'@acquisition-desk.example.invalid','password':'Demo123!','verified':True} for u in users], 'assignments':[{'username':u,'roles':roles} for u,roles in users.items()],'data':data}
(ROOT/'seeds/seed.yaml').write_text('# Generated by seeds/gen_seed.py; all records fictional.\n'+yaml.safe_dump(manifest,sort_keys=False,allow_unicode=True))
(ROOT/'frontend/assets/fixtures.json').write_text(json.dumps({'seedDate':str(now.date()),'users':users,'targets':{k:uid('target',k) for k,*_ in companies},'ids':{r:{k:uid(r,k) for k in ['quillmark','reelhaven','huddlewise','tallyform','ledgerleaf','astertrail','quillmark-auth','quillmark-billing','huddlewise-security']} for r in ['target','icmemo','loi','deal','diligenceitem','integrationplan','workstream','pricingchange']}},indent=2)+'\n')
(ROOT/'seeds/written-on.txt').write_text(str(now.date())+'\n')
print(f'{len(companies)} fictional targets, {len(data)} seeded actions')
