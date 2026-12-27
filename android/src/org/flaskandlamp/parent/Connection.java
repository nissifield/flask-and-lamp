package org.flaskandlamp.parent;

import android.content.Context;
import android.content.SharedPreferences;
import java.util.function.BooleanSupplier;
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
    private final ServerAddress.Routes routes;
    private String pairingIv;
    private boolean discovered;
    private final java.util.Map<ServerAddress,SSLSocketFactory> factories=new java.util.HashMap<>();
    private String token, session;

    Connection(String invite) throws Exception {
        String[] parts = invite.trim().split(":", -1);
        if (parts.length != 4 || !parts[0].equals("FL1") ||
                !ServerAddress.accepts(parts[1]) ||
                !parts[2].matches("[0-9a-f]{64}") || !parts[3].matches("[0-9a-f]{64}"))
            throw new IllegalArgumentException("Invalid invitation.");
        routes = new ServerAddress.Routes(new ServerAddress(parts[1],parts[2]));
        token = parts[3];
    }

    private Connection(ServerAddress.Routes routes,String limited) throws IOException {
        if(!limited.matches("[0-9a-f]{64}"))throw new IOException();
        this.routes=routes.copy();
        token=limited;
    }

    private SSLSocketFactory factory(ServerAddress address) throws Exception {
        SSLSocketFactory cached=factories.get(address);
        if(cached!=null)return cached;
        String fingerprint=address.fingerprint;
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
        SSLSocketFactory factory=context.getSocketFactory();
        factories.put(address,factory);
        return factory;
    }

    static final class Reply {
        final int status;
        final String text;
        Reply(int status, String text) { this.status=status; this.text=text; }
    }

    Reply post(String path, String data) throws Exception {
        if (!path.matches("/[a-z]+(/[a-z]+)?")) throw new IOException();
        return routes.post(path,attempt->send(attempt,path,data));
    }

    private Reply send(ServerAddress.Attempt attempt,String path,String data) throws Exception {
        String host=attempt.address.host;
        HttpsURLConnection c=(HttpsURLConnection)new URL("https://"+host+":8843"+path).openConnection(Proxy.NO_PROXY);
        c.setSSLSocketFactory(factory(attempt.address));
        c.setInstanceFollowRedirects(false);
        boolean discover=path.equals("/routes");
        c.setConnectTimeout(discover ? 3000 : 6000);
        c.setReadTimeout(discover ? 3000 : 45000);
        c.setRequestMethod("POST");
        c.setRequestProperty("Authorization", "Bearer "+token);
        c.setRequestProperty("Content-Type","application/json");
        if (session!=null) c.setRequestProperty("X-Lamp-Session",session);
        c.setDoOutput(true);
        byte[] bytes=data.getBytes(StandardCharsets.UTF_8);
        c.setFixedLengthStreamingMode(bytes.length);
        try {
            try(OutputStream out=c.getOutputStream()){
                // TLS and hostname checks precede the first byte of the fixed-length body.
                attempt.writing=true;
                out.write(bytes);
            }
            int status=c.getResponseCode();
            attempt.responded=true;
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
        return new Connection(routes,new JSONObject(reply.text).getString("secret"));
    }

    void pair(Context ctx) throws Exception {
        Reply r=post("/pair","{}");
        if(r.status!=200)throw new IllegalArgumentException("This invitation expired or was already used.");
        token=new JSONObject(r.text).getString("secret");
        if(!token.matches("[0-9a-f]{64}"))throw new IOException();
        savePairing(ctx);
    }

    private void savePairing(Context ctx) throws Exception {
        ServerAddress address=routes.original;
        KeyGenerator generator=KeyGenerator.getInstance("AES","AndroidKeyStore");
        generator.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setUnlockedDeviceRequired(true).build());
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE,generator.generateKey());
        byte[] cipherText=cipher.doFinal(("FL1:"+address.host+":"+address.fingerprint+":"+token).getBytes(StandardCharsets.UTF_8));
        pairingIv=Base64.encodeToString(cipher.getIV(),Base64.NO_WRAP);
        if(!ctx.getSharedPreferences("private",0).edit()
                .remove("routes").remove("routesIv")
                .putString("iv",pairingIv)
                .putString("data", Base64.encodeToString(cipherText,Base64.NO_WRAP)).commit())
            throw new IOException("Could not save pairing");
    }

    private static Key key() throws Exception {
        KeyStore store=KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        return store.getKey(ALIAS,null);
    }

    // Keep the original FL1 ciphertext and IV intact. The app PIN proof is tied to that IV.
    private static String decrypt(SharedPreferences prefs,Key key,String iv,String data,String pairing) throws Exception {
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE,key,new GCMParameterSpec(128,Base64.decode(iv,Base64.NO_WRAP)));
        if(pairing!=null)cipher.updateAAD(pairing.getBytes(StandardCharsets.UTF_8));
        return new String(cipher.doFinal(Base64.decode(prefs.getString(data,""),Base64.NO_WRAP)),StandardCharsets.UTF_8);
    }

    static synchronized Connection saved(Context ctx) throws Exception {
        SharedPreferences prefs=ctx.getSharedPreferences("private",0);
        Key key=key();
        String iv=prefs.getString("iv","");
        Connection saved=new Connection(decrypt(prefs,key,iv,"data",null));
        saved.pairingIv=iv;
        if(prefs.contains("routes")){
            try {
                String record=decrypt(prefs,key,prefs.getString("routesIv",""),"routes",iv);
                saved.routes.restore(record);
                saved.discovered=true;
            } catch(Exception ignored) {
                // Never use a damaged encrypted record.
            }
        }
        if(!saved.discovered){
            // Optional private build. The original FL1 host AND pin must match the asset.
            try(BufferedReader reader=new BufferedReader(new InputStreamReader(
                    ctx.getAssets().open("server-routes.txt"),StandardCharsets.US_ASCII))){
                String record=reader.readLine();
                if(record!=null && reader.readLine()==null)saved.routes.restore(record);
            } catch(IOException|IllegalArgumentException ignored){
                // Stock APKs and other households keep the original single route.
            }
        }
        return saved;
    }

    void discover(Context ctx,BooleanSupplier active) {
        if(discovered || pairingIv==null || session==null || !active.getAsBoolean())return;
        try {
            Reply reply=post("/routes","{}");
            if(reply.status!=200 || !active.getAsBoolean())return;
            JSONObject json=new JSONObject(reply.text);
            ServerAddress lan=new ServerAddress(json.getString("lan"),json.getString("lan_pin"));
            ServerAddress tail=new ServerAddress(json.getString("tail"),json.getString("tail_pin"));
            routes.install(lan,tail,false);
            String record=lan.host+":"+lan.fingerprint+":"+tail.host+":"+tail.fingerprint;
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.ENCRYPT_MODE,key());
            cipher.updateAAD(pairingIv.getBytes(StandardCharsets.UTF_8));
            byte[] encrypted=cipher.doFinal(record.getBytes(StandardCharsets.UTF_8));
            synchronized(Connection.class){
                SharedPreferences prefs=ctx.getSharedPreferences("private",0);
                if(!active.getAsBoolean() || !pairingIv.equals(prefs.getString("iv","")))return;
                discovered=prefs.edit().putString("routesIv",Base64.encodeToString(cipher.getIV(),Base64.NO_WRAP))
                        .putString("routes",Base64.encodeToString(encrypted,Base64.NO_WRAP)).commit();
            }
        } catch(Exception ignored) {
            // Optional upgrade. Older gateways and temporary outages must not prevent opening.
        }
    }

    static synchronized void forget(Context ctx) throws Exception {
        ctx.stopService(new android.content.Intent(ctx,Alerts.class));
        KeyStore store=KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        store.deleteEntry(ALIAS);
        ctx.getSharedPreferences("private",0).edit().clear().apply();
    }
}
