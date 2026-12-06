#!/usr/bin/env python3
"""Positive and refused workflows against disposable PostgreSQL, never production."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
import json,uuid
from runtime import Server,h,ROOT
C={'target':'targets','diligenceitem':'diligence-items','icmemo':'ic-memos','icvote':'ic-votes','loi':'lois','deal':'deals','integrationplan':'integration-plans','workstream':'workstreams','pricingchange':'pricing-changes'}
fixtures=json.loads((ROOT/'frontend/assets/fixtures.json').read_text())
def fid(t,k):return fixtures['ids'][t][k]
def ref(t,i):return f'adl.acquisition.acquisition.{t}:{i}'
def path(t,i=''):return '/api/v1/acquisition/'+C[t]+('/'+i if i else '')
now=datetime.now(timezone.utc)
iso=lambda d:d.strftime('%Y-%m-%dT%H:%M:%SZ')
checks=[]
with Server() as s:
 report=s.seed_report()
 assert all(v['last_status']=='succeeded' for v in report['jobs'].values()),report
 def check(name,r,ok=True):
  body=r.json();passed=(r.status_code in (200,201,204)) if ok else (400<=r.status_code<500)
  print(('PASS ' if passed else 'FAIL ')+name+f' [{r.status_code}] '+str(body.get('error_message','')),flush=True)
  checks.append({'name':name,'passed':passed,'status':r.status_code,'code':body.get('error_code')})
  assert passed,body
  return body.get('data',{})
 def get(t,i):return s.get(path(t,i)).json()['data']
 def create(t,who,**body):return check('create '+t,s.post(path(t),body,who))['id']
 def go(t,i,a,who,ok=True,**body):
  before=get(t,i) if not ok else None
  result=check(a,s.post(path(t,i)+'/transitions/'+a,body,who),ok)
  if not ok:assert get(t,i)==before, 'Refusal changed record: '+a
  return result
 def patch(t,i,who,ok=True,**body):return check('edit '+t,s.patch(path(t,i),body,who),ok)
 # Access and generic bypasses.
 check('unprivileged reader refused',s.get(path('target'),'bob'),False)
 forged=check('initial state is forced by server',s.post(path('target'),{'name':'State forgery','code':'FORGE','category':'devtools','arr':'1','askingEv':'1','owner':'QA','status':'closed'},'analyst1'))
 assert forged['status']=='sourced'
 a=fid('target','astertrail')
 patch('target',a,'analyst1',False,status='closed')
 go('target',a,'startdiligence','analyst1',False)
 go('target',a,'recordnda','analyst1');patch('target',a,'analyst1',ndaSigned=False)
 go('target',a,'startdiligence','analyst1',False)
 patch('target',a,'analyst1',ndaSigned=True);go('target',a,'startdiligence','analyst1')
 go('target',a,'requestic','analyst1',False)
 # Complete stream gate and independent waiver.
 huddle=fid('target','huddlewise');flag=fid('diligenceitem','huddlewise-security')
 go('target',huddle,'requestic','analyst1',False)
 go('diligenceitem',flag,'waiveflag','diligence1',False,justification='Independent evidence review')
 go('diligenceitem',flag,'waiveflag','diligence2',False,justification='short')
 go('diligenceitem',flag,'waiveflag','diligence2',justification='Independent evidence review completed')
 assert get('diligenceitem',flag)['waivedBy']==s.user_id('diligence2')
 go('target',huddle,'requestic','analyst1')
 # Author refusal, distinct votes, and quorum.
 m=create('icmemo','ic1',target=ref('target',huddle),title='QA mandate',rationale='Invented gate-test evidence',approvedMaxEv='100')
 go('icmemo',m,'submitmemo','ic1')
 v=create('icvote','ic1',memo=ref('icmemo',m),decision='approve',note='Author attempt')
 go('icvote',v,'castvote','ic1',False,voterId=s.user_id('ic4'))
 for voter in ['ic2','ic3']:
  v=create('icvote',voter,memo=ref('icmemo',m),decision='approve',note='Independent review')
  go('icvote',v,'castvote',voter,voterId=s.user_id('ic1'))
  assert get('icvote',v)['voterId']==s.user_id(voter)
 go('icmemo',m,'approvememo','ic2',False)
 dup=create('icvote','ic2',memo=ref('icmemo',m),decision='approve',note='Duplicate attempt')
 go('icvote',dup,'castvote','ic2',False)
 v=create('icvote','ic4',memo=ref('icmemo',m),decision='approve',note='Third independent review');go('icvote',v,'castvote','ic4')
 patch('icvote',v,'ic4',False,decision='veto')
 go('icmemo',m,'approvememo','ic3')
 patch('icmemo',m,'ic1',False,approvedMaxEv='1000000')
 go('target',huddle,'approvetarget','ic3')
 # Direct state edits must use the same gates; immutable actor fields cannot be forged.
 patch('icmemo',fid('icmemo','reelhaven'),'ic1',False,status='approved')
 check('forged actor on create refused',s.post(path('icvote'),{'memo':ref('icmemo',m),'decision':'approve','note':'Forged identity','voterId':s.user_id('ic4')},'ic2'),False)
 # Existing veto blocks even with three approve votes.
 veto=fid('icmemo','reelhaven')
 for who in ['ic3','ic4']:
  v=create('icvote',who,memo=ref('icmemo',veto),decision='approve',note='Fictional review');go('icvote',v,'castvote',who)
 go('icmemo',veto,'approvememo','ic3',False)
 # LOI, mandate, regulatory close and integration gates.
 l=create('loi','analyst1',target=ref('target',huddle),terms='Fictional QA terms',exclusivityEnds=iso(now+timedelta(days=10)))
 go('loi',l,'issueloi','analyst1')
 go('target',huddle,'openloi','analyst1')
 d=create('deal','legal1',target=ref('target',huddle),memo=ref('icmemo',m),loi=ref('loi',l),signedEv='101',regulatoryThreshold='50')
 go('deal',d,'signdeal','legal1',False)
 patch('deal',d,'legal1',signedEv='99');go('deal',d,'signdeal','legal1')
 go('target',huddle,'marksigned','legal1')
 patch('deal',d,'legal1',False,signedEv='101')
 check('integration before close refused',s.post(path('integrationplan'),{'target':ref('target',huddle),'deal':ref('deal',d),'name':'Too early','owner':'QA'},'integration1'),False)
 go('deal',d,'closedeal','legal1',False)
 attempt=s.patch(path('deal',d),{'regulatoryCleared':True},'legal1')
 assert attempt.status_code<500 and not get('deal',d)['regulatoryCleared']
 go('deal',d,'closedeal','legal1',False)
 go('deal',d,'recordclearance','legal1',clearanceEvidence='Fictional approval document QA-01')
 go('deal',d,'closedeal','legal1');go('target',huddle,'markclosed','legal1')
 p=create('integrationplan','integration1',target=ref('target',huddle),deal=ref('deal',d),name='QA integration',owner='QA')
 # Independent cutover, backup, rollback and auth dependency.
 auth=fid('workstream','quillmark-auth');bill=fid('workstream','quillmark-billing')
 go('workstream',auth,'cutover','integration1',False)
 go('workstream',bill,'cutover','integration2',False)
 patch('workstream',auth,'integration1',backupVerified=False)
 go('workstream',auth,'cutover','integration2',False)
 patch('workstream',auth,'integration1',backupVerified=True,rollbackPlan='')
 go('workstream',auth,'cutover','integration2',False)
 patch('workstream',auth,'integration1',rollbackPlan='Restore snapshot QA-01 and previous deployment')
 go('workstream',auth,'cutover','integration2',approvedBy=s.user_id('integration1'))
 assert get('workstream',auth)['approvedBy']==s.user_id('integration2')
 patch('workstream',auth,'integration1',False,rollbackPlan='Rewritten after approval')
 go('workstream',auth,'completework','integration2');go('workstream',bill,'cutover','integration2')
 go('workstream',bill,'rollback','integration2',False)
 go('workstream',bill,'rollback','integration2',rollbackReason='Fictional verification failed, restored backup')
 # Pricing gates: threshold, role signoffs, grandfathering, dates and evidence.
 pc=fid('pricingchange','quillmark')
 go('pricingchange',pc,'makeeffective','finance1',False)
 patch('pricingchange',pc,'legal1',False,noticeSentAt=iso(now-timedelta(days=40)))
 q=create('pricingchange','finance1',target=ref('target',huddle),title='QA pricing',increasePercent='25',cutsFreeTier=True,effectiveAt=iso(now-timedelta(days=1)))
 go('pricingchange',q,'recordnotice','legal1',False,noticeSentAt=iso(now-timedelta(days=31)),noticeEvidence='QA archived notice')
 go('pricingchange',q,'financeapprove','legal1',False)
 go('pricingchange',q,'financeapprove','finance1');go('pricingchange',q,'legalapprove','legal1')
 go('pricingchange',q,'recordnotice','legal1',False,noticeSentAt=iso(now-timedelta(days=5)),noticeEvidence='Too short')
 go('pricingchange',q,'recordnotice','legal1',noticeSentAt=iso(now-timedelta(days=31)),noticeEvidence='Fictional external notice archive')
 go('pricingchange',q,'makeeffective','finance1',False)
 # Cannot repair frozen treatment after notice; create a correctly reviewed second change.
 q=create('pricingchange','finance1',target=ref('target',huddle),title='QA approved pricing',increasePercent='25',cutsFreeTier=True,grandfatheringDecision='Existing customers retain free allowance twelve months',effectiveAt=iso(now-timedelta(days=1)))
 go('pricingchange',q,'financeapprove','finance1');go('pricingchange',q,'legalapprove','legal1')
 go('pricingchange',q,'recordnotice','legal1',noticeSentAt=iso(now-timedelta(days=31)),noticeEvidence='Fictional external notice archive')
 go('pricingchange',q,'makeeffective','finance1')
 # Schedule control and expired-LOI workflow.
 go('loi',l,'lapseloi','admin',False)
 check('run expiry schedule',s.post('/api/v1/acquisition/schedules/expireExclusivity/run',{},'admin'))
 import time
 for _ in range(30):
  if get('target',fid('target','tallyform'))['status']=='approved':break
  time.sleep(.2)
 assert get('loi',fid('loi','tallyform'))['status']=='lapsed'
 assert get('target',fid('target','tallyform'))['status']=='approved'
 assert get('loi',l)['status']=='active'
 go('loi',fid('loi','tallyform'),'lapseloi','admin',False)
 check('history accessible',s.get(path('workstream',auth)+'/history','integration2'))
 (h.WORK/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
 print(f'{len(checks)} checks passed. Evidence: {h.WORK}/checks.json',flush=True)
