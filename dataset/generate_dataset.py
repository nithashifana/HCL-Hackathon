import csv, random
from datetime import datetime, timedelta
from pathlib import Path
from collections import Counter

# Each line: exact subcategory | affected service | reported symptom | possible cause | historical resolution
TAXONOMY = {
'C01': ('Access & Authentication','Identity Support', '''Password reset|Company account|forgot my password|Password forgotten|Verify identity and guide user through approved password reset
Account locked|Directory service|account locked after login attempts|Repeated failed authentication|Verify identity and unlock via approved workflow
Login failure|SSO portal|sign-in fails despite entering credentials|Stale authentication session|Check account status and refresh SSO session
MFA failure|Authenticator|verification prompt never arrives|Authenticator registration mismatch|Verify identity and re-register MFA through approved process
Permission denied|Shared resource|access denied to assigned resource|Missing approved role|Check entitlement and request authorized role assignment
Access request|Business portal|need access to a new work resource|Entitlement not provisioned|Route request to resource owner for approval and provisioning'''),
'C02': ('Network & Connectivity','Network Support', '''VPN failure|VPN|VPN rejects login after password change|Outdated cached VPN credentials|Verify account access and refresh saved VPN credentials
Wi-Fi failure|Corporate Wi-Fi|wireless connection keeps dropping|Weak access point coverage|Check signal and arrange access point review
DNS issue|DNS|hostnames fail but IP addresses respond|Incorrect DNS resolver|Check approved resolver settings and refresh DNS cache
Slow network|Corporate network|network transfers are unusually slow|Congested network link|Check utilization and escalate congestion to network team
LAN failure|Ethernet|wired connection shows no link|Loose Ethernet cable|Inspect cable and port and retest link
Internet outage|Internet gateway|external websites unreachable across office|Upstream provider interruption|Check gateway and provider status and escalate outage'''),
'C03': ('Application Issues','Application Support', '''Application crash|Desktop application|app closes unexpectedly during launch|Corrupted user configuration|Back up settings and repair application profile
Performance issue|Business application|application responds slowly during normal work|Resource contention|Review resource metrics and escalate capacity issue
Loading failure|Web application|page remains stuck on loading screen|Stale browser cache|Test approved browser session and clear site cache
Functional error|Business workflow|save action returns unexpected validation error|Invalid input mapping|Review validation logs and correct approved input mapping
Integration failure|Integration API|records fail to synchronize between systems|Expired integration credential|Review integration logs and request authorized credential renewal
Application unavailable|Business portal|application returns service unavailable|Application service stopped|Check service health and escalate authorized restoration'''),
'C04': ('Hardware Issues','Hardware Support', '''Laptop failure|Laptop|laptop does not start when power button pressed|Faulty power adapter|Test approved compatible adapter and arrange hardware diagnosis
Printer issue|Office printer|print jobs remain queued|Stalled print queue|Check printer status and clear stalled jobs using approved procedure
Monitor issue|External monitor|monitor displays no signal|Loose display cable|Reconnect display cable and verify input selection
Keyboard/mouse issue|Input device|keyboard or mouse stops responding|Faulty peripheral connection|Check connection and test approved replacement peripheral
Battery failure|Laptop battery|battery drains rapidly even when idle|Degraded battery cells|Check battery health and arrange authorized replacement
Disk failure|Local disk|disk reports repeated read errors|Failing storage device|Preserve accessible data and arrange storage diagnostics and replacement'''),
'C05': ('Email & Collaboration','Messaging Support', '''Email sending failure|Outlook|outgoing messages remain in outbox|Mail transport connectivity issue|Check connection and mail service status before retrying
Email receiving failure|Exchange|incoming messages are not appearing|Incorrect inbox rule|Review inbox rules and message trace with authorization
Mailbox quota|Exchange mailbox|mailbox reports storage limit exceeded|Mailbox quota reached|Review storage and archive eligible messages
Synchronization failure|Outlook|desktop mailbox differs from webmail|Corrupted local mail profile|Verify webmail and repair local profile
Teams issue|Microsoft Teams|meeting audio fails to connect|Incorrect audio device selection|Verify device permissions and select approved audio device
Calendar issue|Exchange calendar|meeting updates do not appear|Calendar synchronization delay|Check web calendar and refresh synchronization'''),
'C06': ('Software & Configuration','Desktop Support', '''Installation failure|Software installer|approved installer stops before completion|Missing prerequisite|Verify and install approved prerequisites before retrying
Update failure|Update service|software update repeatedly fails|Insufficient temporary disk space|Check available space and retry approved update
Licensing issue|Licensed application|application reports license unavailable|License entitlement expired|Verify entitlement and request license renewal
Configuration error|Application settings|application fails after settings change|Invalid configuration value|Compare settings with approved baseline and restore valid configuration
Driver issue|Device driver|device stops working after driver update|Incompatible driver version|Use approved compatible driver through support workflow
Compatibility issue|Desktop software|application fails on new operating system|Unsupported software version|Check compatibility matrix and arrange supported version'''),
'C07': ('Security Incidents','Security Operations', '''Phishing|Email security|unexpected message requests login credentials|Suspected phishing attempt|Do not interact and report through approved security channel
Malware|Endpoint protection|security tool detects suspicious executable|Suspected malicious file|Escalate to security team for controlled investigation
Suspicious login|Identity monitoring|unrecognized sign-in notification appears|Possible compromised credentials|Report alert and verify activity through security team
Unauthorized access|Access monitoring|unapproved user appears in resource access log|Possible unauthorized entitlement|Preserve evidence and escalate for access review
Data exposure|Data protection|restricted document appears accessible to unintended users|Incorrect sharing permission|Report exposure and request authorized containment
Endpoint security alert|Endpoint monitoring|endpoint security agent reports abnormal activity|Potential policy violation|Preserve alert details and route to security operations'''),
'C08': ('Database & Storage','Database and Storage Support', '''Database connection failure|SQL database|application cannot connect to database|Connection pool exhaustion|Review connection metrics and escalate authorized remediation
Query performance|SQL database|database reports take unusually long|Inefficient query plan|Review execution plan and request approved optimization
Storage full|Shared storage|file writes fail due to lack of space|Storage quota exhausted|Review capacity and request approved cleanup or expansion
Backup failure|Backup service|scheduled backup reports unsuccessful completion|Backup destination unavailable|Check backup logs and destination availability then retry approved job
Data recovery|Backup service|need to restore accidentally deleted work files|Accidental deletion|Verify restore authorization and recover from approved backup
File access failure|Shared file storage|shared files cannot be opened despite valid access|File service connectivity fault|Check file service health and escalate storage connectivity issue''')}

OPENERS = ['User reports','Employee noticed','Support request:','During normal work,','Helpdesk received a report:','Observed issue:','Please investigate:','Work is affected because']
CONTEXTS = ['Issue started this morning.','Issue occurred after a restart.','The problem persists after retrying.','First observed during routine work.','The issue was reported during business hours.','No additional diagnostics were supplied.','The user requested assistance.','The problem is preventing a routine task.']
DETAILS = ['Please review the incident.','Further diagnosis is needed.','The issue has been logged for support.','User requests guidance.','Awaiting support review.','Please confirm the cause.','Support follow-up is requested.','The symptom was reported to the helpdesk.']

def generate_dataset(total=2000, seed=42):
    rng=random.Random(seed); rows=[]
    for ci,(cid,(category,group,raw)) in enumerate(TAXONOMY.items()):
        count=total//len(TAXONOMY)+(ci<total%len(TAXONOMY))
        scenarios=[s.split('|') for s in raw.splitlines()]
        for si,(sub,service,symptom,cause,resolution) in enumerate(scenarios):
            n=count//len(scenarios)+(si<count%len(scenarios))
            variants=[(a,b,c) for a in OPENERS for b in CONTEXTS for c in DETAILS]; rng.shuffle(variants)
            for j in range(n):
                a,b,c=variants[j%len(variants)]
                impact=rng.choices(['Individual','Department','Organization'],[70,25,5])[0]
                if cid=='C04' and sub!='Printer issue': impact='Individual'
                urgency=rng.choices(['Low','Medium','High'],[25,45,30])[0]
                score={'Individual':1,'Department':2,'Organization':3}[impact]+{'Low':1,'Medium':2,'High':3}[urgency]
                priority='P1' if score==6 else 'P2' if score==5 else 'P3' if score>=3 else 'P4'
                created=datetime(2025,1,1)+timedelta(minutes=rng.randrange(365*24*60))
                duration=rng.randint(15,180); resolved=created+timedelta(minutes=duration)
                rows.append(dict(category_id=cid,category=category,subcategory=sub,title=symptom.capitalize(),description=f'{a} {symptom}. {b} {c}',affected_service=service,error_code='',impact=impact,urgency=urgency,priority=priority,environment='Corporate' if cid in ('C01','C04','C05','C07') else rng.choice(['Corporate','Production','Testing']),assignment_group=group,root_cause=cause,resolution=resolution,status='Resolved',created_at=created.isoformat(sep=' '),resolved_at=resolved.isoformat(sep=' '),resolution_time_minutes=duration,scenario_id=f'{cid}-S{si+1:02d}',data_source='Synthetic'))
    rng.shuffle(rows)
    return [dict(ticket_id=f'INC-{i+1:05d}',**r) for i,r in enumerate(rows)]

def main():
    rows=generate_dataset(); output=Path(__file__).resolve().parent/'it_tickets.csv'
    assert len(rows)==2000 and len({r['ticket_id'] for r in rows})==2000
    assert len({(r['category_id'],r['subcategory']) for r in rows})==48
    assert len({r['description'] for r in rows})==2000
    with output.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    print('Saved:',output); print('Category counts:',Counter(r['category_id'] for r in rows)); print('Priority counts:',Counter(r['priority'] for r in rows)); print('Columns:',len(rows[0]))

if __name__=='__main__': main()
