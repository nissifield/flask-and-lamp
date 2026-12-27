package org.flaskandlamp.parent;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Typeface;
import android.net.ConnectivityManager;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** A read-only guide on the parent home screen, outside the private planner WebView. */
final class FamilyLinkGuide implements FamilyLink.Host {
    private final Activity activity;
    private final LinearLayout panel;

    FamilyLinkGuide(Activity activity) {
        this.activity = activity;
        panel = new LinearLayout(activity);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(22), dp(6), dp(22), dp(8));
    }

    private int dp(int n) {
        return Math.round(activity.getResources().getDisplayMetrics().density * n);
    }

    private void paragraph(String text, boolean heading) {
        TextView view = new TextView(activity);
        view.setText(text);
        view.setTextSize(heading ? 19 : 16);
        view.setTextColor(heading ? 0xff194d40 : 0xff203e35);
        view.setLineSpacing(dp(3), 1);
        view.setPadding(0, dp(heading ? 16 : 7), 0, dp(5));
        if (heading) {
            view.setTypeface(Typeface.DEFAULT_BOLD);
            view.setAccessibilityHeading(true);
        }
        panel.addView(view);
    }

    private void link(FamilyLink page) {
        Button button = new Button(activity);
        button.setAllCaps(false);
        button.setSingleLine(false);
        button.setMinHeight(dp(52));
        button.setText(page.title);
        button.setOnClickListener(v -> page.choose(this));
        panel.addView(button, LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
    }

    void show() {
        ScrollView scroll = new ScrollView(activity);
        scroll.addView(panel);
        paragraph("Family Link is optional. Flask and Lamp cannot see or change your Google settings. The two services do not sync.", false);
        paragraph("What works here", true);
        paragraph("Manage home internet pauses, local website filters and extra time in the planner. " + FamilyLink.OVERLAP, false);
        paragraph("Already using Family Link?", true);
        paragraph("Choose your child in Family Link to check device locks, app limits and Google content filters. If the app is missing, Open Family Link tries the website.", false);
        link(FamilyLink.OPEN);
        link(FamilyLink.INSTALL);
        link(FamilyLink.WEBSITE);
        paragraph("Setting up supervision", true);
        paragraph("Check Google’s age and device requirements. For an existing account, have your child and their device nearby. You must live in the same country and your child must agree to supervision.", false);
        paragraph("Choose the guide for your child’s account. If setup is unavailable, you can skip it and use your local planner.", false);
        link(FamilyLink.SUPERVISE);
        link(FamilyLink.CREATE);
        link(FamilyLink.SUPPORT);
        AlertDialog dialog = new AlertDialog.Builder(activity).setTitle("Google Family Link")
            .setView(scroll).setNegativeButton("Back to planner", null).create();
        dialog.getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        dialog.show();
    }

    @Override public void confirm(Runnable proceed) {
        new AlertDialog.Builder(activity).setTitle("Continue to Google?")
            .setMessage("You’ll leave Flask and Lamp. We send no child details, household settings or pairing keys. Google may use your network and signed-in account. Sign in only with Google. Come back here to manage local rules.")
            .setPositiveButton("Continue", (dialog, which) -> proceed.run())
            .setNegativeButton("Stay here", null).show();
    }

    @Override public boolean launch(String packageName, String url) {
        try {
            Intent intent;
            if (url == null) {
                intent = activity.getPackageManager().getLaunchIntentForPackage(packageName);
                if (intent == null) return false;
            } else {
                intent = new Intent(Intent.ACTION_VIEW, Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE);
                if (packageName != null) intent.setPackage(packageName);
            }
            activity.startActivity(intent);
            return true;
        } catch (ActivityNotFoundException | SecurityException unavailable) {
            return false;
        }
    }

    @Override public boolean online() {
        ConnectivityManager manager = activity.getSystemService(ConnectivityManager.class);
        NetworkCapabilities caps = manager.getNetworkCapabilities(manager.getActiveNetwork());
        return caps != null && caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED);
    }

    @Override public void explain(String message) {
        new AlertDialog.Builder(activity).setTitle("Family Link unavailable")
            .setMessage(message).setPositiveButton("Back to guide", null).show();
    }
}
