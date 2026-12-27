package org.flaskandlamp.child;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.io.*;
import java.net.Proxy;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.security.SecureRandom;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.spec.GCMParameterSpec;
import javax.net.ssl.HttpsURLConnection;
import org.json.JSONObject;

final class ChildApi {
    private static final String ALIAS = "my-lamp-device";
    private static final String AES = "AES/GCM/NoPadding";

    // Generate a child-only bearer locally before enrollment so a lost reply is recoverable.
    private static synchronized String token(Context ctx) throws Exception {
        SharedPreferences prefs = ctx.getSharedPreferences("child", Context.MODE_PRIVATE);
        KeyStore keys = KeyStore.getInstance("AndroidKeyStore");
        keys.load(null);
        Cipher cipher = Cipher.getInstance(AES);
        byte[] secret;
        if (prefs.contains("data") && keys.containsAlias(ALIAS)) {
            cipher.init(Cipher.DECRYPT_MODE, keys.getKey(ALIAS, null),
                new GCMParameterSpec(128, Base64.decode(prefs.getString("iv", ""), Base64.NO_WRAP)));
            secret = cipher.doFinal(Base64.decode(prefs.getString("data", ""), Base64.NO_WRAP));
        } else {
            secret = new byte[32];
            new SecureRandom().nextBytes(secret);
            KeyGenerator generator = KeyGenerator.getInstance("AES", "AndroidKeyStore");
            generator.init(new KeyGenParameterSpec.Builder(ALIAS,
                KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
            cipher.init(Cipher.ENCRYPT_MODE, generator.generateKey());
            byte[] encrypted = cipher.doFinal(secret);
            if (!prefs.edit().putString("iv", Base64.encodeToString(cipher.getIV(), Base64.NO_WRAP))
                    .putBoolean("enrolled", false)
                    .putString("data", Base64.encodeToString(encrypted, Base64.NO_WRAP)).commit())
                throw new IOException();
        }
        StringBuilder hex = new StringBuilder();
        for (byte b : secret) hex.append(Integer.toHexString(256 + (b & 255)).substring(1));
        return hex.toString();
    }

    static synchronized JSONObject post(Context ctx, String action) throws Exception {
        String bearer = token(ctx);
        SharedPreferences prefs = ctx.getSharedPreferences("child", Context.MODE_PRIVATE);
        // Existing installations have a stored token but no enrollment flag.
        boolean enrolled = prefs.getBoolean("enrolled", true);
        boolean remote = enrolled && !ctx.getString(R.string.tail_server).isEmpty();
        try {
            JSONObject status = ChildRoutes.post(action, remote,
                (tail, route) -> send(ctx, route, bearer, tail));
            if (!enrolled) prefs.edit().putBoolean("enrolled", true).apply();
            Wellbeing.apply(ctx, status);
            return status;
        } catch (ChildRoutes.Offline offline) {
            if (!enrolled) throw new ChildRoutes.Unpaired();
            throw offline;
        } catch (ChildRoutes.Unpaired error) {
            Wellbeing.apply(ctx, null);
            throw error;
        }
    }

    private static JSONObject send(Context ctx, String action, String bearer, boolean tail) throws Exception {
        String host = ctx.getString(tail ? R.string.tail_server : R.string.server);
        if (host.isEmpty() || (tail && action.equals("pair"))) throw new IOException();
        X509Certificate certificate;
        try (InputStream in = ctx.getResources().openRawResource(tail ? R.raw.tail_gateway : R.raw.gateway)) {
            certificate = (X509Certificate) CertificateFactory.getInstance("X.509").generateCertificate(in);
        }
        HttpsURLConnection c = (HttpsURLConnection) new URL("https://" + host + ":8843/child/" + action)
            .openConnection(Proxy.NO_PROXY);
        c.setConnectTimeout(tail ? 5000 : 2200);
        c.setReadTimeout(5000);
        c.setInstanceFollowRedirects(false);
        c.setUseCaches(false);
        c.setRequestMethod("POST");
        c.setRequestProperty("Content-Type", "application/json");
        c.setRequestProperty("Authorization", "Bearer " + bearer);
        c.setDoOutput(true);
        JSONObject bodyData = new JSONObject();
        if (action.equals("status")) bodyData.put("activity", Wellbeing.report(ctx));
        byte[] bytes = bodyData.toString().getBytes(StandardCharsets.UTF_8);
        c.setFixedLengthStreamingMode(bytes.length);
        try {
            ChildRoutes.connect(c, certificate);
            // No retry after the write begins, even if the reply is lost.
            try (OutputStream out = c.getOutputStream()) { out.write(bytes); }
            int code = c.getResponseCode();
            if (code == 403) throw new ChildRoutes.Unpaired();
            if (code != 200) throw new IOException();
            ByteArrayOutputStream body = new ByteArrayOutputStream();
            byte[] chunk = new byte[1024];
            try (InputStream in = c.getInputStream()) {
                int n;
                while ((n = in.read(chunk)) != -1) {
                    if (body.size() + n > 16384) throw new IOException();
                    body.write(chunk, 0, n);
                }
            }
            return new JSONObject(body.toString(StandardCharsets.UTF_8.name()));
        } finally { c.disconnect(); }
    }
}
