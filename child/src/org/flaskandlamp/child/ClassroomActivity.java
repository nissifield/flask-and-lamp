package org.flaskandlamp.child;

import android.app.Activity;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import java.io.ByteArrayInputStream;

/** A lesson window with no Android bridge and no access to planner credentials. */
public final class ClassroomActivity extends Activity {
    private WebView web;
    private String host;
    private TextView message;
    private Button retry;

    private boolean allowed(Uri uri, boolean top) {
        return "https".equals(uri.getScheme()) && host.equals(uri.getHost()) && uri.getUserInfo() == null
            && (uri.getPort() == 8080 || (!top && uri.getPort() == 8081));
    }

    private void open() {
        retry.setVisibility(View.GONE);
        message.setText("Opening classroom…");
        web.loadUrl("https://" + host + ":8080/redirectuser/");
    }

    private void failed() {
        message.setText("Check home Wi-Fi and the classroom server.");
        retry.setVisibility(View.VISIBLE);
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        host = getString(R.string.server);
        LinearLayout page = new LinearLayout(this);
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
        web = new WebView(this);
        web.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        page.addView(web, new LinearLayout.LayoutParams(-1,0,1));
        setContentView(page);
        WebSettings settings = web.getSettings();
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccess(false);
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, false);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest req) {
                return !allowed(req.getUrl(), req.isForMainFrame());
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest req) {
                if (allowed(req.getUrl(), req.isForMainFrame())) return null;
                return new WebResourceResponse("text/plain", "UTF-8", 403, "Blocked", null,
                    new ByteArrayInputStream(new byte[0]));
            }
            @Override public void onPageFinished(WebView v, String url) {
                if (retry.getVisibility() == View.GONE) message.setText("My classroom");
            }
            @Override public void onReceivedError(WebView v, WebResourceRequest req, WebResourceError err) {
                if (req.isForMainFrame()) failed();
            }
            @Override public void onReceivedHttpError(WebView v, WebResourceRequest req, WebResourceResponse reply) {
                if (req.isForMainFrame()) failed();
            }
            @Override public void onReceivedSslError(WebView v, SslErrorHandler handler, android.net.http.SslError err) {
                handler.cancel();
                failed();
            }
        });
        retry.setVisibility(View.GONE);
        CookieManager.getInstance().removeAllCookies(ignored -> {
            if (!isFinishing() && !isDestroyed()) open();
        });
    }

    @Override public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else finish();
    }

    @Override protected void onDestroy() {
        web.stopLoading();
        ((ViewGroup) web.getParent()).removeView(web);
        web.clearCache(true);
        web.destroy();
        CookieManager.getInstance().removeAllCookies(done -> CookieManager.getInstance().flush());
        WebStorage.getInstance().deleteAllData();
        super.onDestroy();
    }
}
