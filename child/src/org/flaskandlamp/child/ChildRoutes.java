package org.flaskandlamp.child;

import java.io.IOException;
import java.security.GeneralSecurityException;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLContext;
import javax.net.ssl.TrustManager;
import javax.net.ssl.X509TrustManager;

/** Only a failed connection before the first body byte permits switching routes. */
final class ChildRoutes {
    static final class Offline extends IOException {
        Offline(Exception cause) { super(cause); }
    }

    static final class Unpaired extends Exception {}

    static void connect(HttpsURLConnection connection, X509Certificate pin)
            throws GeneralSecurityException, Offline {
        // Match the exact gateway leaf inside the handshake, before sending headers.
        // The platform hostname verifier must still check the selected IP.
        SSLContext tls = SSLContext.getInstance("TLS");
        tls.init(null, new TrustManager[]{new X509TrustManager() {
            public void checkServerTrusted(X509Certificate[] chain, String type) throws CertificateException {
                if (chain == null || chain.length == 0 || !pin.equals(chain[0]))
                    throw new CertificateException("Wrong gateway certificate");
                pin.checkValidity();
            }
            public void checkClientTrusted(X509Certificate[] chain, String type) throws CertificateException {
                throw new CertificateException();
            }
            public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
        }}, null);
        connection.setSSLSocketFactory(tls.getSocketFactory());
        try {
            connection.connect();
        } catch (IOException unavailable) {
            throw new Offline(unavailable);
        }
    }

    interface Endpoint<T> {
        T send(boolean remote, String action) throws Exception;
    }

    static <T> T post(String action, boolean remoteEnabled, Endpoint<T> endpoint) throws Exception {
        if (!"status".equals(action) && !"request".equals(action)) throw new IOException();
        try {
            return endpoint.send(false, action);
        } catch (Offline offline) {
            if (!remoteEnabled) throw offline;
            return endpoint.send(true, action);
        } catch (Unpaired denied) {
            // Only a LAN status denial can start the existing enrollment flow.
            if (!"status".equals(action)) throw denied;
            return endpoint.send(false, "pair");
        }
    }

    interface Probe {
        void connect(String host) throws IOException;
    }

    static String classroom(String lan, String tail, Probe probe) throws IOException {
        if (tail.isEmpty()) return lan;
        try {
            probe.connect(lan);
            return lan;
        } catch (IOException offline) {
            probe.connect(tail);
            return tail;
        }
    }
}
