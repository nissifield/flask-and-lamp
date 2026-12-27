package org.flaskandlamp.parent;

import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Arrays;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;

/** JVM checks use temporary random material. Android supplies the real non-exportable key. */
public final class ParentPinTest {
    private static void check(boolean condition) {
        if (!condition) throw new AssertionError();
    }

    public static void main(String[] args) throws Exception {
        SecureRandom random = new SecureRandom();
        for (int length = 0; length <= 16; length++) {
            char[] digits = new char[length];
            Arrays.fill(digits, '0');
            check(ParentPin.valid(digits) == (length >= 6 && length <= 12));
            if (length > 0) {
                digits[0] = 'x';
                check(!ParentPin.valid(digits));
            }
        }

        KeyGenerator generator = KeyGenerator.getInstance("HmacSHA256");
        generator.init(256);
        SecretKey key = generator.generateKey();
        char[] pin = new char[9];
        for (int i = 0; i < pin.length; i++) pin[i] = (char) ('0' + random.nextInt(10));
        byte[] salt = ParentPin.salt();
        byte[] proof = ParentPin.proof(pin, salt, "first", key);
        check(proof.length == 32);
        check(MessageDigest.isEqual(proof, ParentPin.proof(pin, salt, "first", key)));
        check(!MessageDigest.isEqual(proof, ParentPin.proof(pin, ParentPin.salt(), "first", key)));
        check(!MessageDigest.isEqual(proof, ParentPin.proof(pin, salt, "replacement", key)));
        check(!MessageDigest.isEqual(proof, ParentPin.proof(pin, salt, "first", generator.generateKey())));
        pin[0] = pin[0] == '9' ? '0' : (char) (pin[0] + 1);
        check(!MessageDigest.isEqual(proof, ParentPin.proof(pin, salt, "first", key)));
        Arrays.fill(pin, '\0');

        long start = 500000L;
        for (int i = 0; i < 3; i++) check(ParentPin.waitSeconds(i, start, start) == 0);
        check(ParentPin.waitSeconds(3, start, start) == 30);
        check(ParentPin.waitSeconds(3, start, start + 29999) == 1);
        check(ParentPin.waitSeconds(3, start, start + 30000) == 0);
        check(ParentPin.waitSeconds(4, start, start) == 60);
        check(ParentPin.waitSeconds(4, start, start + 60000) == 0);
        check(ParentPin.waitSeconds(4, start, start - 1) == -1);
        check(ParentPin.waitSeconds(5, start, start + 86400000) == -1);
        check(ParentPin.waitSeconds(-1, start, start) == -1);
        System.out.println("App PIN format, salt, key and pairing isolation, verification and retry delays passed.");
    }
}
