# 📡 SDN Network Utilization Monitor

A Software-Defined Networking (SDN) application built with **POX controller** and **Mininet** that monitors real-time bandwidth utilization across all switch ports by collecting and displaying OpenFlow port statistics.

---

## 📌 Problem Statement

In traditional networks, monitoring bandwidth utilization requires vendor-specific tools and manual configuration per device. With SDN, the controller has a centralized view of the network and can programmatically query any switch for statistics.

This project implements a **Network Utilization Monitor** using the POX SDN controller that:
- Periodically requests port statistics from connected OpenFlow switches
- Collects RX (received) and TX (transmitted) byte counters per port
- Estimates and displays bandwidth usage across the network
- Updates utilization data every 5 seconds automatically

---

## 🏗️ Topology

```
    h1
     \
      s1 ── h2
     /
    h3
```

- **1 Switch** (`s1`) running OpenFlow 1.0
- **3 Hosts** (`h1`, `h2`, `h3`) connected to the switch
- **Remote POX Controller** at `127.0.0.1:6633`
- Switch ports: Port 1 → h1, Port 2 → h2, Port 3 → h3

---

## ⚙️ Setup & Execution

### Prerequisites

- Ubuntu (tested on Ubuntu with Mininet pre-installed)
- Python 3.x
- POX controller
- Mininet

### Installation

```bash
# Clone POX (if not already present)
git clone https://github.com/noxrepo/pox.git
cd pox

# Place monitor_pox.py inside the pox/ directory
cp monitor_pox.py ~/pox/
```

### Running the Project

**Terminal 1 – Start the POX Controller:**

```bash
cd ~/pox
python3 pox.py monitor_pox
```

You should see:
```
INFO:core:POX 0.7.0 (gar) is up.
INFO:openflow.of_01:[00-00-00-00-00-01 1] connected
INFO:monitor_pox:Switch 00-00-00-00-00-01 has connected
```

**Terminal 2 – Start Mininet Topology:**

```bash
sudo mn --topo single,3 --controller remote,ip=127.0.0.1,port=6633
```

---

## 📊 Expected Output

### POX Controller Terminal

Once the switch connects and traffic flows, the controller prints port statistics every 5 seconds:

```
--- POX Network Utilization Monitor ---
Port No | RX Bytes | TX Bytes
------------------------------
Port 1 | 21021721728 | 10899040
Port 2 | 10895360    | 21021726176
Port 3 | 1286        | 4696

--- POX Network Utilization Monitor ---
Port No | RX Bytes | TX Bytes
------------------------------
Port 1 | 21021721798 | 10899375
Port 2 | 10895430    | 21021726511
Port 3 | 1356        | 5031
```

> Byte counters increase over time as traffic flows through the switch.

### Mininet Terminal

```
mininet> pingall
*** Ping: testing ping reachability
h1 -> h2 h3
h2 -> h1 h3
h3 -> h1 h2
*** Results: 0% dropped (6/6 received)

mininet> iperf h1 h2
*** Iperf: testing TCP bandwidth between h1 and h2
*** Results: ['33.6 Gbits/sec', '33.6 Gbits/sec']
```

---

## 🧪 Test Scenarios

### Scenario 1 – Idle Network (Baseline)

Start the controller and topology **without generating traffic**.

**Expected:** Port stats show 0 or very low byte counts (only ARP/LLDP packets).

```
Port 1 | 516 | 2834
Port 2 | 516 | 2744
Port 3 | 516 | 2764
```

### Scenario 2 – Active Traffic (pingall + iperf)

Run `pingall` and `iperf` inside Mininet to generate traffic.

**Expected:** RX/TX byte counters increase significantly across ports, reflecting real traffic load.

```
Port 1 | 21021721798 | 10899375
Port 2 | 10895430    | 21021726511
Port 3 | 1356        | 5031
```

The asymmetry between Port 1 and Port 2 RX/TX values reflects that `iperf` was run between `h1` and `h2` — traffic flows in from Port 1 (h1) and out through Port 2 (h2).

---

## 🧠 SDN Concepts Demonstrated

| Concept | Implementation |
|---|---|
| Controller–Switch Interaction | POX listens for `ConnectionUp` events and registers the switch |
| OpenFlow Stats Request | `ofp_stats_request` with `ofp_port_stats_request` body sent every 5s |
| Event-Driven Architecture | `_handle_PortStatsReceived` processes async stat responses |
| L2 Learning Switch | Bundled via `pox.forwarding.l2_learning` for host reachability |
| Recurring Timer | POX `Timer` object triggers stat polling at fixed intervals |

---

## 📁 Source Code

```python
from pox.core import core
from pox.lib.util import dpid_to_str
import pox.openflow.libopenflow_01 as of

log = core.getLogger()

class NetworkMonitor(object):
    def __init__(self):
        core.openflow.addListeners(self)
        from pox.lib.recoco import Timer
        Timer(5, self._request_stats, recurring=True)

    def _request_stats(self):
        for connection in core.openflow._connections.values():
            connection.send(of.ofp_stats_request(body=of.ofp_port_stats_request()))

    def _handle_PortStatsReceived(self, event):
        print("\n--- POX Network Utilization Monitor ---")
        print("Port No | RX Bytes | TX Bytes")
        print("-" * 30)
        for f in event.stats:
            print("Port %s | %s | %s" % (f.port_no, f.rx_bytes, f.tx_bytes))

    def _handle_ConnectionUp(self, event):
        log.info("Switch %s has connected", dpid_to_str(event.dpid))

def launch():
    core.registerNew(NetworkMonitor)
    import pox.forwarding.l2_learning
    pox.forwarding.l2_learning.launch()
```

---

## 📸 Proof of Execution

### Mininet Topology — pingall & iperf
*Single switch, 3 hosts. 0% packet drop. TCP throughput: 33.6 Gbits/sec between h1 and h2.*

![Mininet Topology](screenshots/mininet_topology.png)

---

### POX Controller Startup — Switch Connection & Initial Polls
*Switch connects to POX controller. Empty stat tables shown before traffic is generated.*

![POX Startup](screenshots/pox_startup.png)

---

### POX Network Utilization Monitor — Live Byte Counters
*Port statistics updating every 5 seconds. RX/TX bytes increasing on Port 1 and Port 2 due to iperf traffic between h1 and h2.*

![POX Utilization](screenshots/pox_utilization.png)

---

## 📚 References

1. POX Controller Documentation – https://noxrepo.github.io/pox-doc/html/
2. OpenFlow 1.0 Specification – https://opennetworking.org/wp-content/uploads/2013/04/openflow-spec-v1.0.0.pdf
3. Mininet Walkthrough – http://mininet.org/walkthrough/
4. Lantz, B., Heller, B., & McKeown, N. (2010). *A network in a laptop: rapid prototyping for software-defined networks.* ACM HotNets.
