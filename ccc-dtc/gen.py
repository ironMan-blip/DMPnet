#!/usr/bin/env python3
"""Generate CCC + DTC router configs and server/test sheet for DMPNet.
Usage: python3 gen.py A B LABPASS   (A = last 2 digits of Member 1 ID, 10 if 00; B = Member 2)
"""
import ipaddress as ip, sys, pathlib

A, B, PW = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
if A == 0:
    A = 10  # brief: 00 -> 10, applies to first octet only
assert 1 <= A <= 99 and 0 <= B <= 99
P = f"{A}.{B}"
a = lambda t, f: f"{P}.{t}.{f}"
NET = {  # name: (third.fourth, prefix) -- VLSM plan from the work-distribution PDF
    "DHQ": ("0.0", 23), "MOT": ("2.0", 24), "CCC": ("3.0", 25), "DTC": ("3.128", 26),
    "GUL": ("3.192", 26), "UTT": ("4.0", 27), "CCU": ("4.32", 28), "HUB": ("4.48", 29),
    "DHQ-CCC": ("4.56", 30), "CCC-MOT": ("4.60", 30), "MOT-DHQ": ("4.64", 30),
    "DTC-GUL": ("4.68", 30), "DTC-CCU": ("4.72", 30), "GUL-UTT": ("4.76", 30),
}
N = {k: ip.ip_network(f"{P}.{v[0]}/{v[1]}") for k, v in NET.items()}
mask = lambda k: str(N[k].netmask)
nid = lambda k: str(N[k].network_address)

# --- static route tables (name, next hop) ---
CCC_ROUTES = [("DTC", a(4, 50)), ("CCU", a(4, 50)), ("DTC-CCU", a(4, 50)), ("DTC-GUL", a(4, 50)),
              ("GUL", a(4, 51)), ("UTT", a(4, 51)), ("GUL-UTT", a(4, 51))]
DTC_ROUTES = [("DHQ", a(4, 49)), ("MOT", a(4, 49)), ("CCC", a(4, 49)), ("DHQ-CCC", a(4, 49)),
              ("CCC-MOT", a(4, 49)), ("MOT-DHQ", a(4, 49)), ("GUL", a(4, 51)), ("GUL-UTT", a(4, 51)),
              ("CCU", a(4, 74)),  # CCU is only reachable over g0/2, not the Hub
              ("UTT", a(4, 78))]  # recursive: resolves through the GUL-UTT route above

# --- self-checks: every non-connected network covered exactly once, nothing connected routed ---
CCC_CONN = {"CCC", "HUB", "DHQ-CCC", "CCC-MOT"}
DTC_CONN = {"DTC", "HUB", "DTC-GUL", "DTC-CCU"}
BEHIND = {"DTC", "GUL", "UTT", "CCU", "DTC-GUL", "DTC-CCU", "GUL-UTT"}
assert {n for n, _ in CCC_ROUTES} == BEHIND and len(CCC_ROUTES) == 7
assert {n for n, _ in DTC_ROUTES} == set(N) - DTC_CONN and len(DTC_ROUTES) == 10
assert not {n for n, _ in CCC_ROUTES} & CCC_CONN
assert all(nh != a(4, 70) and nh != a(4, 69) for _, nh in DTC_ROUTES), "Leased Line must not be used"
assert all(ip.ip_address(nh) in N["HUB"] or ip.ip_address(nh) in N["DTC-CCU"] or nh == a(4, 78)
           for _, nh in DTC_ROUTES + CCC_ROUTES)
ks = list(N)
assert not any(N[x].overlaps(N[y]) for i, x in enumerate(ks) for y in ks[i + 1:])

def routes(tbl):
    return "\n".join(f"ip route {nid(n)} {mask(n)} {nh}" for n, nh in tbl)

HARDEN = f"""\
! --- hardening (drop this block if your Packet Tracer rejects it) ---
service password-encryption
enable secret {PW}
no ip domain-lookup
ip domain-name dmp.gov.bd
username admin secret {PW}
crypto key generate rsa general-keys modulus 1024
ip ssh version 2
banner motd #Authorised DMP staff only#
line con 0
 password {PW}
 login
line vty 0 4
 login local
 transport input ssh
"""

CCC = f"""\
! CCC router - paste after: enable / configure terminal
hostname CCC
interface g0/0
 description CCC-LAN
 ip address {a(3,1)} {mask('CCC')}
 ip helper-address {a(4,62)}
 no shutdown
interface g0/1
 description Backbone-Hub
 ip address {a(4,49)} {mask('HUB')}
 no shutdown
interface s0/0/0
 description to-DHQ
 ip address {a(4,58)} {mask('DHQ-CCC')}
 no shutdown
interface s0/0/1
 description to-MOT
 ip address {a(4,61)} {mask('CCC-MOT')}
 no shutdown
interface g0/2
 shutdown
! clock rate 64000 on the serial ends that are DCE (look for the clock icon on the cable)
! 7 next-hop static routes to the DTC/GUL side
{routes(CCC_ROUTES)}
router rip
 version 2
 no auto-summary
 network {A}.0.0.0
 passive-interface default
 no passive-interface s0/0/0
 no passive-interface s0/0/1
 redistribute static metric 1
{HARDEN}end
write memory
"""

DTC = f"""\
! DTC router - paste after: enable / configure terminal
hostname DTC
interface g0/0
 description DTC-LAN
 ip address {a(3,129)} {mask('DTC')}
 no shutdown
interface g0/1
 description Backbone-Hub
 ip address {a(4,50)} {mask('HUB')}
 no shutdown
interface g0/2
 description to-CCU (crossover cable to CCU g0/1)
 ip address {a(4,73)} {mask('DTC-CCU')}
 no shutdown
interface s0/0/0
 description Leased-Line-to-GUL
 ip address {a(4,69)} {mask('DTC-GUL')}
 no shutdown
interface s0/0/1
 shutdown
! clock rate 64000 on s0/0/0 only if this end is DCE
! 10 next-hop static routes; none use the Leased Line; last one is the recursive route to UTT LAN
{routes(DTC_ROUTES)}
{HARDEN}end
write memory
"""

SHEET = f"""\
# CCC + DTC: server, host and test sheet (base network {P}.0.0/16)

## DTC servers (all: mask {mask('DTC')}, gateway {a(3,129)}, DNS {a(3,130)})
| Device | IP | Services |
|---|---|---|
| DNS | {a(3,130)} | DNS **On**; everything else Off |
| Web | {a(3,131)} | HTTP **On**; everything else Off; edit index.html to `Dhaka Metropolitan Police Portal Online` |
| DHCP | {a(3,132)} | DHCP **On**; everything else Off |
| Printer | {a(3,133)} | static, gateway {a(3,129)} |

DNS A records: `www.portal.dmp.gov.bd` -> {a(3,131)}, `mail.dmp.gov.bd` -> {a(0,3)}, `mail.motijheel.gov.bd` -> {a(2,2)}
(if cross-domain mail fails later, also add `dmp.gov.bd` -> {a(0,3)} and `motijheel.gov.bd` -> {a(2,2)})

## DHCP pools on {a(3,132)} (edit serverPool into the first one; DNS {a(3,130)} in all)
| Pool | Gateway | Start IP | Mask | Max users |
|---|---|---|---|---|
| DTC | {a(3,129)} | {a(3,138)} | {mask('DTC')} | 53 |
| GUL | {a(3,193)} | {a(3,202)} | {mask('GUL')} | 53 |
| CCU | {a(4,33)} | {a(4,42)} | {mask('CCU')} | 5 |

## CCC LAN
Printer {a(3,2)} / {mask('CCC')} / gw {a(3,1)} / DNS {a(3,130)}. Both PCs DHCP (use temporary static IPs until MOT's pool exists, then set back to DHCP).

## Cabling / ports
CCC: g0/0 LAN switch, g0/1 hub switch, s0/0/0 DHQ, s0/0/1 MOT.  DTC: g0/0 LAN switch, g0/1 hub switch, g0/2 CCU g0/1 (**crossover**), s0/0/0 GUL (Leased Line).
Insert HWIC-2T with the router powered off.

## Ask teammates
- MOT: `ip dhcp excluded-address {a(3,1)} {a(3,9)}` / `ip dhcp pool CCC` / `network {nid('CCC')} {mask('CCC')}` / `default-router {a(3,1)}` / `dns-server {a(3,130)}`
- GUL: `ip helper-address {a(3,132)}` on g0/0; routes to everything; link {a(4,78)} up (DTC's recursive route needs it)
- CCU: `ip helper-address {a(3,132)}` on g0/0; `ip route 0.0.0.0 0.0.0.0 {a(4,73)}`
- DHQ/MOT: RIPv2 with `no auto-summary`; all DHCP pools hand out DNS {a(3,130)}
- Everyone: agree port map (CCC s0/0/0=DHQ, s0/0/1=MOT; DTC s0/0/0=GUL) and the lab password

## Tests
Local (before merge; plug a dummy device into DTC g0/2 so the CCU route installs):
- CCC `show ip route`: 7 `S`. DTC `show ip route`: 10 `S`, UTT route via {a(4,78)} recursive.
- DTC PC: `ipconfig` gives {a(3,138)}+, `ping {a(3,130)}`, browser `www.portal.dmp.gov.bd`.
After merge: `traceroute {a(4,1)}` from DTC goes via {a(4,51)}; web page opens by name from a PC in all 7 units; ping twice (first ping hits ARP).
"""

out = pathlib.Path(__file__).parent
(out / "CCC.txt").write_text(CCC)
(out / "DTC.txt").write_text(DTC)
(out / "SERVERS_AND_TESTS.md").write_text(SHEET)
print(f"wrote CCC.txt DTC.txt SERVERS_AND_TESTS.md for {P}.0.0/16")
