# Content model for the FortiOS CLI field guide.
# Impact levels: 0 None, 1 Low, 2 Medium, 3 High, 4 Outage

def I(name, desc, cmd, ex=None, lv=0, note=None, kind="note", lang="FortiOS CLI", id=None, builder=None):
    return {"t": "item", "name": name, "desc": desc, "cmd": cmd.strip("\n"), "ex": ex, "lv": lv,
            "note": note, "kind": kind, "lang": lang, "id": id, "builder": builder}

def T(title, head, rows, align=None):
    return {"t": "table", "title": title, "head": head, "rows": rows, "align": align}

def C(kind, text):
    return {"t": "callout", "kind": kind, "text": text}

def S(title, *blocks, intro=None):
    return {"title": title, "intro": intro, "blocks": list(blocks)}


GROUPS = ["Getting started", "Diagnostics", "System", "Network", "Security", "Automation"]

CATEGORIES = [
# ---------------------------------------------------------------- DIAGNOSTICS
{
 "slug": "iprope-lookup", "title": "Iprope lookup", "group": "Diagnostics", "icon": "Enhanced-Accuracy",
 "lead": "Ask the kernel which firewall policy a flow would match, without sending a single packet.",
 "sections": [
  S(None,
    I("Policy lookup builder",
      "Fill in the flow and copy a ready lookup. The result shows the matched policy ID, or the implicit deny when nothing matches.",
      "diagnose firewall iprope lookup <src-ip> <src-port> <dst-ip> <dst-port> <protocol> <src-interface>",
      ["`diagnose firewall iprope lookup 10.210.14.139 0 57.144.179.32 443 6 port3`"],
      lv=0, builder="iprope", id="lookup-builder",
      note="Use **`0`** as the source port when it doesn't matter. The source interface is **where the traffic enters the firewall**: a port, a VLAN or a tunnel."),
    T("Field order", ["Source IP", "Source port", "Destination IP", "Destination port", "Protocol", "Source interface"],
      [["`10.210.14.139`", "`0`", "`57.144.179.32`", "`443`", "`6`", "`port3`"]]),
    T("Protocol numbers", ["ICMP", "TCP", "UDP", "GRE", "ESP"], [["1", "6", "17", "47", "50"]], align="center"),
  ),
 ]},
{
 "slug": "debug-flow", "title": "Debug flow", "group": "Diagnostics", "icon": "Tools",
 "lead": "Follow a packet through the firewall: chosen route, matching policy, NAT and the reason it was dropped.",
 "sections": [
  S(None,
    I("Stop the debug flow",
      "Ends the trace and turns console debug output off.",
      """
diagnose debug flow trace stop
diagnose debug disable
""",
      ["Run it as soon as you have the lines you need."],
      lv=0, note="A forgotten trace **keeps eating CPU**. Always stop it before closing the session.", kind="warning"),
  ),
  S("By address",
    I("Debug flow builder",
      "Set the filters for the flow you want to follow and copy the full block. Empty fields are left out of the filter.",
      """
diagnose debug disable
diagnose debug flow trace stop
diagnose debug flow filter clear
diagnose debug flow filter saddr <src-ip>
diagnose debug flow filter daddr <dst-ip>
diagnose debug flow filter dport <port>
diagnose debug flow show console enable
diagnose debug flow show function-name enable
diagnose debug flow show iprope enable
diagnose debug console timestamp enable
diagnose debug flow trace start 9999
diagnose debug enable
""",
      [("code", """diagnose debug disable
diagnose debug flow trace stop
diagnose debug flow filter clear
diagnose debug flow filter saddr 10.210.14.139
diagnose debug flow filter daddr 57.144.179.32
diagnose debug flow filter dport 443
diagnose debug flow show console enable
diagnose debug flow show function-name enable
diagnose debug flow show iprope enable
diagnose debug console timestamp enable
diagnose debug flow trace start 9999
diagnose debug enable""")],
      lv=2, builder="flow", id="flow-builder",
      note="The number after `trace start` is **how many packets to trace**, not a detail level."),
  ),
  S("By port",
    I("Port-only flow with iprope",
      "Traces everything to one destination port, with route and policy lookup shown. Good for services whose clients you don't know, like syslog.",
      """
diagnose debug disable
diagnose debug flow trace stop
diagnose debug flow filter clear
diagnose debug flow show iprope enable
diagnose debug flow filter dport <port>
diagnose debug flow show console enable
diagnose debug flow show function-name enable
diagnose debug console timestamp enable
diagnose debug flow trace start 999999
diagnose debug enable
""",
      ["Same block with `diagnose debug flow filter dport 514` to follow syslog traffic."],
      lv=3, note="Only one filter and a very high trace count: on a busy port this can print thousands of lines. Stop it as soon as you have what you need.", kind="warning"),
  ),
  S("Filter reference",
    T("Available filters (`diagnose debug flow filter ?`)", ["Filter", "What it does", "Example"], [
      ["`clear`", "Clears every filter", "`filter clear`"],
      ["`vd`", "VDOM by index", "`filter vd 0`"],
      ["`vd-name`", "VDOM by name", "`filter vd-name root`"],
      ["`proto`", "Protocol (1 ICMP, 6 TCP, 17 UDP)", "`filter proto 6`"],
      ["`addr`", "Source **or** destination IP (accepts a range)", "`filter addr 10.2.54.3 10.2.35.5`"],
      ["`saddr`", "Source IP", "`filter saddr 10.255.254.1`"],
      ["`daddr`", "Destination IP", "`filter daddr 8.8.8.8`"],
      ["`port`", "Source **or** destination port", "`filter port 5060`"],
      ["`sport`", "Source port", "`filter sport 5060`"],
      ["`dport`", "Destination port", "`filter dport 1521`"],
      ["`negate`", "Inverts the next filter", "`filter negate saddr 10.44.114.36`"],
    ]),
    C("note", "Every filter starts with `diagnose debug flow`. Running a filter with no value (e.g. `filter saddr`) removes only that one."),
  ),
 ]},
{
 "slug": "packet-sniffer", "title": "Packet sniffer", "group": "Diagnostics", "icon": "Security-Monitoring",
 "lead": "Capture packets on one or all interfaces to confirm what actually reaches and leaves the firewall.",
 "sections": [
  S("Syntax and verbosity",
    C("note", "`diagnose sniffer packet <interface> \"<filter>\" <verbosity> [count] [timestamp]`. **`Ctrl+C`** stops the capture. Count `0` means unlimited. Timestamp `a` is absolute (UTC), `l` is local time; leave it out for relative time."),
    T("Verbosity levels", ["Verbosity", "Shows"], [
      ["1", "Headers only"],
      ["3", "Headers and Ethernet payload"],
      ["4", "Headers and in/out interface name"],
      ["6", "Headers, Ethernet payload and interface name (good for Wireshark conversion)"],
    ]),
  ),
  S("Single host",
    I("By host", "Every packet to or from one IP, on any interface, with the interface name.",
      'diagnose sniffer packet any "host <ip>" 4',
      ['`diagnose sniffer packet any "host 10.211.12.68" 4`'], lv=1),
    I("By host, unlimited, absolute timestamp", "Runs until `Ctrl+C`, with UTC timestamps to line up against logs.",
      'diagnose sniffer packet any "host <ip>" 4 0 a',
      ['`diagnose sniffer packet any "host 10.211.12.68" 4 0 a`'], lv=2,
      note="With count `0` the capture never stops on its own. Keep the filter tight.", kind="warning"),
    I("By host with payload", "Full Ethernet payload, ready to convert into a pcap for Wireshark.",
      'diagnose sniffer packet any "host <ip>" 6 0 a',
      ['`diagnose sniffer packet any "host 10.211.12.68" 6 0 a`'], lv=2),
  ),
  S("Combined filters",
    I("Host and protocol (ICMP)", "Only ICMP to or from one IP. Handy to confirm whether pings arrive and get answered.",
      'diagnose sniffer packet any "host <ip> and icmp" 4',
      ['`diagnose sniffer packet any "host 201.55.34.141 and icmp" 4`'], lv=1),
    I("Between two hosts", "Only the conversation between two IPs, in both directions.",
      'diagnose sniffer packet any "host <ip-a> and host <ip-b>" 4',
      ['`diagnose sniffer packet any "host 201.55.34.141 and host 10.211.12.68" 4`'], lv=1),
  ),
 ]},
{
 "slug": "sessions", "title": "Sessions", "group": "Diagnostics", "icon": "Elephant-Flow",
 "lead": "Inspect, count and clear entries in the session table.",
 "sections": [
  S("List and stats",
    I("List active sessions", "Prints every session with its policy, NAT, interfaces and state. Set a filter first on a busy unit.",
      "diagnose sys session list",
      ['`diagnose sys session list | grep -c "session info"` counts them.']),
    I("Session statistics", "Totals, clashes and ephemeral drops. A rising clash count points to NAT port exhaustion.",
      "diagnose sys session stat",
      ["`diagnose sys session stat | grep -i clash`"]),
  ),
  S("Filter and clear",
    I("Clear all sessions", "Clears every session that matches the current filter, or **all** of them when no filter is set.",
      "diagnose sys session clear",
      ["Only after a filter, see the two blocks below."], lv=4, kind="caution",
      note="Without a filter this drops **every session** on the firewall. Set a filter first and check it with `diagnose sys session filter`."),
    I("Delete one session by ID", "Removes a single session. The ID comes from `diagnose sys session list`.",
      "diagnose sys session delete <session-id>",
      ["`diagnose sys session delete 0001a2b3`"], lv=3),
    I("Filter by destination IP, then clear", "Clears only the sessions going to one IP or a range. Running `filter` with no argument prints the active filter, so you can check it before the `clear`.",
      """
diagnose sys session filter clear
diagnose sys session filter dst <first-ip> <last-ip>
diagnose sys session filter
diagnose sys session clear
""",
      ["`diagnose sys session filter dst 10.3.79.165 10.3.79.185`"], lv=4),
    I("Filter by source IP, then clear", "Clears only the sessions coming from one IP or a range.",
      """
diagnose sys session filter clear
diagnose sys session filter src <first-ip> <last-ip>
diagnose sys session filter
diagnose sys session clear
""",
      ["`diagnose sys session filter src 10.3.79.165 10.3.79.185`"], lv=4),
  ),
 ]},
{
 "slug": "ping-traceroute", "title": "Ping, traceroute and telnet", "group": "Diagnostics", "icon": "Underlay-monitoring-performance",
 "lead": "Reachability tests sourced from the firewall itself.",
 "sections": [
  S("Ping",
    I("Simple ping", "ICMP echo from the firewall, using the routing table to pick the source.",
      "execute ping <ip-or-fqdn>", ["`execute ping 8.8.8.8`"]),
    I("Ping from a specific source", "Forces the source address. It must be an IP that **belongs to the firewall**.",
      """
execute ping-options source <interface-ip>
execute ping <dst-ip>
""", ["`execute ping-options source 10.11.100.232`"]),
    I("Back to defaults", "Resets every ping option set in this session.",
      "execute ping-options reset",
      ["`execute ping-options reset`, then `execute ping-options view-settings` to confirm."]),
  ),
  S("Traceroute",
    I("Traceroute", "Hop-by-hop path from the firewall.", "execute traceroute <ip-or-fqdn>", ["`execute traceroute 8.8.8.8`"]),
    I("Traceroute from a specific source", "Same as above, sourced from one of the firewall's own IPs.",
      """
execute traceroute-options source <interface-ip>
execute traceroute <dst-ip>
""", ["`execute traceroute-options source 10.11.100.232`"]),
  ),
  S("TCP port test",
    I("Telnet to test a TCP port", "Opens a TCP connection to check that a port answers.",
      "execute telnet <ip> <port>", ["`execute telnet 10.11.100.232 22`"]),
  ),
 ]},
# ---------------------------------------------------------------- SYSTEM
{
 "slug": "system-status", "title": "System and status", "group": "System", "icon": "Monitoring",
 "lead": "Version, resources, crash logs and process control.",
 "sections": [
  S("Device info",
    I("General status", "Firmware version, serial number, VDOM mode and HA mode.", "get system status",
      ["`get system status | grep -i version`"]),
    I("Performance status", "CPU, memory, session count and uptime.", "get system performance status",
      ["`get system performance status | grep -i uptime`"]),
    I("Hardware status", "Model, CPU, RAM and disk.", "get hardware status", ["`get hardware status | grep -i model`"]),
    I("System info subtree", "Admin sessions and similar runtime info.", "get system info <subcommand>",
      ["`get system info admin status`"]),
    I("Global settings", "Hostname, admin ports, timeouts and other global options.", "get system global",
      ["`get system global | grep -i admin`"]),
  ),
  S("GUI settings",
    I("Show security profile groups in the GUI", "Makes the profile group option visible in the policy editor.",
      """
config system settings
    set gui-security-profile-group enable
end
""", ["To hide them again, run the same block with `set gui-security-profile-group disable`."], lv=1),
  ),
  S("Crash and error logs",
    I("Read the crash log", "Daemon crashes and restarts, with timestamps.", "diagnose debug crashlog read",
      ["`diagnose debug crashlog read | grep -i application`"]),
    I("Read the config error log", "Lines the unit could not parse at boot. Worth checking after every upgrade.",
      "diagnose debug config-error-log read",
      ['`diagnose debug config-error-log read | grep -i "parse error"`']),
  ),
  S("CPU and memory",
    I("CPU and memory summary", "One-screen view of CPU, memory and the busiest processes.", "diagnose sys top-summary",
      ["`diagnose sys top-summary | grep -i wad`"]),
    I("CPU and memory per process", "Live process table, useful in conserve mode. Refreshes every `<seconds>`, `<count>` times, optionally showing only the top `<lines>` processes. Inside `top`: `c` sorts by CPU, `m` by memory, `q` quits.",
      "diagnose sys top <seconds> <count> [<lines>]",
      ["`diagnose sys top 5 30` or, top 3 only, `diagnose sys top 5 30 3`"]),
    I("Total memory", "Kernel memory counters.", "get hardware memory", ["`get hardware memory | grep -i MemFree`"]),
    I("Top memory consumers", "The `<count>` processes using the most memory.", "diagnose sys top-mem <count>",
      ["`diagnose sys top-mem 10`"]),
    I("Memory per process, detailed", "Detailed memory breakdown for every process.", "diagnose sys top-mem detail",
      ["`diagnose sys top-mem detail | grep -i ipsengine`"]),
    I("Conserve mode state and thresholds", "Whether the unit is in conserve mode and the thresholds that trigger it.",
      "diagnose hardware sysinfo conserve",
      ['`diagnose hardware sysinfo conserve | grep -i "conserve mode"`']),
    I("Interrupts per CPU", "Interrupt counters per core. Spots a NIC pinning a single core.",
      "diagnose hardware sysinfo interrupts", ["`diagnose hardware sysinfo interrupts | grep -i port1`"]),
  ),
  S("Restarting processes",
    I("Find a process ID", "Returns the PID of a daemon.", "diagnose sys process pidof <process>",
      ["`diagnose sys process pidof fnbamd`"]),
    I("Restart a process by PID", "Signal 11 makes the watchdog respawn the process.", "diagnose sys kill 11 <pid>",
      ["`diagnose sys kill 11 1834`"], lv=4, kind="warning",
      note="**Restarts the process.** Whatever it serves (authentication, IPS, web filter, VPN) stops for a moment. Prefer a maintenance window on production."),
    I("Restart a daemon through its test menu", "Option `99` restarts the daemon cleanly.", "diagnose test application <daemon> 99",
      ["`diagnose test application ipsmonitor 99` restarts the IPS engine. `dnsproxy` works the same way."], lv=4),
    I("Reboot the unit", "Full reboot.", "execute reboot", ["`execute reboot`, then answer `y`."], lv=4, kind="caution",
      note="**Last resort.** The unit goes offline until it boots again. Do it in a **maintenance window**."),
  ),
 ]},
{
 "slug": "interfaces-hardware", "title": "Interfaces and hardware", "group": "System", "icon": "CPU-Chip",
 "lead": "Interface state, addressing, NIC counters and throughput.",
 "sections": [
  S("Interface status",
    I("All interfaces", "IP, status and mode of every interface.", "get system interface",
      ["`get system interface | grep -i port3`"]),
    I("Interfaces with MTU, index and counters", "Kernel view of an interface: MTU, ifindex, RX/TX counters.",
      "diagnose netlink interface list <interface>", ["`diagnose netlink interface list port3`"]),
    I("All IPs owned by the firewall", "Every address configured on the unit's interfaces, secondaries included.",
      "diagnose ip address list", ["`diagnose ip address list | grep 10.11.100.`"]),
    I("Interface from the Linux side", "ifconfig-style output for one interface.", "fnsysctl ifconfig <interface>",
      ["`fnsysctl ifconfig port3`"]),
    I("Zones and their members", "Zone config filtered by text.", "show system zone | grep <text>",
      ["`show system zone | grep VLAN`"]),
  ),
  S("NIC and throughput",
    I("NIC details", "Speed, duplex, link state and error counters.", "diagnose hardware deviceinfo nic <port>",
      ["`diagnose hardware deviceinfo nic lan1`"]),
    I("Interface throughput test", "Runs iperf from the firewall against an iperf server.",
      "diagnose traffictest run -c <iperf-server>", ["`diagnose traffictest run -c 10.11.100.50`"], lv=3,
      note="The test fills the link while it runs. Avoid it on a saturated production circuit.", kind="warning"),
  ),
 ]},
{
 "slug": "sudo", "title": "Sudo (cross-VDOM)", "group": "System", "icon": "Keycard",
 "lead": "Run a command in another VDOM without switching to it.",
 "sections": [
  S(None,
    I("Run a command in another VDOM", "Executes the command in the context of `<vdom>` and returns to where you were.",
      "sudo <vdom> <command>", ["`sudo FILIAIS get router info routing-table details 10.0.0.1`"],
      note="The impact is the impact of the command you wrap. `sudo` itself changes nothing."),
  ),
 ]},
{
 "slug": "ha", "title": "HA (high availability)", "group": "System", "icon": "High-Availability",
 "lead": "Cluster state, sync and failover control.",
 "sections": [
  S("Status",
    I("HA status", "Cluster members, roles, priorities and uptime.", "get system ha status",
      ["`get system ha status | grep -i primary`"]),
    I("HA state per virtual cluster", "Role and state of each virtual cluster.", "diagnose sys ha dump-by vcluster",
      ["`diagnose sys ha dump-by vcluster | grep -i state`"]),
    I("Jump to another cluster member", "Opens a CLI session on another member.", "execute ha manage <member-id> <user>",
      ["`execute ha manage 0 jusantos`"]),
  ),
  S("Config sync",
    I("Config checksum on every member", "Compares configuration checksums to find out-of-sync members.",
      "diagnose sys ha checksum cluster", ["`diagnose sys ha checksum cluster | grep -i all`"]),
    I("Recalculate checksums", "Forces a recalculation when checksums look stale.", "diagnose sys ha checksum recalculate",
      ["`diagnose sys ha checksum recalculate`, then run `checksum cluster` again."], lv=2),
  ),
  S("Failover control",
    I("Set node priority", "Changes the priority of one member at runtime.", "execute ha set-priority <serial> <priority>",
      ["`execute ha set-priority FG4H0E5819900156 151`"], lv=3,
      note="With `override` enabled a priority change can move the primary role.", kind="warning"),
    I("Reset HA uptime", "Resets the uptime counter on this member, forcing a new election.", "diagnose sys ha reset-uptime",
      ["`diagnose sys ha reset-uptime` on the primary when `override` is off and you need the other node to take over."],
      lv=4, kind="caution", note="**Can trigger a failover.** Do it in a **maintenance window**."),
  ),
 ]},
{
 "slug": "firmware-upgrade", "title": "Firmware upgrade", "group": "System", "icon": "Updated",
 "lead": "Snapshot the unit before and after an upgrade, then compare both outputs.",
 "sections": [
  S(None,
    I("Pre and post-upgrade snapshot",
      "One block that captures status, resources, HA, sessions, routing, interfaces, FortiGuard, signatures, crash log, event log, SD-WAN, IPsec and BGP. Paste it into the console and save the output.",
      """
##Status -------------------------------------------------------------------------------------------
get system status

##Performance --------------------------------------------------------------------------------------
get system performance status

##Top Processes ------------------------------------------------------------------------------------
diagnose sys top 5 20 3

##HA Status ----------------------------------------------------------------------------------------
get system ha status

##Session Count ------------------------------------------------------------------------------------
get system session status

##Session Statistics -------------------------------------------------------------------------------
diagnose sys session stat

##Routing Table ------------------------------------------------------------------------------------
get router info routing-table all

##Physical Interfaces ------------------------------------------------------------------------------
get system interface physical

##FortiGuard Services ------------------------------------------------------------------------------
get system fortiguard-service status

##Signature Versions -------------------------------------------------------------------------------
diagnose autoupdate versions

##Crashlog -----------------------------------------------------------------------------------------
diagnose debug crashlog read

##Event Log Filter ---------------------------------------------------------------------------------
execute log filter category event

##Event Log Display --------------------------------------------------------------------------------
execute log display

##SD-WAN Health Check ------------------------------------------------------------------------------
diagnose sys sdwan health-check

##SD-WAN Service IPv4 ------------------------------------------------------------------------------
diagnose sys sdwan service4

##IPsec Tunnel Summary -----------------------------------------------------------------------------
get vpn ipsec tunnel summary

##IPsec Tunnel Details -----------------------------------------------------------------------------
get vpn ipsec tunnel details

##IPsec Tunnel List --------------------------------------------------------------------------------
diagnose vpn tunnel list

##IKE Gateway List ---------------------------------------------------------------------------------
diagnose vpn ike gateway list

##BGP Summary --------------------------------------------------------------------------------------
get router info bgp summary

##BGP Neighbors ------------------------------------------------------------------------------------
get router info bgp neighbors
""",
      ["Run it once before the upgrade, save the console output as `pre.txt`, run it again after the unit is back and save `post.txt`. Then check `diagnose debug config-error-log read` for lines the new firmware rejected."],
      note="`diagnose sys sdwan service4` exists from **7.4.4**; on older builds use `diagnose sys sdwan service`."),
  ),
 ]},
# ---------------------------------------------------------------- NETWORK
{
 "slug": "routing", "title": "Routing", "group": "Network", "icon": "Router",
 "lead": "Route lookup, RIB and FIB, static, policy routes, BGP and OSPF.",
 "sections": [
  S("Route lookup",
    I("Which route the firewall uses for an IP", "Longest-match lookup with next hop, interface and distance.",
      "get router info routing-table details <ip>", ["`get router info routing-table details 192.168.1.99`"]),
    I("Active routing table (RIB)", "Every active route.", "get router info routing-table all",
      ["`get router info routing-table all | grep 0.0.0.0/0`"]),
    I("Routing database, including inactive routes", "Shows routes that lost the selection, and why.",
      "get router info routing-table database", ["`get router info routing-table database | grep -i inactive`"]),
    I("Kernel forwarding table (FIB)", "What the kernel actually forwards with.", "get router info kernel",
      ["`get router info kernel | grep 10.11.100.`"]),
  ),
  S("Static",
    I("Static routes in the RIB", "Active static routes only.", "get router info routing-table static",
      ["`get router info routing-table static | grep port1`"]),
    I("Static route config", "Configured static routes, or one by ID.", "show router static [<id>]",
      ["`show router static 5`"]),
  ),
  S("Policy routes",
    I("Policy routes, including SD-WAN rules", "Kernel list of policy routes and SD-WAN rules, in evaluation order.",
      "diagnose firewall proute list", ["`diagnose firewall proute list | grep -i -A 10 port1`"]),
  ),
  S("BGP",
    I("Neighbor summary", "State, uptime and prefix count per neighbor.", "get router info bgp summary",
      ["`get router info bgp summary | grep 10.2.0.250`"]),
    I("Neighbor details", "State, timers and negotiated capabilities.", "get router info bgp neighbors [<neighbor-ip>]",
      ["`get router info bgp neighbors 10.2.0.250`"]),
    I("Advertised routes", "Prefixes sent to a neighbor.", "get router info bgp neighbors <neighbor-ip> advertised-routes",
      ["`get router info bgp neighbors 10.2.0.250 advertised-routes`"]),
    I("Received routes", "Prefixes received from a neighbor, before inbound policy.",
      "get router info bgp neighbors <neighbor-ip> received-routes",
      ["`get router info bgp neighbors 10.2.0.250 received-routes`"],
      note="**Needs** `set soft-reconfiguration enable` on the neighbor."),
    I("BGP table", "All paths, not just the best ones.", "get router info bgp network [<prefix>]",
      ["`get router info bgp network 10.10.0.0/16`"]),
    I("Soft clear, inbound", "Relearns routes from a neighbor without dropping the session.",
      "execute router clear bgp ip <neighbor-ip> soft in", ["`execute router clear bgp ip 10.2.0.250 soft in`"], lv=2),
  ),
  S("OSPF",
    I("Neighbors and adjacency state", "OSPF neighbors and their state.", "get router info ospf neighbor",
      ["`get router info ospf neighbor | grep -i full`"]),
    I("LSDB summary", "Link-state database, one line per LSA.", "get router info ospf database brief",
      ["`get router info ospf database brief | grep -i router`"]),
    I("OSPF routes in the RIB", "Active routes learned through OSPF.", "get router info routing-table ospf",
      ["`get router info routing-table ospf | grep 10.20.`"]),
  ),
 ]},
{
 "slug": "arp", "title": "ARP", "group": "Network", "icon": "IP-Address-Management",
 "lead": "ARP table and locating an IP anywhere in the configuration.",
 "sections": [
  S(None,
    I("Find an IP anywhere in the config", "`-f` prints the whole config block around each hit.", "show | grep -f <ip>",
      ["`show | grep -f 10.11.100.232`"]),
  ),
  S("ARP table",
    I("Full ARP table", "IP to MAC mappings per interface.", "get system arp", ["`get system arp | grep -i port3`"]),
    I("Filter by IP or range", "ARP entries for one IP or a prefix.", "get system arp | grep <ip-or-network>",
      ["`get system arp | grep 10.11.100.`"]),
  ),
 ]},
{
 "slug": "nat", "title": "NAT", "group": "Network", "icon": "Switching",
 "lead": "Central SNAT, virtual IPs and IP pools.",
 "sections": [
  S(None,
    I("IPs the firewall answers for", "Addresses the unit owns through VIPs and IP pools (proxy ARP).",
      "diagnose firewall iplist list", ["`diagnose firewall iplist list | grep 201.55.34.`"]),
  ),
  S("Central SNAT",
    I("Central SNAT table", "Central NAT rules, when central NAT is enabled.", "show firewall central-snat-map [<id>]",
      ["`show firewall central-snat-map 3`"]),
  ),
  S("Virtual IPs (DNAT)",
    I("Virtual IPs (DNAT)", "VIP config, or one VIP by name.", "show firewall vip [<name>]",
      ['`show firewall vip "VIP_WEB_443"`']),
  ),
  S("IP pools",
    I("IP pools and their type", "Every IP pool with its type (overload, one-to-one, PBA).",
      "diagnose firewall ippool-all list", ["`diagnose firewall ippool-all list | grep -i overload`"]),
    I("Sessions per IP pool", "Usage of one pool or all of them.", "diagnose firewall ippool-all stats [<pool>]",
      ['`diagnose firewall ippool-all stats "POOL_INTERNET"`']),
  ),
 ]},
{
 "slug": "dns", "title": "DNS", "group": "Network", "icon": "DNS",
 "lead": "Resolver settings, name resolution and the DNS proxy.",
 "sections": [
  S(None,
    C("note", "FortiGate has **no `nslookup`**. Resolve names with `execute ping` and check the resolver with the `dnsproxy` commands."),
  ),
  S("Resolution",
    I("DNS servers in use", "Configured system DNS servers.", "show system dns", ["`show system dns | grep primary`"]),
    I("Test name resolution", "Ping by name: the first line shows the resolved address.", "execute ping <fqdn>",
      ["`execute ping update.fortiguard.net`"]),
  ),
  S("DNS proxy",
    I("DNS proxy debug", "Shows every query the DNS proxy handles and the answer it got.",
      """
diagnose debug application dnsproxy -1
diagnose debug console timestamp enable
diagnose debug enable
""", ["Run the block and then `execute ping www.fortinet.com` from another session."], lv=2),
    I("DNS proxy test menu", "Lists every option of the DNS proxy test menu.", "diagnose test application dnsproxy <option>",
      ["`diagnose test application dnsproxy 1` clears the DNS cache."], lv=2),
    I("FQDN address cache", "Resolved addresses behind FQDN objects.", "diagnose test application dnsproxy 6",
      ["`diagnose test application dnsproxy 6 | grep -i microsoft`"]),
  ),
 ]},
{
 "slug": "dhcp", "title": "DHCP", "group": "Network", "icon": "Network-Security",
 "lead": "Debug the DHCP server.",
 "sections": [
  S(None,
    I("DHCP server debug", "Shows the DISCOVER/OFFER/REQUEST/ACK exchange.",
      """
diagnose debug reset
diagnose debug application dhcps -1
diagnose debug enable
""", ["Run it and then `ipconfig /renew` on the client to watch the exchange."], lv=2),
    I("Stop the debug", "Turns the DHCP debug off.", """
diagnose debug reset
diagnose debug disable
""", ["Run it once the client has its lease."]),
  ),
 ]},
{
 "slug": "sd-wan", "title": "SD-WAN and link monitor", "group": "Network", "icon": "SD-WAN",
 "lead": "Members, health checks, rules and link monitors.",
 "sections": [
  S("SD-WAN",
    I("SD-WAN members", "Member interfaces with gateway, status and priority.", "diagnose sys sdwan member",
      ["`diagnose sys sdwan member | grep -i port1`"]),
    I("SD-WAN health checks", "Latency, jitter and loss per member.", "diagnose sys sdwan health-check [<name>]",
      ['`diagnose sys sdwan health-check "Default_DNS"`']),
    I("SD-WAN rules and the member each one picked", "Rule state and the member currently selected.",
      "diagnose sys sdwan service4 [<rule-id>]", ["`diagnose sys sdwan service4 1`"],
      note="Use `service` instead of `service4` **before 7.4.4**."),
  ),
  S("Link monitor",
    I("Create a link monitor probe", "`gateway-ip` is the next hop; `server` is the IP being tested.",
      """
config system link-monitor
    edit "<probe-name>"
        set srcintf <interface>
        set gateway-ip <next-hop>
        set server <target-ip>
    next
end
""", [("code", """config system link-monitor
    edit "ProbeMPLS"
        set srcintf port1
        set gateway-ip 10.112.36.194
        set server 10.41.122.2
    next
end""")], lv=3,
      note="A failing probe removes the route it watches. Check the target answers before saving.", kind="warning"),
    I("Link monitor state", "Probe status, latency and loss.", "diagnose sys link-monitor status [<probe-name>]",
      ["`diagnose sys link-monitor status ProbeMPLS`"]),
  ),
 ]},
# ---------------------------------------------------------------- SECURITY
{
 "slug": "firewall-policy", "title": "Firewall policy", "group": "Security", "icon": "Policy-Creation",
 "lead": "Policies as the kernel sees them, and reordering rules.",
 "sections": [
  S("Kernel view",
    I("Policies as the kernel sees them", "Group 100004 holds the regular IPv4 policies.", "diagnose firewall iprope list <group>",
      ['`diagnose firewall iprope list 100004 | grep -A 5 "index=956"`']),
  ),
  S("Rule order",
    I("Move a rule", "Changes the evaluation order of a policy.", """
config firewall policy
    move <id> before <reference-id>
end
""", ["`move 956 before 905`"], lv=3,
      note="The first match wins. Moving a rule changes which traffic it catches.", kind="warning"),
  ),
 ]},
{
 "slug": "vpn", "title": "VPN", "group": "Security", "icon": "IPsec-VPN",
 "lead": "IPsec site-to-site and SSL-VPN.",
 "sections": [
  S("IPsec",
    C("note", "Applies to every IPsec tunnel, site-to-site and dial-up. For dial-up, use the instance name (`<phase1>_0`, `<phase1>_1`…) where a command asks for the tunnel name."),
    I("Debug IKE negotiation", "Phase 1 and phase 2 negotiation for one peer.", """
diagnose debug disable
diagnose debug reset
diagnose vpn ike log filter clear
diagnose vpn ike log filter dst-addr4 <local-ip>
diagnose vpn ike log filter rem-addr4 <peer-ip>
diagnose debug application ike -1
diagnose debug console timestamp enable
diagnose debug enable
""", [("code", """diagnose debug disable
diagnose debug reset
diagnose vpn ike log filter clear
diagnose vpn ike log filter dst-addr4 200.200.200.1
diagnose vpn ike log filter rem-addr4 201.55.34.141
diagnose debug application ike -1
diagnose debug console timestamp enable
diagnose debug enable""")], lv=1,
      note="From **7.4.1** the remote gateway filter is `rem-addr4`; older builds used `diagnose vpn ike log-filter dst-addr4 <peer-ip>`."),
    I("Check whether phase 1 is up", "IKE SA state for one tunnel.", 'diagnose vpn ike gateway list name "<vpn-name>"',
      ['`diagnose vpn ike gateway list name "VPN_DC-01"`']),
    I("Tunnel summary", "Phase 1 and phase 2 status, one line per selector.",
      'get vpn ipsec tunnel summary | grep -i -f "<vpn-name>"', ['`get vpn ipsec tunnel summary | grep -i -f "VPN_DC-01"`']),
    I("Phase 2 SAs, selectors and counters", "SPIs, selectors, encryption counters and lifetimes.",
      'diagnose vpn tunnel list name "<vpn-name>"', ['`diagnose vpn tunnel list name "VPN_DC-01"`']),
    I("Tunnel count per VDOM", "Number of tunnels up per VDOM.", "diagnose vpn tunnel stat",
      ["`diagnose vpn tunnel stat` right after a change, to see if the tunnel count dropped."]),
    I("Reset phase 1", "Renegotiates the whole tunnel.", 'diagnose vpn ike gateway clear name "<vpn-name>"',
      ['`diagnose vpn ike gateway clear name "VPN_DC-01"`'], lv=4, kind="warning",
      note="**Drops the tunnel.** Traffic over it stops until it renegotiates."),
    I("Flush phase 2 SAs", "Tears down the phase 2 SAs of one tunnel.", 'diagnose vpn tunnel flush "<vpn-name>"',
      ['`diagnose vpn tunnel flush "VPN_DC-01"`'], lv=4, kind="warning",
      note="**Tears down the phase 2 SAs.** Traffic over the tunnel stops until they are renegotiated."),
  ),
  S("IPsec dial-up",
    I("List dial-up instances", "One line per connected client. Each client gets its own instance of the phase 1, named `<phase1>_<n>`.",
      "diagnose vpn tunnel dialup-list <phase1-name>",
      ['`diagnose vpn tunnel dialup-list "VPN_RA"`']),
    I("Inspect one client instance", "Peer public IP, address handed out by mode-cfg, XAuth user and SA state for one client.",
      'diagnose vpn ike gateway list name "<phase1-name>_<n>"',
      ['`diagnose vpn ike gateway list name "VPN_RA_0"`']),
    I("Debug a dial-up phase 1 by name", "Client public IPs change, so filter by phase 1 name instead of address.", """
diagnose debug disable
diagnose debug reset
diagnose vpn ike log filter clear
diagnose vpn ike log filter name <phase1-name>
diagnose debug application ike -1
diagnose debug console timestamp enable
diagnose debug enable
""", ["To follow one client only, swap the name filter for `diagnose vpn ike log filter rem-addr4 189.40.12.7`."], lv=2,
      note="With a name filter every client of that phase 1 shows up. On a busy gateway, filter by the client's public IP."),
    I("Disconnect one dial-up client", "Clears a single client instance; the client has to reconnect.",
      'diagnose vpn ike gateway clear name "<phase1-name>_<n>"',
      ['`diagnose vpn ike gateway clear name "VPN_RA_0"`'], lv=3, kind="warning",
      note="Use the **instance** name. Clearing the parent phase 1 (`VPN_RA`) **drops every connected client**."),
  ),
  S("SSL-VPN",
    I("SSL-VPN general debug", "Authentication side of an SSL-VPN login.", """
diagnose debug reset
diagnose debug application fnbamd 255
diagnose debug enable
""", ["Add `diagnose vpn ssl debug-filter src-addr4 189.40.12.7` before `enable` to follow one user only."], lv=2),
    I("List logged-in users", "Connected users with their index.", "execute vpn sslvpn list",
      ["`execute vpn sslvpn list`, then pick the index to drop with `execute vpn sslvpn del-tunnel <index>`."]),
    I("Live monitor", "User, source IP, tunnel IP and duration.", "get vpn ssl monitor",
      ["`get vpn ssl monitor | grep -i jusantos`"]),
    I("SSL-VPN statistics", "Current and peak users and connections.", "diagnose vpn ssl statistics",
      ["`diagnose vpn ssl statistics | grep -i max`"]),
    I("Drop every SSL-VPN session", "Disconnects all SSL-VPN users.", "execute vpn sslvpn del-all",
      ["`execute vpn sslvpn del-all` after changing the SSL-VPN portal, so users reconnect with the new settings."],
      lv=4, kind="warning", note="**Disconnects every SSL-VPN user** at once."),
  ),
 ]},
{
 "slug": "authentication", "title": "Authentication", "group": "Security", "icon": "Identity-Access",
 "lead": "Local users, SAML, FSSO and FortiClient EMS.",
 "sections": [
  S("Local users",
    I("Local user and password debug", "Authentication daemons and SSL-VPN together.", """
diagnose debug reset
diagnose debug console timestamp enable
diagnose debug application fnbamd -1
diagnose debug application authd -1
diagnose debug application sslvpn -1
diagnose debug enable
""", ["Add `diagnose vpn ssl debug-filter src-addr4 <user-ip>` before `enable` to keep only one user in the output."], lv=2),
  ),
  S("SAML",
    I("SAML authentication debug", "Admin or portal SAML login through httpsd and samld.", """
diagnose debug application httpsd -1
diagnose debug application samld -1
diagnose debug console timestamp enable
diagnose debug enable
""", ["Run the block, log in through the IdP once, and look for the `samld` assertion lines."], lv=2),
    I("SSL-VPN with SAML", "SAML daemon and SSL-VPN, filtered to one user.", """
diagnose vpn ssl debug-filter src-addr4 <user-ip>
diagnose debug application samld -1
diagnose debug application sslvpn -1
diagnose debug enable
""", ["`diagnose vpn ssl debug-filter src-addr4 189.40.12.7`"], lv=1),
  ),
  S("FSSO",
    I("FSSO collector status", "Connection state of each FSSO collector agent.", """
diagnose debug enable
diagnose debug authd fsso server-status
""", ["`diagnose debug authd fsso server-status | grep -i connected`"], lv=1),
  ),
  S("FortiClient EMS",
    I("EMS connector debug", "Fabric connector to EMS.", """
diagnose debug application fcnacd -1
diagnose debug console timestamp enable
diagnose debug enable
""", ["Run it and then hit **Refresh** on the EMS connector in the GUI."], lv=2),
    I("Verify the EMS certificate and connection", "Checks the EMS certificate and connectivity.", "execute fctems verify <ems-name>",
      ["`execute fctems verify EMS01`"]),
  ),
 ]},
{
 "slug": "web-filter", "title": "Web filter and profiles", "group": "Security", "icon": "Web-Filtering",
 "lead": "FortiGuard, web filter logs, URL filter tables and engine versions.",
 "sections": [
  S("FortiGuard",
    I("FortiGuard rating servers and connectivity", "Rating server list with RTT, plus reachability of the FortiGuard hosts.", """
diagnose debug rating
execute ping service.fortiguard.net
execute ping update.fortiguard.net
execute ping guard.fortinet.net
""", ["`diagnose debug rating | grep -i -A 3 service`"]),
    I("Web filter service status", "License and service state.", "get webfilter status",
      ['`get webfilter status | grep -i "license"`']),
    I("Update debug", "Signature and database downloads.", """
diagnose debug application update -1
diagnose debug enable
execute update-now
""", ["Run the block and watch for `upd_comm` lines that end in an error."], lv=3,
      note="`execute update-now` can reload the AV and IPS engines when new packages arrive."),
  ),
  S("Web filter logs",
    I("Web filter category in the logs", "Shows only web filter log entries.", """
execute log filter category utm-webfilter
execute log display
""", ["`execute log filter category utm-webfilter` followed by `execute log filter field srcip 10.211.12.68`, then `execute log display`."]),
  ),
  S("URL filter",
    I("Find an FQDN in firewall objects", "FQDN objects and their resolved IPs.", "diagnose firewall fqdn list | grep -i -f <domain>",
      ["`diagnose firewall fqdn list | grep -i -f youtube`"]),
    I("Show web filter profiles", "Profile config, or one profile by name.", "show webfilter profile [<profile>]",
      ['`show webfilter profile "default"`']),
    I("Create a URL filter table", "`edit 0` takes the next free ID. Use `set type wildcard` when the URL has `*`; an exact URL keeps the default type.", """
config webfilter urlfilter
    edit 0
        set name "<table-name>"
        config entries
            edit 1
                set url "<url>"
                set type wildcard
            next
        end
    next
end
""", ["RAVPN-WEB-PROF table:", ("code", """config webfilter urlfilter
    edit 0
        set name "RAVPN-WEB-PROF"
        config entries
            edit 1
                set url "*.qualys.com"
                set type wildcard
            next
            edit 2
                set url "*.santandergatewayft.com.br"
                set type wildcard
            next
            edit 3
                set url "download.docker.com"
                set type wildcard
            next
            edit 4
                set url "*.redhat.com"
                set type wildcard
            next
            edit 5
                set url "reinf.receita.fazenda.gov.br"
            next
            edit 6
                set url "preprodefdreinf.receita.fazenda.gov.br"
            next
            edit 7
                set url "maps.googleapis.com"
                set type wildcard
            next
            edit 8
                set url "totvs.logistica.totvs.app"
                set type wildcard
            next
            edit 9
                set url "gefcoindustria.logistica.totvs.app"
                set type wildcard
            next
            edit 10
                set url "admin.rac.totvs.app"
                set type wildcard
            next
            edit 11
                set url "40.121.71.32"
            next
            edit 12
                set url "*argoit.com.br*"
                set type wildcard
            next
            edit 14
                set url "*api.unidas.com.br*"
                set type wildcard
            next
            edit 15
                set url "*multirio.com.br*"
                set type wildcard
            next
        end
    next
end""")], lv=2),
    I("Check the generated ID", "Shows the table and the ID `edit 0` assigned.", "show webfilter urlfilter [<id>]",
      ["`show webfilter urlfilter 3`"]),
    I("Attach the table to a profile", "Links a URL filter table to a web filter profile.", """
config webfilter profile
    edit "<profile>"
        config web
            set urlfilter-table <table-id>
        end
    next
end
""", ['`edit "RAVPN-WEB"` with `set urlfilter-table 3`'], lv=3,
      note="Takes effect at once on every policy using the profile.", kind="warning"),
  ),
  S("Security profile engines",
    I("AV, IPS and app control versions", "Engine and signature versions for every security service.", "diagnose autoupdate versions",
      ['`diagnose autoupdate versions | grep -i -A 4 "IPS Attack Engine"`']),
  ),
 ]},
{
 "slug": "logging", "title": "Logging", "group": "Security", "icon": "FortiAnalyzer",
 "lead": "Log daemon, syslog, test logs and log filters.",
 "sections": [
  S("Log daemon",
    I("Logging daemon debug", "miglogd handles disk, FortiAnalyzer and syslog output.", """
diagnose debug application miglogd -1
diagnose debug enable
""", ["Run it while `diagnose log test` fires, to see where each log goes."], lv=2),
    I("Generate test logs", "Sends a set of sample logs to every configured destination.", "diagnose log test",
      ["`diagnose log test`, then check that the entries show up on the syslog server or FortiAnalyzer."]),
  ),
  S("Syslog",
    I("Syslog server settings", "Configured syslog destination and options.", "get log syslogd setting",
      ["`get log syslogd setting | grep -i server`"]),
  ),
  S("Log display",
    I("Filter logs by field before displaying", "Narrows `execute log display` to one field value.", """
execute log filter field <field> <value>
execute log display
""", ["`execute log filter field dstport 443`"]),
    I("Reset log filters", "Clears every log filter set in this session.", "execute log filter reset",
      ["`execute log filter reset` before building a new filter, so old fields don't linger."]),
  ),
 ]},
# ---------------------------------------------------------------- AUTOMATION
{
 "slug": "automation-stitch", "title": "Automation stitch", "group": "Automation", "icon": "Fabric-Automation",
 "lead": "Debug stitches that don't fire.",
 "sections": [
  S(None,
    I("Debug a stitch that doesn't fire", "Shows trigger evaluation and action results in autod.", """
diagnose debug reset
diagnose debug application autod -1
diagnose debug enable
""", ["Start the block, then cause the event the trigger waits for (an admin login, for instance)."], lv=2),
  ),
 ]},
{
 "slug": "rest-api", "title": "REST API", "group": "Automation", "icon": "API",
 "lead": "Browser-based REST calls against the admin GUI session.",
 "sections": [
  S(None,
    I("Show an IPsec PSK in plain text", "Returns the phase1-interface object with the pre-shared key decoded. You must be logged in to the GUI in the **same browser**.",
      "https://<firewall-ip>:<admin-port>/api/v2/cmdb/vpn.ipsec/phase1-interface/<vpn-name>?plain-text-password=1",
      [("code", """https://192.168.253.253:11443/api/v2/cmdb/vpn.ipsec/phase1-interface/VPN_DC-01?plain-text-password=1
https://192.168.1.99:11443/api/v2/cmdb/vpn.ipsec/phase1-interface/VPN_DC-WCS?plain-text-password=1""")],
      lv=3, kind="caution", lang="URL",
      note="This **reveals the pre-shared key in clear text**. Don't paste the output into tickets or chats, and clear it from the screen and browser history afterwards."),
  ),
 ]},
]

STOP_DEBUG = "diagnose debug disable\ndiagnose debug reset"

LEVELS = [
  ("None", "Read only. `get`, `show` and list commands. Safe at any time."),
  ("Low", "Tightly filtered debug or capture, cosmetic setting. Light CPU load; stop it when you're done."),
  ("Medium", "Unfiltered or long-running debug, routing refresh, cache flush. Loads the CPU on a busy unit."),
  ("High", "Changes what traffic matches, or cuts single connections and users. Needs a change ticket."),
  ("Outage", "Takes a service down: daemon restart, tunnel reset, session clear, SSL-VPN drop, reboot, failover. Maintenance window only."),
]
