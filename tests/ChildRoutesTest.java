package org.flaskandlamp.child;

import java.io.IOException;
import java.net.SocketTimeoutException;
import java.util.ArrayList;
import java.util.List;
import javax.net.ssl.SSLHandshakeException;

/** Synthetic endpoints, no network access or Android device required. */
public final class ChildRoutesTest {
    static void check(boolean ok) {
        if (!ok) throw new AssertionError();
    }

    static final class Gateway implements ChildRoutes.Endpoint<String> {
        final List<String> calls = new ArrayList<>();
        Exception first, second;
        Gateway(Exception first, Exception second) { this.first = first; this.second = second; }
        public String send(boolean remote, String action) throws Exception {
            calls.add((remote ? "tail/" : "lan/") + action);
            check(calls.size() <= 2);
            Exception failure = calls.size() == 1 ? first : second;
            if (failure != null) throw failure;
            return "ok";
        }
        void exercise(String action, boolean enabled, Exception expected, String... routes) throws Exception {
            try {
                check(ChildRoutes.post(action, enabled, this).equals("ok"));
                check(expected == null);
            } catch (Exception failure) {
                if (failure != expected) throw failure;
            }
            check(calls.equals(List.of(routes)));
        }
    }

    public static void main(String[] args) throws Exception {
        ChildRoutes.Offline timeout = new ChildRoutes.Offline(new SocketTimeoutException());
        ChildRoutes.Offline mismatch = new ChildRoutes.Offline(new SSLHandshakeException("test certificate"));
        ChildRoutes.Unpaired denied = new ChildRoutes.Unpaired();
        IOException lostReply = new SocketTimeoutException();
        for (String action : List.of("status", "request")) {
            String lan = "lan/" + action, tail = "tail/" + action;
            new Gateway(null, null).exercise(action, true, null, lan);
            new Gateway(timeout, null).exercise(action, false, timeout, lan);
            new Gateway(timeout, null).exercise(action, true, null, lan, tail);
            new Gateway(mismatch, null).exercise(action, true, null, lan, tail);
            new Gateway(timeout, denied).exercise(action, true, denied, lan, tail);
            new Gateway(timeout, mismatch).exercise(action, true, mismatch, lan, tail);
            new Gateway(lostReply, null).exercise(action, true, lostReply, lan);
        }
        new Gateway(denied, null).exercise("status", true, null, "lan/status", "lan/pair");
        new Gateway(denied, timeout).exercise("status", true, timeout, "lan/status", "lan/pair");
        new Gateway(denied, null).exercise("request", true, denied, "lan/request");
        Gateway direct = new Gateway(null, null);
        try {
            ChildRoutes.post("pair", true, direct);
            throw new AssertionError();
        } catch (IOException expected) { check(direct.calls.isEmpty()); }

        List<String> hosts = new ArrayList<>();
        check(ChildRoutes.classroom("home", "", h -> { throw timeout; }).equals("home"));
        check(ChildRoutes.classroom("home", "away", hosts::add).equals("home"));
        check(hosts.equals(List.of("home")));
        hosts.clear();
        check(ChildRoutes.classroom("home", "away", h -> {
            hosts.add(h);
            if (h.equals("home")) throw mismatch;
        }).equals("away"));
        check(hosts.equals(List.of("home", "away")));
        try {
            ChildRoutes.classroom("home", "away", h -> { throw timeout; });
            throw new AssertionError();
        } catch (ChildRoutes.Offline expected) { check(expected == timeout); }
        System.out.println("Child route selection, enrollment and non-replay checks passed");
    }
}
