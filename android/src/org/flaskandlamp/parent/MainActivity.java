package org.flaskandlamp.parent;

import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.*;
import android.text.InputType;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import javax.net.ssl.SSLException;
import org.json.JSONObject;

public final class MainActivity extends Activity {
    private static final int CREAM=0xfffffdf6, GREEN=0xff194d40, DARK=0xff203e35;
    private static final String ORIGIN="https://planner.invalid";
    private final ExecutorService network=Executors.newSingleThreadExecutor();
    private final Handler timer=new Handler(Looper.getMainLooper());
    private final Runnable lock=()->close("Planner locked.");
    private WebView web;
    private FrameLayout root;
    private Button open;
    private TextView note;
    private EditText invite;
    private String export;
    private PlannerUnlock unlock;
    private Connection connection;
    private ValueCallback<Uri[]> upload;
    private volatile int generation;
    private boolean authBusy;
    private long backgroundAt;
    private static final long GRACE = 60000;
    private boolean expired(){
        return backgroundAt != 0 && (SystemClock.elapsedRealtime()-backgroundAt >= GRACE
                || getSystemService(KeyguardManager.class).isDeviceLocked());
    }

    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        root=new FrameLayout(this);
        root.setBackgroundColor(CREAM);
        root.setOnApplyWindowInsetsListener((v,i)->{
            v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),
                         i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());
            return i.consumeSystemWindowInsets();
        });
        setContentView(root);
        unlock=new PlannerUnlock(this,network,this::home);
        home("");
    }

    private int dp(int n){return Math.round(getResources().getDisplayMetrics().density*n);}
    private TextView text(LinearLayout parent,String value,int size){
        TextView t=new TextView(this);
        t.setText(value);
        t.setTextColor(DARK);
        t.setTextSize(size);
        t.setLineSpacing(dp(3),1);
        t.setPadding(0,dp(7),0,dp(7));
        parent.addView(t);
        return t;
    }
    private Button button(LinearLayout parent,String name,boolean primary,Runnable click){
        Button b=new Button(this);
        b.setText(name); b.setTextSize(16); b.setAllCaps(false);
        b.setTextColor(primary?Color.WHITE:GREEN);
        GradientDrawable bg=new GradientDrawable();
        bg.setColor(primary?GREEN:CREAM);bg.setStroke(dp(1),GREEN);bg.setCornerRadius(dp(13));
        b.setBackground(bg);
        LinearLayout.LayoutParams params=new LinearLayout.LayoutParams(-1,dp(52));
        params.topMargin=dp(12);
        parent.addView(b,params);
        b.setOnClickListener(v->{if(!authBusy)click.run();});
        return b;
    }
    private boolean paired(){return getSharedPreferences("private",0).contains("data");}
    private void home(String status){
        root.removeAllViews();
        authBusy=false;
        unlock.cancel();
        ScrollView scroll=new ScrollView(this);
        LinearLayout panel=new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(26),dp(30),dp(26),dp(28));
        scroll.addView(panel);
        ImageView icon=new ImageView(this);
        icon.setImageResource(R.drawable.lamp);
        panel.addView(icon,dp(85),dp(85));
        text(panel,"FLASK AND LAMP    /    PARENT",12).setTypeface(Typeface.DEFAULT_BOLD);
        text(panel,paired()?"Family planner":"Pair your phone",34).setTypeface(Typeface.SERIF);
        invite=null;
        if(paired()){
            text(panel,getSharedPreferences("private",0).contains("routes")
                    ? "Home Wi-Fi first, then Tailscale automatically. Keep Tailscale on when away. Unlock again if you switch networks."
                    : "Try home Wi-Fi first. If your original pairing needs Tailscale, connect it for the first unlock to save both networks.",17);
            open=button(panel,"Unlock planner",true,()->authenticate(null));
            if(unlock.alternative())button(panel,"Use phone lock",false,()->phoneOnly(()->connect(null)));
            button(panel,"Unlock options",false,()->{authBusy=true;unlock.settings();});
            button(panel,"Request notifications",false,()->phoneOnly(()->{
                home("");
                Alerts.configure(this);
            }));
            button(panel,"Forget this phone",false,()->new AlertDialog.Builder(this)
                .setTitle("Forget this phone?").setMessage("This clears the saved key here. Revoke the old pairing on the server before inviting another phone.")
                .setPositiveButton("Forget",(d,w)->phoneOnly(()->{
                    try{Connection.forget(this);home("Pairing removed from this phone.");}
                    catch(Exception e){home("Could not clear the key.");}
                }))
                .setNegativeButton("Cancel",null).show());
        } else {
            text(panel,"Scan your server’s five-minute invitation on a trusted adult’s phone. One pairing covers home Wi-Fi and Tailscale when both are enabled.",16);
            open=button(panel,"Scan invitation",true,()->{
                if(checkSelfPermission(android.Manifest.permission.CAMERA)!=PackageManager.PERMISSION_GRANTED)
                    requestPermissions(new String[]{android.Manifest.permission.CAMERA},3);
                else scan();
            });
            text(panel,"Or paste the full invitation",15);
            invite=new EditText(this);
            invite.setHint("FL1…");
            invite.setSingleLine(true);
            invite.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
            invite.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
            invite.setSaveEnabled(false);
            panel.addView(invite,-1,dp(54));
            button(panel,"Use invitation",false,()->confirm(invite.getText().toString().trim()));
        }
        note=text(panel,status,15);
        note.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        note.setTextColor(0xff873921);
        text(panel,"Your router keys stay on the classroom server.",14);
        button(panel,"Family Link guide",false,()->new FamilyLinkGuide(this).show());
        root.addView(scroll);
    }

    private void scan(){startActivityForResult(new Intent(this,ScanActivity.class),4);}
    @Override public void onRequestPermissionsResult(int code,String[] permissions,int[] results){
        super.onRequestPermissionsResult(code,permissions,results);
        if(code==Alerts.PERMISSION){
            if(results.length>0 && results[0]==PackageManager.PERMISSION_GRANTED) Alerts.start(this);
            else note.setText("Notifications are off. You can still check requests in the planner.");
            return;
        }
        if(code==3 && results.length>0 && results[0]==PackageManager.PERMISSION_GRANTED)scan();
        else note.setText("You can paste the invitation instead.");
    }
    private void confirm(String value){
        if(value==null||!value.matches("FL1:[0-9.]{7,15}:[a-f0-9]{64}:[a-f0-9]{64}")){
            note.setText("Use the complete FL1 invitation from your server.");return;
        }
        String host=value.split(":")[1];
        if(!ServerAddress.accepts(host)){
            note.setText("Use a home network or Tailscale server address.");return;
        }
        String route=host.startsWith("100.")?"Tailscale":"home Wi-Fi";
        new AlertDialog.Builder(this).setTitle("Pair over "+route+"?")
            .setMessage("Check that "+host+" is your server. Only use an invitation you created yourself. If offered, both home Wi-Fi and Tailscale will be saved.")
            .setPositiveButton("Pair",(d,w)->authenticate(value)).setNegativeButton("Cancel",null).show();
    }

    private void phoneOnly(Runnable action){
        if(authBusy)return;
        authBusy=true;
        unlock.open(true,action);
    }

    private void authenticate(String line){
        if(authBusy)return;
        authBusy=true;
        if(invite!=null)invite.setText("");
        unlock.open(line!=null,()->connect(line));
    }
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        if(request==4 && result==RESULT_OK && data!=null)confirm(data.getStringExtra("invite"));
        if(request==PlannerUnlock.CONFIRM_PHONE)unlock.phoneResult(result==RESULT_OK);
        if(request==6 && upload!=null){
            Uri uri=result==RESULT_OK && data!=null?data.getData():null;
            upload.onReceiveValue(uri!=null && "content".equals(uri.getScheme())?new Uri[]{uri}:null);
            upload=null;
        }
        if(request==7 && export!=null){
            if(result==RESULT_OK && data!=null && data.getData()!=null){
                String contents=export;Uri uri=data.getData();
                network.execute(()->{
                    try(OutputStream out=getContentResolver().openOutputStream(uri)){
                        out.write(contents.getBytes(StandardCharsets.UTF_8));
                    }catch(Exception e){runOnUiThread(()->Toast.makeText(this,"Could not save file",Toast.LENGTH_SHORT).show());}
                });
            }
            export=null;
        }
    }

    private void connect(String line){
        int attempt=++generation;
        open.setEnabled(false);
        note.setText("Connecting to your classroom…");
        network.execute(()->{
            try{
                Connection c=line==null?Connection.saved(this):new Connection(line);
                if(line!=null){
                    try {c.pair(this);}
                    catch(SSLException|IllegalArgumentException e){throw e;}
                    catch(Exception e){throw new IllegalArgumentException("Pairing interrupted. Check Tailscale or home Wi-Fi. If the server already paired this phone, revoke and request a new invitation.");}
                }
                Connection.Reply reply=c.post("/open","{}");
                if(reply.status!=200)throw new IllegalArgumentException(new JSONObject(reply.text).optString("error","Could not open planner."));
                c.discover(this,()->attempt==generation);
                runOnUiThread(()->{
                    if(attempt==generation && !isDestroyed() && !expired())showPlanner(c,reply);
                    else {
                        if(!isDestroyed() && attempt==generation)home("Planner locked.");
                        if(!network.isShutdown())network.execute(()->logout(c));
                        else new Thread(()->logout(c)).start();
                    }
                });
            }catch(Exception e){
                String msg=e instanceof SSLException?"Server identity check failed. Check your invitation and the server certificate.":
                    e instanceof IllegalArgumentException?e.getMessage():"Could not connect. Check Tailscale or home Wi-Fi and the phone service.";
                runOnUiThread(()->{if(attempt==generation && !isDestroyed())home(msg);});
            }
        });
    }
    private void showPlanner(Connection c,Connection.Reply initial){
        connection=c;
        root.removeAllViews();
        WebView view=new WebView(this);
        web=view;
        view.setBackgroundColor(CREAM);
        WebSettings options=view.getSettings();
        options.setAllowFileAccess(false); options.setAllowContentAccess(false);
        options.setJavaScriptEnabled(true);
        options.setJavaScriptCanOpenWindowsAutomatically(false);
        options.setCacheMode(WebSettings.LOAD_NO_CACHE);
        options.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        view.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest request){return true;}
            @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest request){
                String url=request.getUrl().toString();
                if(url.startsWith(ORIGIN+"/") && request.getMethod().equals("GET")){
                    String name=url.substring(ORIGIN.length()+1);
                    if(name.isEmpty()||name.equals("#native"))name="index.html";
                    if(Arrays.asList("index.html","bridge.js","app.js","learning.js","providers.js","app.css","lamp.svg","theme.css","theme.js").contains(name)){
                        String mime=name.endsWith(".js")?"application/javascript":name.endsWith(".css")?"text/css":
                            name.endsWith(".svg")?"image/svg+xml":"text/html";
                        try{
                            Map<String,String> headers=new HashMap<>();
                            headers.put("Cache-Control","no-store");
                            headers.put("Content-Security-Policy","default-src 'self'; frame-src 'none'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'");
                            return new WebResourceResponse(mime,"utf-8",200,"OK",headers,getAssets().open(name));
                        }catch(IOException ignored){}
                    }
                }
                return new WebResourceResponse("text/plain","utf-8",403,"Forbidden",null,new ByteArrayInputStream(new byte[0]));
            }
        });
        view.setWebChromeClient(new WebChromeClient(){
            @Override public boolean onShowFileChooser(WebView v,ValueCallback<Uri[]> callback,FileChooserParams params){
                if(upload!=null)upload.onReceiveValue(null);
                upload=callback;
                startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType("*/*").putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"text/plain","application/json"}),6);
                return true;
            }
        });
        view.addJavascriptInterface(new Bridge(view,c,initial),"LampNative");
        root.addView(view);
        view.loadUrl(ORIGIN+"/#native");
    }
    private final class Bridge {
        final WebView owner;
        final Connection client;
        Connection.Reply first;
        Bridge(WebView v,Connection c,Connection.Reply initial){owner=v;client=c;first=initial;}
        @JavascriptInterface public void send(int id,String path,String json){
            if(path==null||json==null||path.equals("/pair")||path.equals("/logout")||path.equals("/routes")||
                    path.startsWith("/alerts")||network.isShutdown())return;
            network.execute(()->{
                Connection.Reply reply;
                try{
                    if(path.equals("/open")){reply=first;first=null;}
                    else reply=client.post(path,json);
                }catch(Exception e){
                    reply=new Connection.Reply(503,"{\"error\":\"Connection interrupted. If you switched networks, unlock again. Check the planner before retrying.\"}");
                }
                if(reply==null)return;
                String script="window.lampReply("+id+","+reply.status+","+JSONObject.quote(reply.text)+")";
                runOnUiThread(()->{if(web==owner)owner.evaluateJavascript(script,null);});
            });
        }
        @JavascriptInterface public void close(){runOnUiThread(()->{if(web==owner)MainActivity.this.close("Signed out.");});}
        @JavascriptInterface public void save(String name,String text){
            boolean day = "my-lamp-day.json".equals(name);
            if(name==null||text==null||!day && !name.matches("family-(allow|block|router|progress|portfolio|week|lesson)\\.txt"))return;
            runOnUiThread(()->{
                if(web!=owner)return;
                export=text;
                startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType(day?"application/json":"text/plain")
                        .putExtra(Intent.EXTRA_TITLE,name).addCategory(Intent.CATEGORY_OPENABLE),7);
            });
        }
    }
    private static void logout(Connection c){
        try{c.post("/logout","{}");}catch(Exception ignored){}
    }
    private void close(String status){
        generation++;
        timer.removeCallbacks(lock);
        if(web!=null){
            root.removeView(web);
            web.removeJavascriptInterface("LampNative");
            web.destroy();
            web=null;
            Connection c=connection;
            connection=null;
            network.execute(()->logout(c));
        }
        if(upload!=null)upload.onReceiveValue(null);
        upload=null;export=null;
        if(!isFinishing() && !isDestroyed())home(status);
    }
    @Override public void onBackPressed(){
        if(web!=null)new AlertDialog.Builder(this).setTitle("Sign out of the planner?")
             .setPositiveButton("Sign out",(d,w)->close("Signed out.")).setNegativeButton("Stay",null).show();
        else super.onBackPressed();
    }
    @Override protected void onPause(){
        unlock.pause();
        super.onPause();
    }
    @Override protected void onStop(){
        super.onStop();
        unlock.stop();
        backgroundAt=SystemClock.elapsedRealtime();
        if(web!=null || (authBusy && !open.isEnabled() && !isFinishing()))
            timer.postDelayed(lock,GRACE);
    }
    @Override protected void onResume(){
        super.onResume();
        if(web!=null && expired())close("Planner locked.");
        backgroundAt=0;
        timer.removeCallbacks(lock);
        unlock.resume();
    }
    @Override protected void onDestroy(){
        unlock.cancel();
        close("");
        network.shutdown();
        super.onDestroy();
    }
}
