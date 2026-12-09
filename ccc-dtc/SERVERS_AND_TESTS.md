# CCC + DTC: server, host and test sheet (base network 60.60.0.0/16)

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

## CCC LAN
Printer 60.60.3.2 / 255.255.255.128 / gw 60.60.3.1 / DNS 60.60.3.130. Both PCs DHCP (use temporary static IPs until MOT's pool exists, then set back to DHCP).

## Cabling / ports
CCC: g0/0 LAN switch, g0/1 hub switch, s0/3/0 DHQ, s0/3/1 MOT (DCE).  DTC: g0/0 LAN switch, g0/1 hub switch, s0/3/0 GUL (Leased Line, DCE), s0/3/1 CCU s0/3/1 (serial, CCU is DCE).

## Ask teammates
- MOT: `ip dhcp excluded-address 60.60.3.1 60.60.3.9` / `ip dhcp pool CCC` / `network 60.60.3.0 255.255.255.128` / `default-router 60.60.3.1` / `dns-server 60.60.3.130`
- GUL: `ip helper-address 60.60.3.132` on g0/0; routes to everything; link 60.60.4.78 up (DTC's recursive route needs it)
- CCU: `ip helper-address 60.60.3.132` on g0/0; s0/3/1 60.60.4.74 with `clock rate 2000000` (DCE); `ip route 0.0.0.0 0.0.0.0 60.60.4.73`
- DHQ/MOT: RIPv2 with `no auto-summary`; all DHCP pools hand out DNS 60.60.3.130
- Everyone: agree port map (CCC s0/3/0=DHQ, s0/3/1=MOT; DTC s0/3/0=GUL, s0/3/1=CCU) and the lab password

## Tests
Local (the CCU route installs once CCU s0/3/1 is up):
- CCC `show ip route`: 7 `S`. DTC `show ip route`: 10 `S`, UTT route via 60.60.4.78 recursive.
- DTC PC: `ipconfig` gives 60.60.3.138+, `ping 60.60.3.130`, browser `www.portal.dmp.gov.bd`.
After merge: `traceroute 60.60.4.1` from DTC goes via 60.60.4.51; web page opens by name from a PC in all 7 units; ping twice (first ping hits ARP).
