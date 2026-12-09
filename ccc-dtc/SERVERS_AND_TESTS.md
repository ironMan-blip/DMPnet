# DTC + GUL: server, host and test sheet (base network 60.60.0.0/16)

## DTC servers (all: mask 255.255.255.192, gateway 60.60.3.129, DNS 60.60.3.130)
| Device | IP | Services |
|---|---|---|
| DNS | 60.60.3.130 | DNS **On**; everything else Off |
| Web | 60.60.3.131 | HTTP **On**; everything else Off; edit index.html to `Dhaka Metropolitan Police Portal Online` |
| DHCP | 60.60.3.132 | DHCP **On**; everything else Off |
| Printer | 60.60.3.133 | static, gateway 60.60.3.129 |

DNS A records: `www.portal.dmp.gov.bd` -> 60.60.3.131, `mail.dmp.gov.bd` -> 60.60.0.3, `mail.motijheel.gov.bd` -> 60.60.2.2
(if cross-domain mail fails later, also add `dmp.gov.bd` -> 60.60.0.3 and `motijheel.gov.bd` -> 60.60.2.2)

## DHCP pools on 60.60.3.132 (edit serverPool into the first one; DNS 60.60.3.130 in all)
| Pool | Gateway | Start IP | Mask | Max users |
|---|---|---|---|---|
| DTC | 60.60.3.129 | 60.60.3.138 | 255.255.255.192 | 53 |
| GUL | 60.60.3.193 | 60.60.3.202 | 255.255.255.192 | 53 |
| CCU | 60.60.4.33 | 60.60.4.42 | 255.255.255.240 | 5 |

## GUL LAN (mask 255.255.255.192, gateway 60.60.3.193, DNS 60.60.3.130)
Printer 60.60.3.194 static. Both PCs DHCP: they get 60.60.3.202+ from the DTC server through GUL's helper (needs the Hub or Leased Line up).

## Cabling / ports
DTC: g0/0 LAN switch, g0/1 hub switch, s0/3/0 GUL s0/3/0 (Leased Line, DTC is DCE), s0/3/1 CCU s0/3/1 (serial, CCU is DCE).
GUL: g0/0 LAN switch, g0/1 hub switch, s0/3/0 DTC (Leased Line, DTE), s0/3/1 UTT s0/3/0 (GUL is DCE).

## Ask teammates
- CCC owner: paste `CCC.txt` (its 7 statics + redistribution are what let DHQ/MOT reach DTC/GUL/UTT/CCU). CCC LAN printer 60.60.3.2 / 255.255.255.128 / gw 60.60.3.1.
- MOT: `ip dhcp excluded-address 60.60.3.1 60.60.3.9` / `ip dhcp pool CCC` / `network 60.60.3.0 255.255.255.128` / `default-router 60.60.3.1` / `dns-server 60.60.3.130`
- UTT: s0/3/0 60.60.4.78 255.255.255.252 (DTE), exit-interface routes to every remote network, `ip helper-address 60.60.0.2` on g0/0 (DTC's recursive route and GUL's UTT route need 60.60.4.78 up)
- CCU: `ip helper-address 60.60.3.132` on g0/0; s0/3/1 60.60.4.74 with `clock rate 2000000` (DCE); `ip route 0.0.0.0 0.0.0.0 60.60.4.73`
- DHQ/MOT: RIPv2 with `no auto-summary`; all DHCP pools hand out DNS 60.60.3.130
- Everyone: agree port map above and the lab password

## Tests
Local (the CCU / UTT routes install once those links are up):
- DTC `show ip route`: 10 `S`, UTT LAN via 60.60.4.78 (recursive, resolved through 60.60.4.51).
- GUL `show ip route`: 10 `S`, DTC LAN via 60.60.4.69 (the AD 150 route stays out of the table while the Leased Line is up).
- DTC PC: `ipconfig` gives 60.60.3.138+, `ping 60.60.3.130`, browser `www.portal.dmp.gov.bd`.
- GUL PC: `ipconfig` gives 60.60.3.202+, `ping 60.60.3.138` (a DTC PC), browser `www.portal.dmp.gov.bd`.

Floating route demo (GUL):
1. `show ip route` -> `S 60.60.3.128/26 [1/0] via 60.60.4.69`.
2. `conf t` / `interface s0/3/0` / `shutdown`, then `show ip route` -> `S 60.60.3.128/26 [150/0] via 60.60.4.50`.
3. GUL PC `ping` a DTC PC: still replies (path now over the Hub; `tracert` shows 60.60.3.193 then 60.60.4.50).
4. `interface s0/3/0` / `no shutdown`; route returns to `[1/0] via 60.60.4.69`.

After merge: `traceroute 60.60.4.1` from DTC goes via 60.60.4.51; web page opens by name from a PC in all 7 units; ping twice (first ping hits ARP).
