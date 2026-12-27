package org.flaskandlamp.parent;

public class ServerAddressTest {
    public static void main(String[] args) {
        for (String ip : new String[]{"10.0.2.2", "172.16.0.1", "172.31.255.254", "192.168.1.30",
                "100.64.0.1", "100.127.255.254"}) {
            if (!ServerAddress.accepts(ip)) throw new AssertionError(ip);
        }
        for (String ip : new String[]{"100.63.255.255", "100.128.0.0", "100.064.1.1", "100.64.1.256",
                "100.64.1.1.", "100.64.1", "100.64.1.-1", "8.8.8.8", "172.32.1.1", "192.169.1.1",
                "localhost", "127.0.0.1", "::1", "169.254.1.1", "0.0.0.0", "10.0.0.1.example.org"}) {
            if (ServerAddress.accepts(ip)) throw new AssertionError(ip);
        }
    }
}
