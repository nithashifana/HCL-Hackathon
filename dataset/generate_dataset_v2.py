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


# Additional independent root-cause scenarios, keyed by exact subcategory.
EXTRA = {}
for line in 'Password reset|password reset link has expired|Expired reset token|Verify identity and issue a fresh approved reset link|\nAccount locked|account locks again immediately after unlock|Background client retries old credentials|Identify stale client credentials and follow approved unlock workflow|\nLogin failure|sign-in page returns invalid credentials after password update|Password synchronization delay|Verify account status and check identity synchronization|\nMFA failure|authenticator rejects time-based verification codes|Device clock out of sync|Verify device time and retry approved authentication|\nPermission denied|shared portal returns forbidden after role change|Role propagation delay|Verify approved entitlement and check role propagation|HTTP 403\nAccess request|new project requires access to a restricted folder|New project entitlement required|Obtain owner approval and provision least privilege|\nVPN failure|VPN tunnel times out before authentication|Unreachable VPN gateway|Check gateway status and network reachability|\nWi-Fi failure|wireless network connects but cannot obtain an IP address|DHCP lease allocation failure|Check DHCP availability and renew the lease|\nDNS issue|internal hostname returns a nonexistent domain response|Missing DNS record|Verify hostname and escalate DNS record correction|NXDOMAIN\nSlow network|file transfers slow down while packet loss rises|Faulty network link|Check link errors and escalate physical link inspection|\nLAN failure|Ethernet link is active but no address is assigned|DHCP scope exhausted|Check DHCP scope utilization and escalate capacity issue|\nInternet outage|office browsers cannot reach external sites after gateway alert|Gateway routing failure|Review gateway health and escalate routing restoration|\nApplication crash|application terminates when opening a particular report|Defective report component|Collect crash logs and escalate component repair|\nPerformance issue|application slows during report execution|Expensive backend query|Review request traces and escalate query optimization|\nLoading failure|web page waits until gateway timeout|Backend response timeout|Check upstream service latency and escalate|HTTP 504\nFunctional error|checkout form rejects a valid required field|Application validation defect|Capture reproduction steps and escalate defect|\nIntegration failure|API synchronization requests return unauthorized|Invalid integration token|Verify integration authentication and request approved renewal|HTTP 401\nApplication unavailable|portal returns service unavailable during peak traffic|Service capacity exhausted|Review service capacity and escalate restoration|HTTP 503\nLaptop failure|laptop powers on but cannot finish startup|Boot storage fault|Run approved boot diagnostics and preserve data|\nPrinter issue|printer stops mid-job and reports jammed paper|Paper obstruction|Follow device instructions to clear paper safely|PAPER_JAM\nMonitor issue|external screen flickers at selected refresh rate|Unsupported display mode|Choose a supported display mode and test|\nKeyboard/mouse issue|wireless mouse disconnects when battery indicator is low|Depleted peripheral battery|Replace or recharge approved battery and retest|\nBattery failure|laptop battery will not charge with connected adapter|Charging adapter fault|Test approved adapter and escalate charging diagnostics|\nDisk failure|drive disappears intermittently during file access|Storage controller fault|Preserve data and arrange approved controller diagnostics|\nEmail sending failure|outgoing message rejected because attachment exceeds limit|Attachment size restriction|Use approved file sharing and resend|SMTP 552\nEmail receiving failure|expected messages appear in quarantine instead of inbox|Mail filtering policy|Request authorized quarantine review|\nMailbox quota|mailbox rejects messages after storage warning|Quota exceeded|Archive eligible mail or request approved quota adjustment|SMTP 552\nSynchronization failure|mail client stops updating after account password change|Stale mail credentials|Refresh approved account credentials and verify sync|\nTeams issue|meeting participants cannot see camera feed|Camera permission disabled|Review camera permissions and select approved device|\nCalendar issue|meeting invitation shows incorrect local time|Calendar time zone mismatch|Verify calendar time zone and resend update if needed|\nInstallation failure|installer reports insufficient access to installation directory|Missing installation privileges|Request approved installation through support|ACCESS_DENIED\nUpdate failure|update download repeatedly stops with connection timeout|Update server unreachable|Verify update connectivity and retry approved update|\nLicensing issue|licensed app reports all seats in use|Concurrent license pool exhausted|Check license allocation and request available seat|\nConfiguration error|service refuses to start after invalid port setting|Invalid port configuration|Compare approved configuration and request correction|\nDriver issue|new peripheral appears as unknown device|Missing compatible driver|Install approved compatible driver through support|\nCompatibility issue|legacy app fails after runtime upgrade|Unsupported runtime version|Verify supported runtime and arrange approved upgrade|\nPhishing|message asks employee to scan an unexpected login QR code|Suspected credential phishing|Avoid interaction and report to security operations|\nMalware|endpoint alert reports suspicious script execution|Suspected malicious script|Preserve alert and escalate controlled security investigation|\nSuspicious login|identity alert shows unfamiliar location and device|Potential account compromise|Verify activity through security and follow incident procedure|\nUnauthorized access|audit log shows unexpected privileged role assignment|Unapproved privilege change|Preserve logs and escalate entitlement investigation|\nData exposure|sensitive file has a public sharing link|Excessive link permissions|Report exposure and request authorized restriction|\nEndpoint security alert|endpoint agent reports protection disabled unexpectedly|Security control disruption|Preserve alert and escalate to security operations|\nDatabase connection failure|database client reports connection refused|Database listener unavailable|Review listener health and escalate service restoration|SQLSTATE 08001\nQuery performance|SQL requests wait behind long-running transaction|Lock contention|Review blocking sessions and escalate approved remediation|\nStorage full|application cannot write files because filesystem is full|Filesystem capacity exhausted|Review disk usage and request approved cleanup|ENOSPC\nBackup failure|backup job stops after authentication rejection|Expired backup service credential|Review job logs and request authorized credential renewal|\nData recovery|file overwritten with incorrect version|Accidental overwrite|Verify restore approval and recover approved previous version|\nFile access failure|file share reports access denied after permission change|Share permission mismatch|Verify entitlement and request authorized permission correction|ACCESS_DENIED'.splitlines():
    sub, symptom, cause, resolution, code = line.split("|")
    EXTRA[sub] = (symptom, cause, resolution, code)

BASE_CODES = {"Application unavailable": "HTTP 503", "Permission denied": "ACCESS_DENIED", "Storage full": "ENOSPC", "Mailbox quota": "QUOTA_EXCEEDED"}
OPENERS = ["User reports", "Employee noticed", "Helpdesk report:", "Please investigate:"]
CONTEXTS = ["First noticed this morning.", "The issue persists after retrying.", "Reported during business hours.", "The user needs assistance.", "The issue is interrupting work.", "No further diagnostics supplied.", "Reported during a scheduled task.", "The user requests troubleshooting."]
DETAILS = ["Please check the issue.", "Support review requested.", "Further diagnosis needed."]
PRIORITY_TARGETS = {"P1": 200, "P2": 400, "P3": 800, "P4": 600}

def priority_for(impact, urgency):
    score = {"Individual":1,"Department":2,"Organization":3}[impact] + {"Low":1,"Medium":2,"High":3}[urgency]
    return "P1" if score == 6 else "P2" if score == 5 else "P3" if score >= 3 else "P4"

def generate_dataset(total=2000, seed=42):
    if total != 2000:
        raise ValueError("This version uses fixed quotas for 2,000 tickets.")
    rng = random.Random(seed)
    rows = []
    for cid,(category,group,raw) in TAXONOMY.items():
        for si,line in enumerate(raw.splitlines()):
            sub,service,symptom,cause,resolution = line.split("|")
            n = 42 if si < 4 else 41
            scenarios = [(symptom,cause,resolution,BASE_CODES.get(sub,"")), EXTRA[sub]]
            for k,(symptom,cause,resolution,code) in enumerate(scenarios):
                variants = [(a,b,c) for a in OPENERS for b in CONTEXTS for c in DETAILS]
                rng.shuffle(variants)
                for j in range(n//2 + (k == 0 and n%2 == 1)):
                    a,b,c = variants[j]
                    created = datetime(2025,1,1)+timedelta(minutes=rng.randrange(365*24*60))
                    duration = rng.randint(15,180)
                    # Code is optional, even when a scenario can produce one.
                    reported_code = code if code and rng.random() < .75 else ""
                    description = f"{a} {symptom}. {b} {c}"
                    if reported_code:
                        description += f" Reported error: {reported_code}."
                    rows.append(dict(category_id=cid,category=category,subcategory=sub,title=symptom.capitalize(),description=description,affected_service=service,error_code=reported_code,impact="",urgency="",priority="",environment="Corporate" if cid in ("C01","C04","C05","C07") else rng.choice(["Corporate","Production","Testing"]),assignment_group=group,root_cause=cause,resolution=resolution,status="Resolved",created_at=created.isoformat(sep=" "),resolved_at=(created+timedelta(minutes=duration)).isoformat(sep=" "),resolution_time_minutes=duration,scenario_id=f"{cid}-S{si+1:02d}-R{k+1:02d}",data_source="Synthetic"))
    # Allocate high priorities only to plausible shared-service or security incidents.
    eligible = [r for r in rows if r["category_id"] in ("C02","C03","C07","C08") and r["subcategory"] not in ("Data recovery","Wi-Fi failure","LAN failure","File access failure")]
    rng.shuffle(eligible)
    for priority in ("P1","P2"):
        for _ in range(PRIORITY_TARGETS[priority]):
            r = eligible.pop()
            r["priority"] = priority
            r["impact"],r["urgency"] = ("Organization","High") if priority == "P1" else rng.choice([("Department","High"),("Organization","Medium")])
    remaining = [r for r in rows if not r["priority"]]
    rng.shuffle(remaining)
    for i,r in enumerate(remaining):
        r["priority"] = "P3" if i < PRIORITY_TARGETS["P3"] else "P4"
        r["impact"],r["urgency"] = rng.choice([("Individual","Medium"),("Individual","High")]) if r["priority"] == "P3" else ("Individual","Low")
    rng.shuffle(rows)
    return [dict(ticket_id=f"INC-{i+1:05d}",**r) for i,r in enumerate(rows)]

def main():
    rows=generate_dataset()
    output=Path(__file__).resolve().parent/"it_tickets_v2.csv"
    assert len(rows)==2000 and len({r["ticket_id"] for r in rows})==2000
    assert len({r["description"] for r in rows})==2000
    assert len({r["scenario_id"] for r in rows})==96
    assert set(Counter(r["category_id"] for r in rows).values())=={250}
    assert Counter(r["priority"] for r in rows)==PRIORITY_TARGETS
    assert all(priority_for(r["impact"],r["urgency"])==r["priority"] for r in rows)
    assert all((datetime.fromisoformat(r["resolved_at"])-datetime.fromisoformat(r["created_at"])).total_seconds()/60==r["resolution_time_minutes"] for r in rows)
    with output.open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    print("Saved:",output)
    print("Rows:",len(rows),"Columns:",len(rows[0]))
    print("Categories:",Counter(r["category_id"] for r in rows))
    print("Priorities:",Counter(r["priority"] for r in rows))
    print("Scenarios:",len({r["scenario_id"] for r in rows}))
    print("Tickets with error codes:",sum(bool(r["error_code"]) for r in rows))
    print("Basic validation passed.")

if __name__=="__main__": main()
