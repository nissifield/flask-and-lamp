package org.flaskandlamp.parent;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.Arrays;
import javax.crypto.Mac;
import javax.crypto.SecretKey;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

/** Local PIN policy. The HMAC key stays in Android Keystore. */
final class ParentPin {
    static final int MAX_TRIES = 5;
    private static final int ITERATIONS = 600000;

    private ParentPin() {}

    static boolean valid(char[] pin) {
        if (pin.length < 6 || pin.length > 12) return false;
        for (char c : pin) if (c < '0' || c > '9') return false;
        return true;
    }

    static byte[] salt() {
        byte[] salt = new byte[16];
        new SecureRandom().nextBytes(salt);
        return salt;
    }

    static byte[] proof(char[] pin, byte[] salt, String pairing, SecretKey key) throws GeneralSecurityException {
        if (!valid(pin) || salt.length != 16 || pairing.isEmpty()) throw new GeneralSecurityException();
        PBEKeySpec spec = new PBEKeySpec(pin, salt, ITERATIONS, 256);
        byte[] derived = null;
        try {
            derived = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(key);
            mac.update(pairing.getBytes(StandardCharsets.US_ASCII));
            return mac.doFinal(derived);
        } finally {
            spec.clearPassword();
            if (derived != null) Arrays.fill(derived, (byte) 0);
        }
    }

    // Return seconds remaining, or -1 when the phone credential is required.
    static int waitSeconds(int failures, long lastAttempt, long now) {
        if (failures >= MAX_TRIES || failures < 0) return -1;
        if (failures < 3) return 0;
        if (now < lastAttempt) return -1; // Rebooted during a delay.
        long delay = failures == 3 ? 30000L : 60000L;
        return (int) ((Math.max(0, delay - (now - lastAttempt)) + 999) / 1000);
    }
}
