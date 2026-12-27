package org.flaskandlamp.child;

import android.app.Activity;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.net.Proxy;
import java.net.URL;
import javax.net.ssl.HttpsURLConnection;

/** A lesson window with no Android bridge and no access to planner credentials. */
public final class ClassroomActivity extends Activity {
    private WebView web;
    private LinearLayout page;
    private TextView message;
    private Button retry;

    private static boolean allowed(String host, Uri uri, boolean top) {
        return "https".equals(uri.getScheme()) && host.equals(uri.getHost()) && uri.getUserInfo() == null
            && (uri.getPort() == 8080 || (!top && uri.getPort() == 8081));
    }

    private static void probe(String host) throws IOException {
        // The app's network security config trusts only the classroom CA. No gateway
        // credentials, WebView cookies or previous navigation are used for selection.
        HttpsURLConnection c = (HttpsURLConnection) new URL("https://" + host + ":8080/")
            .openConnection(Proxy.NO_PROXY);
        c.setConnectTimeout(2200);
        c.setReadTimeout(3000);
        c.setInstanceFollowRedirects(false);
        c.setUseCaches(false);
        c.setRequestMethod("HEAD");
        try {
            c.getResponseCode();
        } finally { c.disconnect(); }
    }

    private void open() {
        retry.setVisibility(View.GONE);
        message.setText("Opening classroom…");
        // A retry opens a clean sign-in page. Never replay a form or move a session.
        closeWeb();
        String lan = getString(R.string.server);
        String tail = getString(R.string.tail_server);
        CookieManager.getInstance().removeAllCookies(ignored -> {
            if (isFinishing() || isDestroyed()) return;
            new Thread(() -> {
                try {
                    String host = ChildRoutes.classroom(lan, tail, ClassroomActivity::probe);
                    runOnUiThread(() -> {
                        if (!isFinishing() && !isDestroyed()) showClassroom(host);
                    });
                } catch (IOException offline) {
                    runOnUiThread(() -> {
                        if (!isFinishing() && !isDestroyed()) failed();
                    });
                }
            }, "My Lamp classroom connection").start();
        });
    }

    private void failed() {
        message.setText(getString(R.string.tail_server).isEmpty()
            ? "Check home Wi-Fi and the classroom server."
            : "Check home Wi-Fi or Tailscale. Retry opens a new sign-in.");
        retry.setVisibility(View.VISIBLE);
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setOnApplyWindowInsetsListener((v, insets) -> {
            v.setPadding(insets.getSystemWindowInsetLeft(), insets.getSystemWindowInsetTop(),
                insets.getSystemWindowInsetRight(), insets.getSystemWindowInsetBottom());
            return insets;
        });
        LinearLayout bar = new LinearLayout(this);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        Button close = new Button(this);
        close.setText("Close");
        close.setContentDescription("Close classroom and clear sign-in");
        close.setOnClickListener(v -> finish());
        bar.addView(close);
        message = new TextView(this);
        message.setTextColor(Color.rgb(25,77,64));
        message.setGravity(Gravity.CENTER);
        message.setTextSize(16);
        message.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        bar.addView(message, new LinearLayout.LayoutParams(0,-2,1));
        retry = new Button(this);
        retry.setText("Retry");
        retry.setOnClickListener(v -> open());
        bar.addView(retry);
        page.addView(bar);
        setContentView(page);
        open();
    }

    private void showClassroom(String host) {
        web = new WebView(this);
        web.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        page.addView(web, new LinearLayout.LayoutParams(-1,0,1));
        WebSettings settings = web.getSettings();
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccess(false);
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, false);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest req) {
                return !allowed(host, req.getUrl(), req.isForMainFrame());
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest req) {
                if (allowed(host, req.getUrl(), req.isForMainFrame())) return null;
                return new WebResourceResponse("text/plain", "UTF-8", 403, "Blocked", null,
                    new ByteArrayInputStream(new byte[0]));
            }
            @Override public void onPageFinished(WebView v, String url) {
                if (v == web && retry.getVisibility() == View.GONE) message.setText("My classroom");
            }
            @Override public void onReceivedError(WebView v, WebResourceRequest req, WebResourceError err) {
                if (v == web && req.isForMainFrame()) failed();
            }
            @Override public void onReceivedHttpError(WebView v, WebResourceRequest req, WebResourceResponse reply) {
                if (v == web && req.isForMainFrame()) failed();
            }
            @Override public void onReceivedSslError(WebView v, SslErrorHandler handler, android.net.http.SslError err) {
                handler.cancel();
                if (v == web) failed();
            }
        });
        web.loadUrl("https://" + host + ":8080/redirectuser/");
    }

    @Override public void onBackPressed() {
        if (web != null && web.canGoBack()) web.goBack();
        else finish();
    }

    private void closeWeb() {
        if (web == null) return;
        WebView previous = web;
        web = null;
        previous.stopLoading();
        page.removeView(previous);
        previous.clearCache(true);
        previous.destroy();
        WebStorage.getInstance().deleteAllData();
    }

    @Override protected void onDestroy() {
        closeWeb();
        CookieManager.getInstance().removeAllCookies(done -> CookieManager.getInstance().flush());
        super.onDestroy();
    }
}
