from pox.core import core
from pox.lib.util import dpid_to_str
import pox.openflow.libopenflow_01 as of

log = core.getLogger()

class NetworkMonitor (object):
    def __init__ (self):
        core.openflow.addListeners(self)
        # Timer to request stats every 5 seconds
        from pox.lib.recoco import Timer
        Timer(5, self._request_stats, recurring=True)

    def _request_stats (self):
        # Loop through all connected switches and ask for port stats
        for connection in core.openflow._connections.values():
            connection.send(of.ofp_stats_request(body=of.ofp_port_stats_request()))

    def _handle_PortStatsReceived (self, event):
        # This handles the reply from the switch
        print("\n--- POX Network Utilization Monitor ---")
        print("Port No | RX Bytes | TX Bytes")
        print("-------------------------------")
        for f in event.stats:
            # We filter out port 65534 (the local switch port)
            if f.port_no < 65534:
                print("Port %s  | %s    | %s" % (f.port_no, f.rx_bytes, f.tx_bytes))

    def _handle_ConnectionUp (self, event):
        log.info("Switch %s has connected", dpid_to_str(event.dpid))

def launch ():
    # Start our custom monitor
    core.registerNew(NetworkMonitor)
    # Start the standard learning switch logic so ping works
    import pox.forwarding.l2_learning
    pox.forwarding.l2_learning.launch()