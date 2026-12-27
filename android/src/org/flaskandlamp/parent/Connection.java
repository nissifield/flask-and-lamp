package org.flaskandlamp.parent;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.io.*;
import java.net.*;
import java.security.*;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import java.nio.charset.StandardCharsets;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import javax.net.ssl.*;
import org.json.*;

final class Connection {
    private static final String ALIAS = "lamp-parent";
    private final String host, fingerprint;
    private String token, session;
    private final SSLSocketFactory factory;

    Connection(String invite) throws Exception {
        String[] parts = invite.trim().split(":", -1);
        if (parts.length != 4 || !parts[0].equals("FL1") ||
                !ServerAddress.accepts(parts[1]) ||
                !parts[2].matches("[0-9a-f]{64}") || !parts[3].matches("[0-9a-f]{64}"))
            throw new IllegalArgumentException("Invalid invitation.");
        host = parts[1];
        fingerprint = parts[2];
        token = parts[3];
        byte[] pin = new byte[32];
        for (int i=0; i<32; i++) pin[i]=(byte)Integer.parseInt(fingerprint.substring(2*i, 2*i+2),16);
        SSLContext context = SSLContext.getInstance("TLS");
        context.init(null, new TrustManager[]{new X509TrustManager() {
            public void checkServerTrusted(X509Certificate[] chain, String auth) throws CertificateException {
                if (chain == null || chain.length == 0) throw new CertificateException();
                chain[0].checkValidity();
                try {
                    if (!MessageDigest.isEqual(pin, MessageDigest.getInstance("SHA-256").digest(chain[0].getEncoded())))
                        throw new CertificateException("Wrong server certificate");
                } catch (NoSuchAlgorithmException e) { throw new CertificateException(e); }
            }
            public void checkClientTrusted(X509Certificate[] c, String type) throws CertificateException {
                throw new CertificateException();
            }
            public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
        }}, null);
        factory = context.getSocketFactory();
    }

    static final class Reply {
        final int status;
        final String text;
        Reply(int status, String text) { this.status=status; this.text=text; }
    }

    Reply post(String path, String data) throws Exception {
        if (!path.matches("/[a-z]+(/[a-z]+)?")) throw new IOException();
        HttpsURLConnection c=(HttpsURLConnection)new URL("https://"+host+":8843"+path).openConnection(Proxy.NO_PROXY);
        c.setSSLSocketFactory(factory);
        c.setInstanceFollowRedirects(false);
        c.setConnectTimeout(6000);
        c.setReadTimeout(45000);
        c.setRequestMethod("POST");
        c.setRequestProperty("Authorization", "Bearer "+token);
        c.setRequestProperty("Content-Type","application/json");
        if (session!=null) c.setRequestProperty("X-Lamp-Session",session);
        c.setDoOutput(true);
        byte[] bytes=data.getBytes(StandardCharsets.UTF_8);
        c.setFixedLengthStreamingMode(bytes.length);
        try {
            try(OutputStream out=c.getOutputStream()){out.write(bytes);}
            int status=c.getResponseCode();
            ByteArrayOutputStream buf=new ByteArrayOutputStream();
            try(InputStream in=status>=400?c.getErrorStream():c.getInputStream()){
                if (in==null) throw new IOException();
                byte[] chunk=new byte[8192];
                int n;
                while((n=in.read(chunk))!=-1){
                    if(buf.size()+n>6*1024*1024)throw new IOException();
                    buf.write(chunk,0,n);
                }
            }
            String text=buf.toString("UTF-8");
            if(status==200 && path.equals("/open")){
                JSONObject json=new JSONObject(text);
                session=json.getString("key");
                json.put("key","native");
                text=json.toString();
            }
            return new Reply(status,text);
        } finally {c.disconnect();}
    }

    Connection alerts() throws Exception {
        Reply reply=post("/alerts/start","{}");
        if(reply.status!=200)throw new IOException();
        return new Connection("FL1:"+host+":"+fingerprint+":"+new JSONObject(reply.text).getString("secret"));
    }

    void pair(Context ctx) throws Exception {
        Reply r=post("/pair","{}");
        if(r.status!=200)throw new IllegalArgumentException("This invitation expired or was already used.");
        token=new JSONObject(r.text).getString("secret");
        KeyGenerator generator=KeyGenerator.getInstance("AES","AndroidKeyStore");
        generator.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setUnlockedDeviceRequired(true).build());
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE,generator.generateKey());
        byte[] cipherText=cipher.doFinal(("FL1:"+host+":"+fingerprint+":"+token).getBytes(StandardCharsets.UTF_8));
        if(!ctx.getSharedPreferences("private",0).edit()
                .putString("iv", Base64.encodeToString(cipher.getIV(),Base64.NO_WRAP))
                .putString("data", Base64.encodeToString(cipherText,Base64.NO_WRAP)).commit())
            throw new IOException("Could not save pairing");
    }

    static Connection saved(Context ctx) throws Exception {
        android.content.SharedPreferences prefs=ctx.getSharedPreferences("private",0);
        KeyStore store=KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE,store.getKey(ALIAS,null),
                    new GCMParameterSpec(128,Base64.decode(prefs.getString("iv",""),Base64.NO_WRAP)));
        return new Connection(new String(cipher.doFinal(Base64.decode(prefs.getString("data",""),Base64.NO_WRAP)),
                                         StandardCharsets.UTF_8));
    }

    static void forget(Context ctx) throws Exception {
        ctx.stopService(new android.content.Intent(ctx,Alerts.class));
        KeyStore store=KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        store.deleteEntry(ALIAS);
        ctx.getSharedPreferences("private",0).edit().clear().apply();
    }
}
