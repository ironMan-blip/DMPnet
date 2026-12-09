#!/usr/bin/env python3
"""Generate all seven DMPNet router configs and the server/host/test sheet.
Usage: python3 gen.py A B   (A = last 2 digits of Member 1 ID, 10 if 00; B = Member 2)
"""
import ipaddress as ip, sys, pathlib

A, B = int(sys.argv[1]), int(sys.argv[2])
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
              ("CCU", a(4, 74)),  # CCU is only reachable over s0/3/1, not the Hub
              ("UTT", a(4, 78))]  # recursive: resolves through the GUL-UTT route above
GUL_ROUTES = [("DHQ", a(4, 49)), ("MOT", a(4, 49)), ("CCC", a(4, 49)), ("DHQ-CCC", a(4, 49)),
              ("CCC-MOT", a(4, 49)), ("MOT-DHQ", a(4, 49)), ("CCU", a(4, 50)), ("DTC-CCU", a(4, 50)),
              ("UTT", a(4, 78)),
              ("DTC", a(4, 69)),  # primary over the Leased Line (only route allowed on it)
              ("DTC", a(4, 50), 150)]  # floating backup via the Hub, installs when s0/3/0 goes down
UTT_CONN = {"UTT", "GUL-UTT"}
UTT_ROUTES = [(n, "Serial0/3/0") for n in N if n not in UTT_CONN]  # exit-interface only, no next-hop IP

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
GUL_CONN = {"GUL", "HUB", "DTC-GUL", "GUL-UTT"}
assert {r[0] for r in GUL_ROUTES} == set(N) - GUL_CONN and len(GUL_ROUTES) == 11
assert [r for r in GUL_ROUTES if r[1] == a(4, 69)] == [("DTC", a(4, 69))], "only DTC LAN primary on Leased Line"
assert [r for r in GUL_ROUTES if len(r) == 3] == [("DTC", a(4, 50), 150)]
assert all(ip.ip_address(r[1]) in N["HUB"] or r[1] in (a(4, 69), a(4, 78)) for r in GUL_ROUTES)
assert len(UTT_ROUTES) == 12 and all(nh == "Serial0/3/0" for _, nh in UTT_ROUTES)
ks = list(N)
assert not any(N[x].overlaps(N[y]) for i, x in enumerate(ks) for y in ks[i + 1:])

# --- end hosts: DHCP pools start at offset .10 and run to the last usable address ---
def pool(lan):
    start = N[lan].network_address + 10
    return (lan, str(N[lan].network_address + 1), str(start), mask(lan), int(N[lan].broadcast_address - 1) - int(start) + 1)
POOLS = {"DHQ-DHCP": [pool("DHQ"), pool("UTT")], "DTC-DHCP": [pool("DTC"), pool("GUL"), pool("CCU")],
         "MOT router": [pool("MOT"), pool("CCC")]}
STATIC = {  # device: (ip, LAN) -- servers and printers; everything uses DNS .3.130
    "DHQ-DHCP": (a(0, 2), "DHQ"), "mail.dmp.gov.bd": (a(0, 3), "DHQ"), "DHQ-PRN": (a(0, 4), "DHQ"),
    "mail.motijheel.gov.bd": (a(2, 2), "MOT"), "MOT-PRN": (a(2, 3), "MOT"), "CCC-PRN": (a(3, 2), "CCC"),
    "DNS": (a(3, 130), "DTC"), "WEB": (a(3, 131), "DTC"), "DTC-DHCP": (a(3, 132), "DTC"), "DTC-PRN": (a(3, 133), "DTC"),
    "GUL-PRN": (a(3, 194), "GUL"), "UTT-PRN": (a(4, 2), "UTT"), "CCU-PRN": (a(4, 34), "CCU")}
DNS_A = {"www.portal.dmp.gov.bd": a(3, 131), "mail.dmp.gov.bd": a(0, 3), "mail.motijheel.gov.bd": a(2, 2),
         "dmp.gov.bd": a(0, 3), "motijheel.gov.bd": a(2, 2)}  # bare domains: SMTP forwarding between the two servers
MAIL = {"dmp.gov.bd": ["commissioner1", "commissioner2"], "motijheel.gov.bd": ["officer1", "officer2"]}
MAIL_PASSWORD = "cisco"  # lab-only test password for every mail account
MAIL_CLIENTS = {"DHQ-PC1": "commissioner1@dmp.gov.bd", "DHQ-PC2": "commissioner2@dmp.gov.bd",
                "MOT-PC1": "officer1@motijheel.gov.bd", "MOT-PC2": "officer2@motijheel.gov.bd"}
assert all(ip.ip_address(v[0]) in N[v[1]] for v in STATIC.values())
assert not {ip.ip_address(v[0]) for v in STATIC.values()} & {ip.ip_address(p[2]) + i for ps in POOLS.values() for p in ps for i in range(p[4])}

def routes(tbl):
    return "\n".join(f"ip route {nid(r[0])} {mask(r[0])} {r[1]}" + (f" {r[2]}" if len(r) > 2 else "")
                     for r in tbl)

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
interface s0/3/0
 description to-DHQ
 ip address {a(4,58)} {mask('DHQ-CCC')}
 no shutdown
interface s0/3/1
 description to-MOT
 ip address {a(4,61)} {mask('CCC-MOT')}
 no shutdown
interface g0/2
 shutdown
! CCC s0/3/1 (to MOT) is DCE: clock rate already set in the pkt
! 7 next-hop static routes to the DTC/GUL side
{routes(CCC_ROUTES)}
router rip
 version 2
 no auto-summary
 network {A}.0.0.0
 passive-interface default
 no passive-interface s0/3/0
 no passive-interface s0/3/1
 redistribute static metric 1
end
write memory
"""

DTC = f"""\
! DTC router - paste after: enable / configure terminal
hostname DTC
interface g0/0
 ip address {a(3,129)} {mask('DTC')}
 no shutdown
interface g0/1
 ip address {a(4,50)} {mask('HUB')}
 no shutdown
interface s0/3/0
 ip address {a(4,69)} {mask('DTC-GUL')}
 clock rate 2000000
 no shutdown
interface s0/3/1
 ip address {a(4,73)} {mask('DTC-CCU')}
 no shutdown
! 10 next-hop static routes; none use the Leased Line; last one is the recursive route to UTT LAN
{routes(DTC_ROUTES)}
end
write memory
"""

GUL = f"""\
! GUL router - paste after: enable / configure terminal
hostname GUL
interface g0/0
 ip address {a(3,193)} {mask('GUL')}
 ip helper-address {a(3,132)}
 no shutdown
interface g0/1
 ip address {a(4,51)} {mask('HUB')}
 no shutdown
interface s0/3/0
 ip address {a(4,70)} {mask('DTC-GUL')}
 no shutdown
interface s0/3/1
 ip address {a(4,77)} {mask('GUL-UTT')}
 clock rate 2000000
 no shutdown
! next-hop static routes, no default route; DTC LAN: primary over the Leased Line + floating backup via the Hub (AD 150)
{routes(GUL_ROUTES)}
end
write memory
"""

DHQ = f"""\
! DHQ router - paste after: enable / configure terminal
hostname DHQ
interface g0/0
 description DHQ-LAN
 ip address {a(0,1)} {mask('DHQ')}
 no shutdown
interface s0/3/0
 description to-CCC
 ip address {a(4,57)} {mask('DHQ-CCC')}
 clock rate 2000000
 no shutdown
interface s0/3/1
 description to-MOT
 ip address {a(4,66)} {mask('MOT-DHQ')}
 no shutdown
! RIPv2 only, no static routes; DHQ LAN DHCP comes from the DHQ-DHCP server on the same LAN
router rip
 version 2
 no auto-summary
 network {A}.0.0.0
end
write memory
"""

def dhcp_pool(p):
    lan, gw, start, msk, _ = p
    return (f"ip dhcp excluded-address {N[lan].network_address + 1} {ip.ip_address(start) - 1}\n"
            f"ip dhcp pool {lan}-LAN\n network {nid(lan)} {msk}\n default-router {gw}\n dns-server {a(3,130)}")

MOT = f"""\
! MOT router - paste after: enable / configure terminal
hostname MOT
interface g0/0
 description MOT-LAN
 ip address {a(2,1)} {mask('MOT')}
 no shutdown
interface s0/3/0
 description to-CCC
 ip address {a(4,62)} {mask('CCC-MOT')}
 no shutdown
interface s0/3/1
 description to-DHQ
 ip address {a(4,65)} {mask('MOT-DHQ')}
 clock rate 2000000
 no shutdown
! router DHCP for MOT LAN and (relayed by CCC) CCC LAN; first 9 addresses kept for static devices
{chr(10).join(dhcp_pool(p) for p in POOLS["MOT router"])}
router rip
 version 2
 no auto-summary
 network {A}.0.0.0
end
write memory
"""

CCU = f"""\
! CCU router - paste after: enable / configure terminal
hostname CCU
interface g0/0
 description CCU-LAN
 ip address {a(4,33)} {mask('CCU')}
 ip helper-address {a(3,132)}
 no shutdown
interface s0/3/1
 description to-DTC
 ip address {a(4,74)} {mask('DTC-CCU')}
 clock rate 2000000
 no shutdown
! one default static route via DTC
ip route 0.0.0.0 0.0.0.0 {a(4,73)}
end
write memory
"""

UTT = f"""\
! UTT router - paste after: enable / configure terminal
hostname UTT
interface g0/0
 description UTT-LAN
 ip address {a(4,1)} {mask('UTT')}
 ip helper-address {a(0,2)}
 no shutdown
interface s0/3/0
 description to-GUL
 ip address {a(4,78)} {mask('GUL-UTT')}
 no shutdown
! exit-interface static routes only (no next-hop IP), one per remote network
{routes(UTT_ROUTES)}
end
write memory
"""

row = lambda d: f"| {d} | {STATIC[d][0]} | {mask(STATIC[d][1])} | {N[STATIC[d][1]].network_address + 1} |"
pools = lambda srv: "\n".join(f"| {p[0]} | {p[1]} | {p[2]} | {p[3]} | {p[4]} |" for p in POOLS[srv])

SHEET = f"""\
# DMPNet: server, host and test sheet (base network {P}.0.0/16)

Every static device and every DHCP pool uses DNS {a(3,130)}. PCs use DHCP. Lab-only mail password for every account: `{MAIL_PASSWORD}`.

## Static devices (servers and printers)
| Device | IP | Mask | Gateway |
|---|---|---|---|
{chr(10).join(row(d) for d in STATIC)}

## Services
| Server | Services On (everything else Off) |
|---|---|
| DNS | DNS |
| WEB | HTTP + HTTPS; index.html = `Dhaka Metropolitan Police Portal Online` |
| DHQ-DHCP, DTC-DHCP | DHCP |
| mail.dmp.gov.bd | SMTP + POP3, domain `dmp.gov.bd`, users {", ".join(MAIL["dmp.gov.bd"])} |
| mail.motijheel.gov.bd | SMTP + POP3, domain `motijheel.gov.bd`, users {", ".join(MAIL["motijheel.gov.bd"])} |

DNS A records: {", ".join(f"`{k}` -> {v}" for k, v in DNS_A.items())}

Mail clients (PC > Desktop > Email; incoming and outgoing server = the domain's `mail.` name):
{chr(10).join(f"- {pc}: `{addr}`" for pc, addr in MAIL_CLIENTS.items())}

## DHCP pools (DNS {a(3,130)} in all)
DHQ-DHCP server {a(0,2)} (serverPool is the first row; UTT is relayed by UTT's helper):
| Pool | Gateway | Start IP | Mask | Max users |
|---|---|---|---|---|
{pools("DHQ-DHCP")}

DTC-DHCP server {a(3,132)} (serverPool is the first row; GUL and CCU are relayed):
| Pool | Gateway | Start IP | Mask | Max users |
|---|---|---|---|---|
{pools("DTC-DHCP")}

MOT router (`ip dhcp pool`, see MOT.txt; CCC is relayed by CCC's helper to {a(4,62)}):
| Pool | Gateway | Start IP | Mask | Max users |
|---|---|---|---|---|
{pools("MOT router")}

## Cabling / ports
DTC: g0/0 LAN switch, g0/1 hub switch, s0/3/0 GUL s0/3/0 (Leased Line, DTC is DCE), s0/3/1 CCU s0/3/1 (serial, CCU is DCE).
GUL: g0/0 LAN switch, g0/1 hub switch, s0/3/0 DTC (Leased Line, DTE), s0/3/1 UTT s0/3/0 (GUL is DCE).

## Tests
- DTC `show ip route`: 10 `S`, UTT LAN via {a(4,78)} (recursive, resolved through {a(4,51)}).
- GUL `show ip route`: 10 `S`, DTC LAN via {a(4,69)} (the AD 150 route stays out of the table while the Leased Line is up).
- UTT `show ip route`: 12 `S ... is directly connected, Serial0/3/0`. CCU: `S* 0.0.0.0/0 [1/0] via {a(4,73)}`.
- DHQ / MOT `show ip route`: the 7 DTC/GUL-side networks as `R` (redistributed by CCC).
- DTC PC: `ipconfig` gives {a(3,138)}+, `ping {a(3,130)}`, browser `www.portal.dmp.gov.bd`.
- GUL PC: `ipconfig` gives {a(3,202)}+, `ping {a(3,138)}` (a DTC PC), browser `www.portal.dmp.gov.bd`.

Floating route demo (GUL):
1. `show ip route` -> `S {nid('DTC')}/26 [1/0] via {a(4,69)}`.
2. `conf t` / `interface s0/3/0` / `shutdown`, then `show ip route` -> `S {nid('DTC')}/26 [150/0] via {a(4,50)}`.
3. GUL PC `ping` a DTC PC: still replies (path now over the Hub; `tracert` shows {a(3,193)} then {a(4,50)}).
4. `interface s0/3/0` / `no shutdown`; route returns to `[1/0] via {a(4,69)}`.

After merge: `traceroute {a(4,1)}` from DTC goes via {a(4,51)}; web page opens by name from a PC in all 7 units; ping twice (first ping hits ARP).
"""

CONFIGS = {"DHQ": DHQ, "MOT": MOT, "CCC": CCC, "DTC": DTC, "GUL": GUL, "CCU": CCU, "UTT": UTT}
if __name__ == "__main__":
    out = pathlib.Path(__file__).parent
    for name, text in CONFIGS.items():
        (out / f"{name}.txt").write_text(text)
    (out / "SERVERS_AND_TESTS.md").write_text(SHEET)
    print(f"wrote {' '.join(f'{n}.txt' for n in CONFIGS)} SERVERS_AND_TESTS.md for {P}.0.0/16")
