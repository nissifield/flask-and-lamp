package org.flaskandlamp.parent;

import java.io.IOException;
import java.net.SocketTimeoutException;
import javax.net.ssl.SSLHandshakeException;
import java.util.ArrayList;
import java.util.List;

public class ServerAddressTest {
    private static final ServerAddress LAN = new ServerAddress("192.168.1.10", "a".repeat(64));
    private static final ServerAddress TAIL = new ServerAddress("100.100.1.1", "b".repeat(64));

    private static void require(boolean condition) {
        if (!condition) throw new AssertionError();
    }

    private static void invalid(Runnable action) {
        try { action.run(); throw new AssertionError("Invalid route accepted"); }
        catch (IllegalArgumentException expected) {}
    }

    private static void routes() throws Exception {
        ServerAddress.Routes fresh = new ServerAddress.Routes(TAIL);
        invalid(() -> new ServerAddress(LAN.host, "a".repeat(63)));
        invalid(() -> new ServerAddress(TAIL.host, "g".repeat(64)));
        invalid(() -> fresh.install(TAIL, LAN, true));
        invalid(() -> fresh.install(TAIL, TAIL, true));
        invalid(() -> fresh.install(LAN, LAN, true));
        invalid(() -> fresh.install(LAN, new ServerAddress(TAIL.host, LAN.fingerprint), true));
        invalid(() -> fresh.install(LAN, new ServerAddress("100.64.0.1", TAIL.fingerprint), true));
        require(!fresh.dual());
        List<String> calls = new ArrayList<>();
        try {
            fresh.post("/open", a -> { calls.add(a.address.host); throw new IOException(); });
            throw new AssertionError();
        } catch (IOException expected) { require(calls.equals(List.of(TAIL.host))); }

        fresh.install(LAN, TAIL, false);
        require(fresh.post("/pairings", a -> a.address) == TAIL);
        String bundled = LAN.host + ":" + LAN.fingerprint + ":" + TAIL.host + ":" + TAIL.fingerprint;
        ServerAddress.Routes saved = new ServerAddress.Routes(TAIL);
        invalid(() -> saved.restore(bundled + ":extra"));
        invalid(() -> saved.restore(bundled.replace(TAIL.fingerprint, LAN.fingerprint)));
        invalid(() -> saved.restore(bundled.replace(TAIL.host, "100.64.0.123")));
        require(!saved.dual());
        saved.restore(bundled);
        require(saved.post("/open", a -> a.address.host).equals(LAN.host));
        invalid(() -> saved.install(new ServerAddress(LAN.host, TAIL.fingerprint), TAIL, false));
        saved.install(LAN, TAIL, false);
        require(saved.post("/pairings", a -> a.address) == LAN);
        ServerAddress.Routes listener = saved.copy();
        require(listener.post("/alerts", a -> {
            if (a.address == LAN) throw new IOException();
            return a.address;
        }) == TAIL);
        require(listener.post("/alerts", a -> a.address) == TAIL);
        require(saved.post("/pairings", a -> a.address) == LAN);
        calls.clear();
        try {
            listener.post("/alerts", a -> {
                calls.add(a.address.host);
                throw new java.net.HttpRetryException("unauthorized", 401);
            });
            throw new AssertionError();
        } catch (java.net.HttpRetryException expected) { require(calls.equals(List.of(TAIL.host))); }

        ServerAddress.Routes local = new ServerAddress.Routes(LAN);
        invalid(() -> local.install(new ServerAddress(LAN.host, TAIL.fingerprint), TAIL, true));
        invalid(() -> local.install(new ServerAddress("10.1.2.3", LAN.fingerprint), TAIL, true));
        local.install(LAN, TAIL, true);
        calls.clear();
        int opened = local.post("/open", a -> {
            calls.add(a.address.host);
            if (a.address == LAN) throw new SSLHandshakeException("wrong LAN certificate");
            require(a.address == TAIL);
            return 200;
        });
        require(opened == 200 && calls.equals(List.of(LAN.host, TAIL.host)));
        require(local.post("/pairings", a -> a.address) == TAIL);
        require(local.post("/alerts/start", a -> {
            if (a.address == TAIL) throw new SocketTimeoutException();
            return a.address;
        }) == LAN);
        require(local.post("/alerts", a -> {
            a.writing = true;
            if (a.address == LAN) throw new IOException("interrupted long poll");
            return a.address;
        }) == TAIL);
        for (int status : new int[]{401,403,404,409,503}) {
            calls.clear();
            int result = local.post("/open", a -> { calls.add(a.address.host); return status; });
            require(result == status && calls.equals(List.of(TAIL.host)));
        }
        for (String path : new String[]{"/open","/alerts/start","/time/approve","/save","/logout","/pairings"}) {
            calls.clear();
            try {
                local.post(path, a -> {
                    calls.add(a.address.host);
                    a.writing = true;
                    // Even a read cannot fall back once the server has returned a status.
                    a.responded = path.equals("/pairings");
                    throw new IOException("reply lost");
                });
                throw new AssertionError("lost reply ignored");
            } catch (IOException expected) { require(calls.equals(List.of(TAIL.host))); }
        }
        calls.clear();
        try {
            local.post("/open", a -> { calls.add(a.address.host); throw new SocketTimeoutException(); });
            throw new AssertionError();
        } catch (SocketTimeoutException expected) { require(calls.equals(List.of(TAIL.host, LAN.host))); }
    }

    public static void main(String[] args) throws Exception {
        for (String ip : new String[]{"10.0.2.2", "172.16.0.1", "172.31.255.254", "192.168.1.30",
                "100.64.0.1", "100.127.255.254"}) {
            if (!ServerAddress.accepts(ip)) throw new AssertionError(ip);
        }
        for (String ip : new String[]{"100.63.255.255", "100.128.0.0", "100.064.1.1", "100.64.1.256",
                "100.64.1.1.", "100.64.1", "100.64.1.-1", "8.8.8.8", "172.32.1.1", "192.169.1.1",
                "localhost", "127.0.0.1", "::1", "169.254.1.1", "0.0.0.0", "10.0.0.1.example.org"}) {
            if (ServerAddress.accepts(ip)) throw new AssertionError(ip);
        }
        routes();
        System.out.println("Address validation, pairing continuity, failover and replay checks passed.");
    }
}
