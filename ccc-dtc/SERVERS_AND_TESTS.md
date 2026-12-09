# DMPNet: server, host and test sheet (base network 60.60.0.0/16)

Every static device and every DHCP pool uses DNS 60.60.3.130. PCs use DHCP. Lab-only mail password for every account: `cisco`.

## Static devices (servers and printers)
| Device | IP | Mask | Gateway |
|---|---|---|---|
| DHQ-DHCP | 60.60.0.2 | 255.255.254.0 | 60.60.0.1 |
| mail.dmp.gov.bd | 60.60.0.3 | 255.255.254.0 | 60.60.0.1 |
| DHQ-PRN | 60.60.0.4 | 255.255.254.0 | 60.60.0.1 |
| mail.motijheel.gov.bd | 60.60.2.2 | 255.255.255.0 | 60.60.2.1 |
| MOT-PRN | 60.60.2.3 | 255.255.255.0 | 60.60.2.1 |
| CCC-PRN | 60.60.3.2 | 255.255.255.128 | 60.60.3.1 |
| DNS | 60.60.3.130 | 255.255.255.192 | 60.60.3.129 |
| WEB | 60.60.3.131 | 255.255.255.192 | 60.60.3.129 |
| DTC-DHCP | 60.60.3.132 | 255.255.255.192 | 60.60.3.129 |
| DTC-PRN | 60.60.3.133 | 255.255.255.192 | 60.60.3.129 |
| GUL-PRN | 60.60.3.194 | 255.255.255.192 | 60.60.3.193 |
| UTT-PRN | 60.60.4.2 | 255.255.255.224 | 60.60.4.1 |
| CCU-PRN | 60.60.4.34 | 255.255.255.240 | 60.60.4.33 |

## Services
| Server | Services On (everything else Off) |
|---|---|
| DNS | DNS |
| WEB | HTTP + HTTPS; index.html = `Dhaka Metropolitan Police Portal Online` |
| DHQ-DHCP, DTC-DHCP | DHCP |
| mail.dmp.gov.bd | SMTP + POP3, domain `dmp.gov.bd`, users commissioner1, commissioner2 |
| mail.motijheel.gov.bd | SMTP + POP3, domain `motijheel.gov.bd`, users officer1, officer2 |

DNS A records: `www.portal.dmp.gov.bd` -> 60.60.3.131, `mail.dmp.gov.bd` -> 60.60.0.3, `mail.motijheel.gov.bd` -> 60.60.2.2, `dmp.gov.bd` -> 60.60.0.3, `motijheel.gov.bd` -> 60.60.2.2

Mail clients (PC > Desktop > Email; incoming and outgoing server = the domain's `mail.` name):
- DHQ-PC1: `commissioner1@dmp.gov.bd`
- DHQ-PC2: `commissioner2@dmp.gov.bd`
- MOT-PC1: `officer1@motijheel.gov.bd`
- MOT-PC2: `officer2@motijheel.gov.bd`

## DHCP pools (DNS 60.60.3.130 in all)
DHQ-DHCP server 60.60.0.2 (serverPool is the first row; UTT is relayed by UTT's helper):
| Pool | Gateway | Start IP | Mask | Max users |
|---|---|---|---|---|
| DHQ | 60.60.0.1 | 60.60.0.10 | 255.255.254.0 | 501 |
| UTT | 60.60.4.1 | 60.60.4.10 | 255.255.255.224 | 21 |

DTC-DHCP server 60.60.3.132 (serverPool is the first row; GUL and CCU are relayed):
| Pool | Gateway | Start IP | Mask | Max users |
|---|---|---|---|---|
| DTC | 60.60.3.129 | 60.60.3.138 | 255.255.255.192 | 53 |
| GUL | 60.60.3.193 | 60.60.3.202 | 255.255.255.192 | 53 |
| CCU | 60.60.4.33 | 60.60.4.42 | 255.255.255.240 | 5 |

MOT router (`ip dhcp pool`, see MOT.txt; CCC is relayed by CCC's helper to 60.60.4.62):
| Pool | Gateway | Start IP | Mask | Max users |
|---|---|---|---|---|
| MOT | 60.60.2.1 | 60.60.2.10 | 255.255.255.0 | 245 |
| CCC | 60.60.3.1 | 60.60.3.10 | 255.255.255.128 | 117 |

## Cabling / ports
DTC: g0/0 LAN switch, g0/1 hub switch, s0/3/0 GUL s0/3/0 (Leased Line, DTC is DCE), s0/3/1 CCU s0/3/1 (serial, CCU is DCE).
GUL: g0/0 LAN switch, g0/1 hub switch, s0/3/0 DTC (Leased Line, DTE), s0/3/1 UTT s0/3/0 (GUL is DCE).

## Tests
- DTC `show ip route`: 10 `S`, UTT LAN via 60.60.4.78 (recursive, resolved through 60.60.4.51).
- GUL `show ip route`: 10 `S`, DTC LAN via 60.60.4.69 (the AD 150 route stays out of the table while the Leased Line is up).
- UTT `show ip route`: 12 `S ... is directly connected, Serial0/3/0`. CCU: `S* 0.0.0.0/0 [1/0] via 60.60.4.73`.
- DHQ / MOT `show ip route`: the 7 DTC/GUL-side networks as `R` (redistributed by CCC).
- DTC PC: `ipconfig` gives 60.60.3.138+, `ping 60.60.3.130`, browser `www.portal.dmp.gov.bd`.
- GUL PC: `ipconfig` gives 60.60.3.202+, `ping 60.60.3.138` (a DTC PC), browser `www.portal.dmp.gov.bd`.

Floating route demo (GUL):
1. `show ip route` -> `S 60.60.3.128/26 [1/0] via 60.60.4.69`.
2. `conf t` / `interface s0/3/0` / `shutdown`, then `show ip route` -> `S 60.60.3.128/26 [150/0] via 60.60.4.50`.
3. GUL PC `ping` a DTC PC: still replies (path now over the Hub; `tracert` shows 60.60.3.193 then 60.60.4.50).
4. `interface s0/3/0` / `no shutdown`; route returns to `[1/0] via 60.60.4.69`.

After merge: `traceroute 60.60.4.1` from DTC goes via 60.60.4.51; web page opens by name from a PC in all 7 units; ping twice (first ping hits ARP).
