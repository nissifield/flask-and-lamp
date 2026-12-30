# Template for one Dropbear forced command. Lines join with spaces.
# Single quotes only. Dropbear retains escapes inside the key option.
# Lines starting with WEEK are included only for a dual-purpose key.
set -eu; umask 077;
t=TAG; p=PORT; f=lamp_sites_$t; a=$SSH_ORIGINAL_COMMAND;
WEEK w=lamp_week_$t;
dir() {
d=/var/run/$f;
mkdir -p $d; [ ! -L $d ] && ls -nd $d | grep -Eq '^drwx------ +[0-9]+ +0 ' || exit 1;
cd $d;
};
live() {
[ -f pid ] && pid=$(cat pid) && grep -Fq $d/rules /proc/$pid/cmdline;
};
stop() {
nft destroy table ip $f; if live; then kill $pid; fi; rm -f rules pid;
};
case $a in
lamp-sites-stop) dir; stop; rmdir $d; echo stopped-$t; exit;;
WEEK lamp-week-resume) nft destroy table ip $w; echo released-$t; exit;;
lamp-sites-check|lamp-sites-renewWEEK_ACTIONS) LEASE_CHECKS ;;
*) exit 1;; esac;
op=; case $a in *check) op=-c;; esac;
apply() {
echo destroy table ip $1';table ip '$1' {set clients {type ether_addr;flags timeout;timeout 90s;elements={DEVICE_MAC};};' $2 '}' | nft $op -f -;
};
WEEK case $a in lamp-week-*)
WEEK apply $w 'chain a {type filter hook forward priority -1;iifname '$lan' oifname '$wan' ip saddr DEVICE_IP ether saddr @clients ct state new reject;};';
WEEK if [ x$op = x-c ]; then echo ready-$t; uci -q get system.@system[0].zonename; date '+%s %z'; else echo paused-$t; fi; exit;; esac;
dir;
ip=$(ip -o -4 addr show dev $lan | awk -F'[ /]+' 'NR==1{print $4}');
[ -n ${ip:-} ];
q=$(mktemp $d/XXXXXX); trap 'rm -f $q' EXIT;
awk -v x=address=/ -v y=server=/ -v e=/ -v z=/$ip#53 -v u=server=$ip#53
FEED -v r=server=FEED_IP#1535
'
FEED NR==1&&/^(hagezi|social|both)$/ {u=r (/^h/?3:/^s/?4:5);f=1;next}
NR-f>5000||NF!=2||length($2)>253||$2!~/^[a-z0-9-]+([.][a-z0-9-]+)+$/ {exit 1}
/^block / {print x $2 e;next}
/^allow / {print y $2 z;next}
{exit 1} END {if(!NR)exit 1;print u}' >$q;
FEED n=$(tail -1 $q|cut -d= -f2|tr '#' :);case $n in *:1535?) nslookup -type=A lamp-nsfw.test $n|grep -Fq 127.0.0.3;;esac;
if [ x$op = x-c ]; then dnsmasq --test -C $q;
else
if ! live || ! cmp -s rules $q; then
dnsmasq --test -C $q; stop; mv $q rules;
dnsmasq -C $d/rules -x $d/pid -u dnsmasq -z -a $ip -p $p -h -R -c 0
--log-facility=/dev/null --host-record=lamp.invalid,127.0.0.2;
fi;
live && nslookup -type=A lamp.invalid $ip:$p | grep -Fq 'Address: 127.0.0.2' || exit 1;
fi;
apply $f 'chain a {type nat hook prerouting priority -105;iifname '$lan' ip saddr DEVICE_IP ether saddr @clients ip daddr '$ip' meta l4proto {udp,tcp} th dport 53 counter redirect to :'$p';};
chain b {type filter hook input priority -5;iifname != lo ip daddr '$ip' meta l4proto {udp,tcp} th dport '$p' ct original proto-dst != 53 drop;};';
if [ x$op = x-c ]; then echo ready-$t; else echo active-$t; fi
