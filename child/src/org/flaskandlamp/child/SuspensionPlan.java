package org.flaskandlamp.child;

import java.util.HashSet;
import java.util.Set;

/** Restrict only locally approved packages. Preserve any other administrator's decisions. */
final class SuspensionPlan {
    static final long TTL = 45 * 60_000L, RETRY = 60_000L;

    // New restrictions require a recent gateway time. Release uses elapsed time instead.
    static boolean current(long now, long sent) {
        return now > 0 && sent > 0 && Math.abs(now - sent) < TTL / 1000;
    }

    interface Device {
        boolean owner();
        boolean eligible(String id);
        boolean suspended(String id);
        Set<String> failed(Set<String> ids, boolean suspend);
        void save(Set<String> owned, long deadline);
    }

    static void update(Device device, Set<String> previous, Set<String> requested, long now) {
        if (previous.isEmpty() && requested.isEmpty()) return;
        if (!previous.isEmpty() && requested.isEmpty()) {
            // A boot broadcast or the expiry alarm may be our only release opportunity.
            // If Android cannot answer yet, keep our ledger and arrange another try.
            try {
                reconcile(device, previous, requested, now);
            } catch (RuntimeException unavailable) {
                device.save(previous, now + RETRY);
            }
        } else {
            reconcile(device, previous, requested, now);
        }
    }

    private static void reconcile(Device device, Set<String> previous, Set<String> requested, long now) {
        if (!device.owner()) return;
        Set<String> held = new HashSet<>(), add = new HashSet<>(), remove = new HashSet<>();
        for (String id : previous) {
            if (device.suspended(id)) {
                held.add(id);
                if (!requested.contains(id) || !device.eligible(id)) remove.add(id);
            }
        }
        for (String id : requested) {
            if (!held.contains(id) && device.eligible(id) && !device.suspended(id)) add.add(id);
        }

        if (!remove.isEmpty()) {
            Set<String> failed = device.failed(remove, false);
            held.removeAll(remove);
            held.addAll(failed);
            if (!failed.isEmpty()) {
                device.save(held, now + RETRY);
                return;
            }
        }
        if (!add.isEmpty()) {
            held.addAll(add);
            // Arm recovery first. Never make a change we cannot subsequently undo.
            device.save(held, now + RETRY);
            held.removeAll(device.failed(add, true));
        }
        device.save(held, held.isEmpty() ? 0 : now + TTL);
    }
}
