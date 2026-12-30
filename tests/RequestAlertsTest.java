package org.flaskandlamp.parent;

import java.util.Set;
import static org.flaskandlamp.parent.RequestAlerts.Action.*;

public final class RequestAlertsTest {
    private static void check(boolean condition) {
        if (!condition) throw new AssertionError();
    }

    public static void main(String[] args) {
        RequestAlerts alerts = new RequestAlerts();
        Set<String> one = Set.of("a");
        String cursor = "[\"a\"]";
        check(alerts.received(one, cursor) == SHOW);
        check(alerts.cursor().equals(cursor));
        check(alerts.received(one, cursor) == KEEP);
        alerts.offline(true);
        alerts.offline(false);
        check(alerts.cursor().equals("{}"));
        check(alerts.received(one, cursor) == SHOW);
        // A parent already dismissed this one. Only new requests should alert again.
        alerts.offline(false);
        check(alerts.received(one, cursor) == KEEP);
        check(alerts.received(Set.of("a","b"), "[\"a\",\"b\"]") == SHOW);
        check(alerts.received(one, cursor) == KEEP);
        alerts.offline(true);
        check(alerts.received(Set.of(), "[]") == CLEAR);
        check(alerts.received(one, cursor) == SHOW);
        System.out.println("Request notification recovery passed");
    }
}
