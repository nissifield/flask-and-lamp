package org.flaskandlamp.parent;

import java.io.IOException;

/** Parse only canonical IPv4 literals. Never resolve a name supplied in a QR code. */
final class ServerAddress {
    final String host, fingerprint;

    ServerAddress(String host, String fingerprint) {
        if (!accepts(host) || fingerprint == null || !fingerprint.matches("[0-9a-f]{64}"))
            throw new IllegalArgumentException("Invalid server address or certificate.");
        this.host = host;
        this.fingerprint = fingerprint;
    }

    boolean tail() { return host.startsWith("100."); }

    static boolean accepts(String host) {
        if (host == null) return false;
        String[] parts = host.split("\\.", -1);
        if (parts.length != 4) return false;
        for (String part : parts) {
            if (!part.matches("0|[1-9][0-9]{0,2}") || Integer.parseInt(part) > 255) return false;
        }
        int first = Integer.parseInt(parts[0]);
        int second = Integer.parseInt(parts[1]);
        return first == 10 || (first == 172 && second >= 16 && second <= 31)
            || (first == 192 && second == 168)
            || (first == 100 && second >= 64 && second <= 127);
    }

    static final class Attempt {
        final ServerAddress address;
        boolean writing, responded;
        Attempt(ServerAddress address) { this.address = address; }
    }

    interface Send<T> { T send(Attempt attempt) throws Exception; }

    /** One instance per unlocked planner or listener. Each address has its own certificate. */
    static final class Routes {
        final ServerAddress original;
        private ServerAddress lan, tail, current;

        Routes(ServerAddress original) { this.original = current = original; }

        boolean dual() { return lan != null; }

        Routes copy() {
            Routes copy = new Routes(original);
            copy.lan = lan;
            copy.tail = tail;
            copy.current = current;
            return copy;
        }

        void restore(String record) {
            String[] fields = record.split(":", -1);
            if (fields.length != 4) throw new IllegalArgumentException("Invalid routes.");
            install(new ServerAddress(fields[0], fields[1]), new ServerAddress(fields[2], fields[3]), true);
        }

        void install(ServerAddress local, ServerAddress remote, boolean newSession) {
            ServerAddress match = original.tail() ? remote : local;
            if (local.tail() || !remote.tail() || !original.host.equals(match.host)
                    || !original.fingerprint.equals(match.fingerprint))
                throw new IllegalArgumentException("Routes do not match this pairing.");
            ServerAddress working = current.tail() ? remote : local;
            if (!newSession && (!current.host.equals(working.host) || !current.fingerprint.equals(working.fingerprint)))
                throw new IllegalArgumentException("Route changed during discovery.");
            lan = local;
            tail = remote;
            // Keep the current peer for the session that discovered the other address.
            current = newSession ? lan : working;
        }

        <T> T post(String path, Send<T> send) throws Exception {
            Attempt first = new Attempt(current);
            try {
                return send.send(first);
            } catch (IOException unavailable) {
                if (!dual() || first.responded || unavailable instanceof java.net.HttpRetryException) throw unavailable;
                ServerAddress other = current == lan ? tail : lan;
                // A lost reply does not establish that a change failed. Only polls can be replayed.
                if (first.writing && !path.equals("/alerts") && !path.equals("/pairings"))
                    throw unavailable;
                T result = send.send(new Attempt(other));
                current = other;
                return result;
            }
        }
    }
}
