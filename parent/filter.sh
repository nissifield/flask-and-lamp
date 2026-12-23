# Template for one Dropbear forced command. Lines join with spaces.
# Use single quotes only. Dropbear retains escapes inside the key option.
set -eu; umask 077;
d=/var/run/lamp_sites_TAG; port=PORT;
mkdir -p $d; [ ! -L $d ] && ls -nd $d | grep -Eq '^drwx------ +[0-9]+ +0 ' || exit 1;
cd $d;
running() {
[ -f pid ] && pid=$(cat pid) && grep -Fq $d/rules /proc/$pid/cmdline;
};
stop() {
nft destroy table ip lamp_sites_TAG;
if running; then kill $pid; fi;
rm -f rules pid;
};
case ${SSH_ORIGINAL_COMMAND-} in
lamp-sites-stop) stop; rmdir $d; echo stopped-TAG; exit;;
lamp-sites-check|lamp-sites-renew) LEASE_CHECKS ;;
*) exit 1;; esac;
ip=$(ip -o -4 addr show dev $lan | awk 'NR==1 {print $4}' | cut -d/ -f1);
[ -n ${ip:-} ];
tmp=$(mktemp $d/new.XXXXXX); trap 'rm -f $tmp' EXIT;
echo server=$ip#53 >$tmp;
awk -v b=block -v a=allow -v addr=address=/ -v srv=server=/ -v end=/ -v pass=/# '
NR>5000 || NF!=2 || length($2)>253 || $2 !~ /^[a-z0-9-]+([.][a-z0-9-]+)+$/ {exit 1}
$1==b {print addr $2 end;next}
$1==a {print srv $2 pass;next}
{exit 1} END {if(!NR) exit 1}' >>$tmp;
apply() {
echo 'destroy table ip lamp_sites_TAG; create table ip lamp_sites_TAG;
add set ip lamp_sites_TAG clients { type ether_addr; flags timeout; timeout 90s; };
add chain ip lamp_sites_TAG redirect_dns { type nat hook prerouting priority -105; policy accept; };
add rule ip lamp_sites_TAG redirect_dns iifname '$lan' ip saddr DEVICE_IP ether saddr @clients ip daddr '$ip' meta l4proto { udp, tcp } th dport 53 counter redirect to :'$port';
add chain ip lamp_sites_TAG guard { type filter hook input priority -5; policy accept; };
add rule ip lamp_sites_TAG guard iifname != lo ip daddr '$ip' meta l4proto { udp, tcp } th dport '$port' ct original proto-dst != 53 drop;
add element ip lamp_sites_TAG clients { DEVICE_MAC }' | nft $1 -f -;
};
if [ $SSH_ORIGINAL_COMMAND = lamp-sites-check ]; then
dnsmasq --test -C $tmp; apply -c; echo ready-TAG; exit;
fi;
if ! running || ! cmp -s rules $tmp; then
dnsmasq --test -C $tmp; stop; mv $tmp rules;
dnsmasq -C $d/rules -x $d/pid -u dnsmasq -z -a $ip -p $port -h -R -c 0
--log-facility=/dev/null --host-record=lamp-check.invalid,127.0.0.2;
fi;
running && nslookup -type=A lamp-check.invalid $ip:$port | grep -Fq 'Address: 127.0.0.2' || exit 1;
apply ''; echo active-TAG
