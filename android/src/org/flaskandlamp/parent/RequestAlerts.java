package org.flaskandlamp.parent;

import java.util.Collections;
import java.util.Set;

/** Remember dismissed alerts, but restore a notice we withdrew during an outage. */
final class RequestAlerts {
    enum Action { CLEAR, SHOW, KEEP }
    private Set<String> known = Collections.emptySet();
    private String cursor = "{}";

    String cursor() { return cursor; }

    Action received(Set<String> pending, String response) {
        boolean fresh = !known.containsAll(pending);
        known = pending;
        cursor = response;
        return pending.isEmpty() ? Action.CLEAR : fresh ? Action.SHOW : Action.KEEP;
    }

    void offline(boolean withdrawingNotification) {
        if (withdrawingNotification) known = Collections.emptySet();
        // Request an immediate snapshot on reconnect, even when the IDs are unchanged.
        cursor = "{}";
    }
}
