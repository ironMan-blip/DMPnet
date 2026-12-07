# CCC + DTC: server, host and test sheet (base network 10.20.0.0/16)

## DTC servers (all: mask 255.255.255.192, gateway 10.20.3.129, DNS 10.20.3.130)
| Device | IP | Services |
|---|---|---|
| DNS | 10.20.3.130 | DNS **On**; everything else Off |
| Web | 10.20.3.131 | HTTP **On**; everything else Off; edit index.html to `Dhaka Metropolitan Police Portal Online` |
| DHCP | 10.20.3.132 | DHCP **On**; everything else Off |
| Printer | 10.20.3.133 | static, gateway 10.20.3.129 |

DNS A records: `www.portal.dmp.gov.bd` -> 10.20.3.131, `mail.dmp.gov.bd` -> 10.20.0.3, `mail.motijheel.gov.bd` -> 10.20.2.2
(if cross-domain mail fails later, also add `dmp.gov.bd` -> 10.20.0.3 and `motijheel.gov.bd` -> 10.20.2.2)

## DHCP pools on 10.20.3.132 (edit serverPool into the first one; DNS 10.20.3.130 in all)
| Pool | Gateway | Start IP | Mask | Max users |
|---|---|---|---|---|
| DTC | 10.20.3.129 | 10.20.3.138 | 255.255.255.192 | 53 |
| GUL | 10.20.3.193 | 10.20.3.202 | 255.255.255.192 | 53 |
| CCU | 10.20.4.33 | 10.20.4.42 | 255.255.255.240 | 5 |

## CCC LAN
Printer 10.20.3.2 / 255.255.255.128 / gw 10.20.3.1 / DNS 10.20.3.130. Both PCs DHCP (use temporary static IPs until MOT's pool exists, then set back to DHCP).

## Cabling / ports
CCC: g0/0 LAN switch, g0/1 hub switch, s0/0/0 DHQ, s0/0/1 MOT.  DTC: g0/0 LAN switch, g0/1 hub switch, g0/2 CCU g0/1 (**crossover**), s0/0/0 GUL (Leased Line).
Insert HWIC-2T with the router powered off.

## Ask teammates
- MOT: `ip dhcp excluded-address 10.20.3.1 10.20.3.9` / `ip dhcp pool CCC` / `network 10.20.3.0 255.255.255.128` / `default-router 10.20.3.1` / `dns-server 10.20.3.130`
- GUL: `ip helper-address 10.20.3.132` on g0/0; routes to everything; link 10.20.4.78 up (DTC's recursive route needs it)
- CCU: `ip helper-address 10.20.3.132` on g0/0; `ip route 0.0.0.0 0.0.0.0 10.20.4.73`
- DHQ/MOT: RIPv2 with `no auto-summary`; all DHCP pools hand out DNS 10.20.3.130
- Everyone: agree port map (CCC s0/0/0=DHQ, s0/0/1=MOT; DTC s0/0/0=GUL) and the lab password

## Tests
Local (before merge; plug a dummy device into DTC g0/2 so the CCU route installs):
- CCC `show ip route`: 7 `S`. DTC `show ip route`: 10 `S`, UTT route via 10.20.4.78 recursive.
- DTC PC: `ipconfig` gives 10.20.3.138+, `ping 10.20.3.130`, browser `www.portal.dmp.gov.bd`.
After merge: `traceroute 10.20.4.1` from DTC goes via 10.20.4.51; web page opens by name from a PC in all 7 units; ping twice (first ping hits ARP).
