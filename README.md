# DMPNet: The Dhaka Metropolitan Police Network

A Cisco Packet Tracer network project for the Dhaka Metropolitan Police (DMP). It links seven police units with one network. Officers can reach the control room, open case records from the data centre, and send email between departments.

This is a 4-member group project for CSE 421 (Computer Networks).

## Group members

| Member | Name | Student ID | Units configured |
|---|---|---|---|
| 1 | Md. Mashrafi Mahmud Rafi | 23201460 | CCU, DTC |
| 2 | Abdul Wahab | 21241060 | MOT, DHQ |
| 3 | Sunjida Islam Susmita | 22101482 | CCC, report PDF |
| 4 | Mahmud Nazmus Saquib | 24101351 | UTT, GUL |

The project uses VLSM addressing, RIPv2, many kinds of static routes (next-hop, recursive, exit-interface, default, floating), DHCP with relay, DNS, a web server and two mail servers.

## Repository contents

| File | What it is |
|---|---|
| `421_project_configured.pkt` | The Packet Tracer file with the full network |
| `2. DMPNet The Dhaka Metropolitan Police Network.pdf` | The project brief (requirements and deliverables) |
| `DMPNet Work Distribution.pdf` | Who does what in the 4-person group, the shared address plan and fixed rules |
| `Router_Config_Commands.pdf` | Printable CCC, DTC and GUL router commands, with how to apply them |
| `ccc-dtc/gen.py` | Script that generates the CCC, DTC and GUL router configs and a DTC/GUL server/test sheet |
| `ccc-dtc/CCC.txt` | Generated CCC router config (paste into the CLI) |
| `ccc-dtc/DTC.txt` | Generated DTC router config (paste into the CLI) |
| `ccc-dtc/GUL.txt` | Generated GUL router config (paste into the CLI) |
| `ccc-dtc/SERVERS_AND_TESTS.md` | Generated settings for the DTC servers, DHCP pools, GUL LAN, cabling, tests and the floating-route demo |

Open `421_project_configured.pkt` with Cisco Packet Tracer **8.2.1**. Use 8.2.1 only: a file saved in 9.x will not open in 8.2.1.

## The seven units

| Unit | Code | Role | Hosts |
|---|---|---|---|
| DMP Headquarters | DHQ | Central administration | 450 |
| Motijheel Sector | MOT | Divisional police office | 240 |
| Command & Control Centre | CCC | Emergency call and dispatch room | 110 |
| DMP Data Centre | DTC | Case records and servers | 58 |
| Gulshan Sector | GUL | Divisional police office | 50 |
| Uttara Sector | UTT | Divisional police office | 26 |
| Cyber Crime Unit | CCU | Digital investigation | 12 |

Each unit has one router, one LAN switch, two PCs (they stand for all hosts) and one network printer.

## Topology

```
              DHQ ─────────── MOT
                 \  Core Ring /
                  \  (RIPv2) /
                     CCC
                      │
          ┌── Backbone Hub switch ──┐
          │                         │
         DTC ════ Leased Line ════ GUL
          │                         │
         CCU                       UTT
```

- **Core Ring:** DHQ, CCC and MOT connect to each other with serial links.
- **Backbone Hub:** CCC, DTC and GUL connect through one shared switch.
- **Leased Line:** a direct serial point-to-point link between DTC and GUL.
- **CCU** connects only to DTC (serial). **UTT** connects only to GUL (serial).

### Hardware and port map

- Routers: Cisco 2911 with an HWIC-2T serial card (insert it with the router powered off).
- `G0/0` = LAN on every router. `G0/1` = Backbone Hub on CCC, DTC and GUL.
- Every router-to-router link except the Hub is serial (HWIC-2T in slot 3: `S0/3/0`, `S0/3/1`), DTC–CCU included.
- DHQ `S0/3/0`–CCC `S0/3/0`, CCC `S0/3/1`–MOT `S0/3/0`, MOT `S0/3/1`–DHQ `S0/3/1`, DTC `S0/3/0`–GUL `S0/3/0` (Leased Line), GUL `S0/3/1`–UTT `S0/3/0`, CCU `S0/3/1`–DTC `S0/3/1`.
- DCE ends (set `clock rate 2000000`): DHQ `S0/3/0`, CCC `S0/3/1`, MOT `S0/3/1`, DTC `S0/3/0`, GUL `S0/3/1`, CCU `S0/3/1`.

## Class diagram

A simple model of the whole project. Each unit class lists its LAN, router address, hosts, routing and extra services. GitHub draws this diagram.

```mermaid
classDiagram
    class DMPNet {
        base network 60.60.0.0/16
        VLSM addressing
        RIPv2 core ring
        1 DNS and 2 mail domains
    }
    class Unit {
        code and role
        hosts
        LAN subnet
        1 Router 2911 + HWIC-2T
        1 LAN Switch
        2 PCs and 1 Printer
        PCs get DHCP, rest static
    }
    class DHQ {
        450 hosts
        LAN 60.60.0.0/23
        router 60.60.0.1
        RIPv2 only
        DHCP 60.60.0.2 for DHQ and UTT
        mail dmp.gov.bd 60.60.0.3
        printer 60.60.0.4
    }
    class MOT {
        240 hosts
        LAN 60.60.2.0/24
        router 60.60.2.1
        RIPv2 only
        router DHCP for MOT and CCC
        mail motijheel.gov.bd 60.60.2.2
        printer 60.60.2.3
    }
    class CCC {
        110 hosts
        LAN 60.60.3.0/25
        router 60.60.3.1
        RIPv2 + 7 next-hop statics
        redistribute static into RIP
        relay to 60.60.4.62
        printer 60.60.3.2
    }
    class DTC {
        58 hosts
        LAN 60.60.3.128/26
        router 60.60.3.129
        10 next-hop statics + 1 recursive
        DNS 60.60.3.130
        web 60.60.3.131
        DHCP 60.60.3.132 for DTC GUL CCU
        printer 60.60.3.133
    }
    class GUL {
        50 hosts
        LAN 60.60.3.192/26
        router 60.60.3.193
        next-hop statics
        floating backup AD 150
        relay to 60.60.3.132
        printer 60.60.3.194
    }
    class UTT {
        26 hosts
        LAN 60.60.4.0/27
        router 60.60.4.1
        exit-interface statics only
        relay to 60.60.0.2
        printer 60.60.4.2
    }
    class CCU {
        12 hosts
        LAN 60.60.4.32/28
        router 60.60.4.33
        one default route via 60.60.4.73
        relay to 60.60.3.132
        printer 60.60.4.34
    }
    class Link {
        type
        subnet /29 or /30
        clock rate 2000000 on DCE end
    }
    class CoreRing {
        DHQ-CCC 60.60.4.56/30
        CCC-MOT 60.60.4.60/30
        MOT-DHQ 60.60.4.64/30
        serial, RIPv2
    }
    class BackboneHub {
        60.60.4.48/29
        CCC .49 DTC .50 GUL .51
        shared switch, G0/1
    }
    class PointToPoint {
        Leased Line DTC-GUL 60.60.4.68/30
        DTC-CCU 60.60.4.72/30 serial
        GUL-UTT 60.60.4.76/30 serial
    }

    DMPNet "1" *-- "7" Unit
    DMPNet "1" *-- "many" Link
    Unit <|-- DHQ
    Unit <|-- MOT
    Unit <|-- CCC
    Unit <|-- DTC
    Unit <|-- GUL
    Unit <|-- UTT
    Unit <|-- CCU
    Link <|-- CoreRing
    Link <|-- BackboneHub
    Link <|-- PointToPoint
    CoreRing o-- DHQ
    CoreRing o-- MOT
    CoreRing o-- CCC
    BackboneHub o-- CCC
    BackboneHub o-- DTC
    BackboneHub o-- GUL
    PointToPoint o-- DTC
    PointToPoint o-- GUL
    PointToPoint o-- CCU
    PointToPoint o-- UTT
```

## Addressing

### Base network

The base network comes from the group's student IDs:

- First octet = last two digits of Member 1's ID (use `10` if they are `00`).
- Second octet = last two digits of Member 2's ID.
- Prefix `/16`.

This build uses **60.60.0.0/16**. Member IDs 23201460 and 21241060 give A = 60, B = 60. Below, `A.B` means `60.60`.

### VLSM plan

Blocks are given in the order the brief requires: unit LANs (largest first), the Backbone Hub, then the point-to-point links.

| Network | Hosts | Prefix | Network | Mask | Router (first usable) | Other static addresses |
|---|---|---|---|---|---|---|
| DHQ LAN | 450 | /23 | 60.60.0.0 | 255.255.254.0 | .0.1 | DHCP server .0.2, mail server .0.3, printer .0.4 |
| MOT LAN | 240 | /24 | 60.60.2.0 | 255.255.255.0 | .2.1 | mail server .2.2, printer .2.3 |
| CCC LAN | 110 | /25 | 60.60.3.0 | 255.255.255.128 | .3.1 | printer .3.2 |
| DTC LAN | 58 | /26 | 60.60.3.128 | 255.255.255.192 | .3.129 | DNS .3.130, web .3.131, DHCP .3.132, printer .3.133 |
| GUL LAN | 50 | /26 | 60.60.3.192 | 255.255.255.192 | .3.193 | printer .3.194 |
| UTT LAN | 26 | /27 | 60.60.4.0 | 255.255.255.224 | .4.1 | printer .4.2 |
| CCU LAN | 12 | /28 | 60.60.4.32 | 255.255.255.240 | .4.33 | printer .4.34 |
| Backbone Hub | 3 | /29 | 60.60.4.48 | 255.255.255.248 | CCC .49, DTC .50, GUL .51 | – |
| DHQ–CCC | 2 | /30 | 60.60.4.56 | 255.255.255.252 | DHQ .57, CCC .58 | – |
| CCC–MOT | 2 | /30 | 60.60.4.60 | 255.255.255.252 | CCC .61, MOT .62 | – |
| MOT–DHQ | 2 | /30 | 60.60.4.64 | 255.255.255.252 | MOT .65, DHQ .66 | – |
| DTC–GUL (Leased Line) | 2 | /30 | 60.60.4.68 | 255.255.255.252 | DTC .69, GUL .70 | – |
| DTC–CCU | 2 | /30 | 60.60.4.72 | 255.255.255.252 | DTC .73, CCU .74 | – |
| GUL–UTT | 2 | /30 | 60.60.4.76 | 255.255.255.252 | GUL .77, UTT .78 | – |

### VLSM tree

```
60.60.0.0/16
└── 60.60.0.0/21
    ├── 60.60.0.0/22
    │   ├── 60.60.0.0/23 ............ DHQ LAN
    │   └── 60.60.2.0/23
    │       ├── 60.60.2.0/24 ........ MOT LAN
    │       └── 60.60.3.0/24
    │           ├── 60.60.3.0/25 .... CCC LAN
    │           └── 60.60.3.128/25
    │               ├── 60.60.3.128/26 ... DTC LAN
    │               └── 60.60.3.192/26 ... GUL LAN
    └── 60.60.4.0/22
        └── 60.60.4.0/24
            └── 60.60.4.0/25
                ├── 60.60.4.0/26
                │   ├── 60.60.4.0/27 ......... UTT LAN
                │   └── 60.60.4.32/27
                │       ├── 60.60.4.32/28 .... CCU LAN
                │       └── 60.60.4.48/28
                │           ├── 60.60.4.48/29 ... Backbone Hub
                │           └── 60.60.4.56/29
                │               ├── 60.60.4.56/30 ... DHQ–CCC
                │               └── 60.60.4.60/30 ... CCC–MOT
                └── 60.60.4.64/26
                    └── 60.60.4.64/27
                        └── 60.60.4.64/28
                            ├── 60.60.4.64/29
                            │   ├── 60.60.4.64/30 ... MOT–DHQ
                            │   └── 60.60.4.68/30 ... DTC–GUL
                            └── 60.60.4.72/29
                                ├── 60.60.4.72/30 ... DTC–CCU
                                └── 60.60.4.76/30 ... GUL–UTT
```

Unused branches (free) start at 60.60.4.80. The tree skips the unused /17–/20 levels above 60.60.0.0/21.

### Address rules

- PCs get their addresses from DHCP.
- Servers, routers and printers use static addresses. Servers, printers and all seven routers (`ip name-server 60.60.3.130`) use DNS `60.60.3.130`.
- Switches have no IP address: the brief gives addresses only to PCs, servers, routers and printers.
- A router's LAN interface uses the first usable address of its subnet.
- DHCP pools start after the last static address, so they never give out a static address and each LAN has room for its host count (UTT and CCU pools are 28 and 12; the DHQ, MOT, CCC and GUL pools start at offset `.10`). Every pool gives DNS `60.60.3.130`.

## Services

| Service | Host | Address | Notes |
|---|---|---|---|
| DNS (only one) | DTC | 60.60.3.130 | Every device uses it |
| Web `www.portal.dmp.gov.bd` | DTC | 60.60.3.131 | Homepage: "Dhaka Metropolitan Police Portal Online" |
| Mail `mail.dmp.gov.bd` | DHQ | 60.60.0.3 | At least 2 accounts, e.g. `commissioner1@dmp.gov.bd` |
| Mail `mail.motijheel.gov.bd` | MOT | 60.60.2.2 | At least 2 accounts, e.g. `officer1@motijheel.gov.bd` |
| DHCP server | DHQ | 60.60.0.2 | Pools for DHQ LAN and UTT LAN |
| DHCP server | DTC | 60.60.3.132 | Pools for DTC, GUL and CCU LANs |
| DHCP (router) | MOT router | 60.60.4.62 / 60.60.2.1 | Pools for MOT LAN and CCC LAN |

### DNS records

| Name | Type | Address |
|---|---|---|
| `www.portal.dmp.gov.bd` | A | 60.60.3.131 |
| `mail.dmp.gov.bd` | A | 60.60.0.3 |
| `mail.motijheel.gov.bd` | A | 60.60.2.2 |

If cross-domain mail fails, also add `dmp.gov.bd` → 60.60.0.3 and `motijheel.gov.bd` → 60.60.2.2.

### DHCP

| LAN | Served by | Relay (`ip helper-address`) |
|---|---|---|
| DHQ | DHQ DHCP server | – |
| UTT | DHQ DHCP server | UTT router → 60.60.0.2 |
| MOT | MOT router | – |
| CCC | MOT router | CCC router → 60.60.4.62 |
| DTC | DTC DHCP server | – |
| GUL | DTC DHCP server | GUL router → 60.60.3.132 |
| CCU | DTC DHCP server | CCU router → 60.60.3.132 |

DTC server pools:

| Pool | Gateway | Start IP | Mask | Max users |
|---|---|---|---|---|
| DTC | 60.60.3.129 | 60.60.3.134 | 255.255.255.192 | 57 |
| GUL | 60.60.3.193 | 60.60.3.202 | 255.255.255.192 | 53 |
| CCU | 60.60.4.33 | 60.60.4.35 | 255.255.255.240 | 12 |

## Routing

| Router | Routing |
|---|---|
| DHQ | RIPv2 only (no static routes) |
| MOT | RIPv2 only (no static routes) |
| CCC | RIPv2 + 7 next-hop static routes to the DTC/GUL side, redistributed into RIPv2 |
| DTC | 10 next-hop static routes over the Hub/CCU link (none over the Leased Line); UTT LAN by a recursive route via 60.60.4.78 |
| GUL | Next-hop static routes; DTC LAN over the Leased Line (primary) + floating backup via the Hub (AD 150) |
| UTT | Exit-interface static routes only (no next-hop IP) |
| CCU | One default static route via DTC (60.60.4.73) |

Rules from the brief:

- RIPv2 runs on the Core Ring with `no auto-summary`.
- No default routes on CCC, DTC or GUL.
- Only GUL's primary route to the DTC LAN may use the Leased Line.
- No summary static routes and no fully specified static routes anywhere.

### CCC static routes

```
ip route 60.60.3.128 255.255.255.192 60.60.4.50   ! DTC LAN
ip route 60.60.4.32  255.255.255.240 60.60.4.50   ! CCU LAN
ip route 60.60.4.72  255.255.255.252 60.60.4.50   ! DTC-CCU
ip route 60.60.4.68  255.255.255.252 60.60.4.50   ! DTC-GUL
ip route 60.60.3.192 255.255.255.192 60.60.4.51   ! GUL LAN
ip route 60.60.4.0   255.255.255.224 60.60.4.51   ! UTT LAN
ip route 60.60.4.76  255.255.255.252 60.60.4.51   ! GUL-UTT
router rip
 version 2
 no auto-summary
 network 60.0.0.0
 redistribute static metric 1
```

### DTC static routes

```
ip route 60.60.0.0   255.255.254.0   60.60.4.49   ! DHQ LAN
ip route 60.60.2.0   255.255.255.0   60.60.4.49   ! MOT LAN
ip route 60.60.3.0   255.255.255.128 60.60.4.49   ! CCC LAN
ip route 60.60.4.56  255.255.255.252 60.60.4.49   ! DHQ-CCC
ip route 60.60.4.60  255.255.255.252 60.60.4.49   ! CCC-MOT
ip route 60.60.4.64  255.255.255.252 60.60.4.49   ! MOT-DHQ
ip route 60.60.3.192 255.255.255.192 60.60.4.51   ! GUL LAN
ip route 60.60.4.76  255.255.255.252 60.60.4.51   ! GUL-UTT
ip route 60.60.4.32  255.255.255.240 60.60.4.74   ! CCU LAN
ip route 60.60.4.0   255.255.255.224 60.60.4.78   ! UTT LAN (recursive)
```

### Other route examples

```
! GUL: primary over the Leased Line, floating backup over the Hub
ip route 60.60.3.128 255.255.255.192 60.60.4.69
ip route 60.60.3.128 255.255.255.192 60.60.4.50 150

! UTT: exit-interface routes (one per remote network)
ip route 60.60.0.0 255.255.254.0 Serial0/3/0

! CCU: default route
ip route 0.0.0.0 0.0.0.0 60.60.4.73
```

## Config generator (`ccc-dtc/gen.py`)

The script builds the CCC, DTC and GUL router configs and the server/test sheet from the group's ID digits. It needs only Python 3 (standard library).

```bash
cd ccc-dtc
python3 gen.py A B
# example: python3 gen.py 60 60
```

- `A` = last two digits of Member 1's ID (`00` becomes `10`), `B` = Member 2's.
- It writes `CCC.txt`, `DTC.txt`, `GUL.txt` and `SERVERS_AND_TESTS.md` next to the script.

Before writing, it checks with `assert`s that:

- CCC has exactly 7 routes and DTC exactly 10, and together they cover every non-connected network.
- No route points at a directly connected network.
- DTC never uses the Leased Line.
- GUL has 11 routes covering every non-connected network; only its primary DTC LAN route uses the Leased Line, and the only floating route is the DTC LAN backup via the Hub (AD 150).
- Every next hop is on the Hub, the DTC–CCU link, or is UTT's 60.60.4.78 (recursive).
- No two subnets overlap.

To apply a config: on the router, run `enable`, `configure terminal`, then paste the file. Each config ends with `write memory`.


## Testing and verification

1. **Full ping test:** every device in all seven units can ping every other device. Ping twice; the first ping can fail while ARP resolves.
2. **Floating route:** shut GUL's Leased Line interface. The AD 150 route via the Hub enters GUL's routing table, and a GUL PC can still ping a DTC PC. Then restore the interface.
3. **RIP rerouting:** shut DHQ's interface towards CCC. DHQ still reaches every network through MOT.
4. **Email:** send mail both ways between `dmp.gov.bd` and `motijheel.gov.bd`.
5. **Web:** open `www.portal.dmp.gov.bd` by name from a PC in every unit.

Useful checks:

- CCC `show ip route` shows 7 `S` routes. DTC shows 10 `S` routes, with the UTT LAN via 60.60.4.78.
- A DTC PC `ipconfig` gives 60.60.3.134 or higher.
- `traceroute 60.60.4.1` from DTC goes through 60.60.4.51.

## Work distribution (4 members)

| | Md. Mashrafi Mahmud Rafi | Abdul Wahab | Sunjida Islam Susmita | Mahmud Nazmus Saquib |
|---|---|---|---|---|
| Routers | DTC (10 statics, recursive route), CCU (default route) | DHQ, MOT (RIPv2; MOT is DHCP for MOT + CCC) | CCC (statics, redistribution, helper) | GUL (statics, floating route, helper), UTT (exit-interface routes, helper) |
| LANs | DTC, CCU | DHQ, MOT | CCC, Hub switch | GUL, UTT |
| Servers | DNS, web, DTC DHCP | DHQ DHCP, both mail servers | – | – |
| Demo | Web page from all 7 units | RIP failover, two-way email | Redistribution (CCC) | Floating route |
| Report | – | – | Final PDF | – |

Workflow: one person builds `master.pkt` with all devices and cables. Everyone configures their own devices in a copy. Then all router configs are pasted into the master, server owners re-enter their server settings, and the group runs the demos and the full ping test.

## Deliverables

1. Work distribution page.
2. The completed `.pkt` file.
3. A labelled topology picture with the network address of every link shown as a note.
4. A PDF report with the VLSM tree, full IP addressing table, all seven router configs, DHCP/DNS/web/email screenshots, and screenshots of the pings, both failover tests and the email exchange.
