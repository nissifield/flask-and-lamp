package org.flaskandlamp.child;

import android.app.Activity;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.graphics.drawable.StateListDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import org.json.JSONObject;

/** A child's view of this device. The server decides when time and requests change. */
public final class MainActivity extends Activity {
    private static final int CREAM = 0xfffffdf6, INK = 0xff203e35, GREEN = 0xff194d40;
    private static final int GOLD = 0xffffdc88, MINT = 0xffdfede3, NIGHT = 0xff233f50;
    private static final int FULL = LinearLayout.LayoutParams.MATCH_PARENT;
    private static final int WRAP = LinearLayout.LayoutParams.WRAP_CONTENT;
    private static final long POLL_MS = 15000L;

    private final Handler main = new Handler(Looper.getMainLooper());
    private final ExecutorService network = Executors.newSingleThreadExecutor();
    private final Runnable poll = () -> fetch(false);
    private final Runnable tick = this::updateClock;

    private LinearLayout hero, more, budget, notice;
    private TextView headline, time, requestTitle, reply, requestTime, allowance, message, sharing;
    private Button refresh, ask, retry;
    private Hills hills;
    private boolean foreground, busy, canAsk, paused;
    private int generation;
    private long deadline;
    private RequestClock requestClock;
    private boolean requestUnconfirmed;

    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(CREAM);
        // Earlier releases fit this non-fullscreen activity inside the bars automatically.
        if (Build.VERSION.SDK_INT >= 35) {
            root.setOnApplyWindowInsetsListener((view, insets) -> {
                android.graphics.Insets i = insets.getInsets(
                    WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                view.setPadding(i.left, i.top, i.right, i.bottom);
                return WindowInsets.CONSUMED;
            });
        }

        ScrollView scroll = new ScrollView(this);
        root.addView(scroll, FULL, FULL);
        LinearLayout page = new LinearLayout(this) {
            @Override protected void onMeasure(int width, int height) {
                int limit = Math.min(MeasureSpec.getSize(width), dp(600));
                super.onMeasure(MeasureSpec.makeMeasureSpec(limit, MeasureSpec.EXACTLY), height);
            }
        };
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(dp(18), dp(14), dp(18), dp(32));
        scroll.addView(page, new FrameLayout.LayoutParams(FULL, WRAP, Gravity.CENTER_HORIZONTAL));

        LinearLayout header = new LinearLayout(this);
        header.setGravity(Gravity.CENTER_VERTICAL);
        page.addView(header, FULL, WRAP);
        ImageView mark = new ImageView(this);
        mark.setImageResource(R.drawable.lamp);
        mark.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        header.addView(mark, dp(50), dp(50));
        TextView title = label(header, 26, true, 0);
        title.setText("My Lamp");
        title.setPadding(dp(7), 0, dp(4), 0);
        title.setLayoutParams(new LinearLayout.LayoutParams(0, WRAP, 1));
        android.content.res.Configuration config = getResources().getConfiguration();
        boolean stack = config.screenWidthDp < 86 + 222 * config.fontScale;
        refresh = button(stack ? page : header, "Refresh", MINT, stack ? 10 : 0, poll);
        if (!stack) refresh.setLayoutParams(new LinearLayout.LayoutParams(WRAP, WRAP));
        refresh.setMinWidth(0);
        refresh.setTextSize(15);

        hero = panel(page, GREEN, 18, 0);
        headline = label(hero, 28, true, 20);
        headline.setGravity(Gravity.CENTER);
        headline.setTextColor(CREAM);
        headline.setPadding(dp(15), 0, dp(15), 0);
        headline.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        time = label(hero, 19, false, 4);
        time.setGravity(Gravity.CENTER);
        time.setTextColor(GOLD);
        time.setTypeface(Typeface.DEFAULT_BOLD);
        time.setFontFeatureSettings("tnum");
        time.setPadding(dp(12), 0, dp(12), 0);
        hills = new Hills();
        hero.addView(hills, FULL, dp(86));

        notice = panel(page, 0xffffefc8, 14, 17);
        message = label(notice, 17, false, 0);
        message.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        retry = button(notice, "Retry", GREEN, 12, poll);

        button(page, "Open classroom", GREEN, 15, () ->
            startActivity(new Intent(this, ClassroomActivity.class)));

        more = panel(page, 0xffffefc8, 18, 18);
        requestTitle = label(more, 22, true, 0);
        requestTitle.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        reply = label(more, 17, false, 5);
        requestTime = label(more, 17, false, 6);
        requestTime.setTypeface(Typeface.DEFAULT_BOLD);
        ask = button(more, "Ask for more time", GOLD, 14, () -> {
            if (canAsk && (deadline == 0 || SystemClock.elapsedRealtime() < deadline)) {
                fetch(true);
            } else {
                fetch(false);
            }
        });

        budget = panel(page, MINT, 14, 18);
        label(budget, 22, true, 0).setText("Today’s screen time");
        allowance = label(budget, 17, false, 5);
        sharing = label(page, 16, false, 18);
        sharing.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        button(page, "Screen time settings", MINT, 8, () ->
            Wellbeing.settings(this, this::showSharing));
        setContentView(root);
        loading();
    }

    private int dp(int n) {
        return Math.round(n * getResources().getDisplayMetrics().density);
    }

    private GradientDrawable shape(int fill, int radius) {
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(fill);
        bg.setCornerRadius(dp(radius));
        return bg;
    }

    private LinearLayout.LayoutParams row(int gap) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(FULL, WRAP);
        params.topMargin = dp(gap);
        return params;
    }

    private LinearLayout panel(LinearLayout parent, int fill, int gap, int padding) {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setBackground(shape(fill, 24));
        box.setClipToOutline(true);
        int pad = dp(padding);
        box.setPadding(pad, pad, pad, pad);
        parent.addView(box, row(gap));
        return box;
    }

    private TextView label(LinearLayout parent, int size, boolean heading, int gap) {
        TextView view = new TextView(this);
        view.setTextSize(size);
        view.setTextColor(INK);
        view.setLineSpacing(dp(2), 1);
        if (heading) {
            view.setTypeface(Typeface.SERIF, Typeface.BOLD);
            view.setAccessibilityHeading(true);
        }
        parent.addView(view, row(gap));
        return view;
    }

    private Button button(LinearLayout parent, String text, int fill, int gap, Runnable click) {
        Button b = new Button(this);
        b.setText(text);
        b.setTextSize(17);
        b.setTextColor(fill == GREEN ? CREAM : INK);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setAllCaps(false);
        b.setSingleLine(false);
        b.setMinHeight(dp(52));
        GradientDrawable focused = shape(fill, 18);
        focused.setStroke(dp(3), fill == GREEN ? GOLD : INK);
        StateListDrawable states = new StateListDrawable();
        states.addState(new int[]{android.R.attr.state_focused}, focused);
        states.addState(new int[]{}, shape(fill, 18));
        b.setBackground(new RippleDrawable(ColorStateList.valueOf(0x3380b7a0), states, null));
        b.setStateListAnimator(null);
        b.setPadding(dp(14), dp(11), dp(14), dp(11));
        b.setOnClickListener(v -> click.run());
        parent.addView(b, row(gap));
        return b;
    }

    private void showSharing() {
        announce(sharing, Wellbeing.summary(this));
    }

    @Override protected void onResume() {
        super.onResume();
        foreground = true;
        Wellbeing.schedule(this);
        showSharing();
        loading();
        fetch(false);
    }

    @Override protected void onPause() {
        foreground = false;
        generation++;
        busy = false;
        main.removeCallbacksAndMessages(null);
        super.onPause();
    }

    @Override protected void onDestroy() {
        network.shutdownNow();
        super.onDestroy();
    }

    private void fetch(boolean request) {
        if (!foreground || busy) return;
        busy = true;
        int run = ++generation;
        main.removeCallbacks(poll);
        refresh.setEnabled(false);
        retry.setEnabled(false);
        ask.setEnabled(false);
        refresh.setText("Checking…");
        if (request) {
            requestUnconfirmed = true;
            ask.setText("Sending…");
        }
        network.execute(() -> {
            JSONObject response = null;
            boolean unpaired = false;
            try {
                response = ChildApi.post(getApplicationContext(), request ? "request" : "status");
            } catch (ChildRoutes.Unpaired e) {
                unpaired = true;
            } catch (Exception unavailable) {
                // Never show transport errors, addresses or credentials on a child's screen.
            }
            JSONObject result = response;
            boolean needsSetup = unpaired;
            long received = SystemClock.elapsedRealtime();
            main.post(() -> {
                if (!foreground || run != generation) return;
                busy = false;
                showSharing();
                refresh.setEnabled(true);
                refresh.setText("Refresh");
                retry.setEnabled(true);
                ask.setText("Ask for more time");
                main.removeCallbacks(tick);
                if (result == null) problem(needsSetup, requestUnconfirmed);
                else {
                    requestUnconfirmed = false;
                    display(result, received);
                }
                if (!needsSetup && !busy) main.postDelayed(poll, POLL_MS);
            });
        });
    }

    private void clearStatus() {
        deadline = 0;
        requestClock = null;
        canAsk = false;
        more.setVisibility(View.GONE);
        budget.setVisibility(View.GONE);
        notice.setVisibility(View.GONE);
        setSky(false);
    }

    private void loading() {
        clearStatus();
        headline.setText("Checking your time");
        time.setText("Just a moment…");
    }

    private void problem(boolean setup, boolean request) {
        clearStatus();
        announce(headline, setup ? "Let’s get connected" : "Can’t check right now");
        time.setText("Time unavailable");
        String connection = getString(R.string.tail_server).isEmpty() ? "your home Wi-Fi" : "home Wi-Fi or Tailscale";
        announce(message, setup
            ? "Connect to your home Wi-Fi. Ask your parent to set up this device, then tap Retry."
            : request
            ? "We couldn’t check if your request arrived. Tap Retry to check before asking again."
            : "Check " + connection + " and tap Retry. You can still try opening the classroom.");
        notice.setVisibility(View.VISIBLE);
    }

    private void announce(TextView view, String text) {
        // A background check should not repeat the same TalkBack announcement.
        if (!text.contentEquals(view.getText())) view.setText(text);
    }

    private void display(JSONObject status, long received) {
        notice.setVisibility(View.GONE);
        String state = status.optString("state");
        paused = "paused".equals(state);
        boolean known = paused || "available".equals(state);
        setSky(paused);
        String scope = getString(R.string.tail_server).isEmpty() ? "Internet" : "Home internet";
        announce(headline, known ? scope + (paused ? " paused" : " is on") : "Time unavailable");
        long now = status.optLong("now", 0);
        long next = status.optLong("next", 0);
        deadline = 0;
        if (!known || now <= 0 || !status.has("next")) {
            time.setText("We can’t check your time yet.");
        } else if (status.isNull("next")) {
            time.setText(paused ? "No end time set" : status.optInt("daily") > 0 ? "No scheduled pause" : "No time limit set");
        } else if (next <= now || next - now > (Long.MAX_VALUE - received) / 1000) {
            time.setText("Checking when this changes…");
        } else {
            // Only the server clock determines the remaining time. Phone clock changes have no effect.
            deadline = received + (next - now) * 1000L;
        }

        more.setVisibility(View.VISIBLE);
        String request = status.optString("request");
        boolean pending = "pending".equals(request);
        requestClock = new RequestClock(request, status.optLong("request_seconds", 0), received);
        canAsk = known && "none".equals(request) && status.optBoolean("can_request");
        announce(requestTitle, pending ? "Request sent" : "approved".equals(request) ? "Request approved"
            : "declined".equals(request) ? "Request declined" : "More time");
        String result = pending ? "Waiting for your parent to answer."
            : "approved".equals(request) ? "Your parent said yes to 30 more minutes."
            : "declined".equals(request) ? "Your parent said no this time." : "";
        String help = canAsk ? "Ask your parent for 30 more minutes."
            : pending ? "You’ll see their answer here."
            : "approved".equals(request) ? "Your usual rules apply after the extra time."
            : "declined".equals(request) ? "You can talk to them about it."
            : !known ? "Check your time again before asking."
            : paused ? "You can’t ask again right now. Talk with your parent."
            : "You can ask during a pause or in the 30 minutes before it starts.";
        reply.setText(result.isEmpty() ? help : result + " " + help);
        ask.setVisibility(canAsk ? View.VISIBLE : View.GONE);
        ask.setEnabled(canAsk);

        int daily = status.optInt("daily");
        int left = status.optInt("remaining", -1);
        budget.setVisibility(daily > 0 ? View.VISIBLE : View.GONE);
        allowance.setText(left < 0 ? "Your limit is " + daily + " min. Check screen time sharing to see how much is left."
            : left == 0 ? "You’ve used today’s screen time. Extra time can still be approved."
            : (left <= 10 ? "Nearly there. " : "") + left + " of " + daily + " min left before home internet pauses.");
        updateClock();
    }

    private void updateClock() {
        long now = SystemClock.elapsedRealtime();
        long ms = deadline - now;
        long requestLeft = requestClock.until - now;
        if ((deadline != 0 && ms <= 0) || (requestClock.until != 0 && requestLeft <= 0)) {
            // A boundary can move while offline. Wait for confirmation before changing state.
            loading();
            fetch(false);
            return;
        }
        // Minute-level changes keep the countdown quiet for screen readers.
        long delay = Long.MAX_VALUE;
        if (requestLeft > 0) {
            announce(requestTime, requestClock.text(now));
            delay = (requestLeft - 1) % 60000 + 1;
        }
        requestTime.setVisibility(requestLeft > 0 ? View.VISIBLE : View.GONE);
        if (ms > 0) {
            showTime(ms);
            delay = Math.min(delay, (ms - 1) % 60000 + 1);
        }
        if (delay != Long.MAX_VALUE) main.postDelayed(tick, delay);
    }

    private void showTime(long ms) {
        long minutes = (ms - 1) / 60000 + 1;
        long hours = minutes / 60;
        String value = hours > 0 ? hours + " hr " + minutes % 60 + " min" : minutes + " min";
        if (minutes == 1) value = "a minute or less";
        time.setText((paused ? "Back in " : "Pause in ") + value);
    }

    private void setSky(boolean night) {
        hero.setBackground(shape(night ? NIGHT : GREEN, 24));
        hills.night = night;
        hills.invalidate();
        time.setContentDescription(null);
    }

    /** A quiet hillside and reading cabin. The text above always carries the state. */
    private final class Hills extends View {
        private final Paint ink = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path path = new Path();
        boolean night;

        Hills() {
            super(MainActivity.this);
            setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
        }

        @Override protected void onDraw(Canvas c) {
            float w = getWidth(), h = getHeight();
            if (w == 0 || h == 0) return;
            float unit = Math.min(h / 86f, w / 255f);
            c.scale(unit, unit);
            w /= unit;
            h /= unit;
            float sun = w * .23f, cabin = w * .72f;
            ink.setColor(GOLD);
            c.drawCircle(sun, h - 41, 21, ink);
            if (night) {
                ink.setColor(NIGHT);
                c.drawCircle(sun + 9, h - 48, 19, ink);
            }
            for (int i = 0; i < 5; i++) {
                float x = w * (.09f + i * .2f), y = h - 60 - (i % 3) * 9;
                ink.setColor(i % 2 == 0 ? GOLD : CREAM);
                c.drawRoundRect(x - 1, y - 4, x + 1, y + 4, 1, 1, ink);
                c.drawRoundRect(x - 4, y - 1, x + 4, y + 1, 1, 1, ink);
            }
            ink.setColor(night ? 0xff426b77 : 0xff68a38b);
            path.reset();
            path.moveTo(0, h - 43);
            path.cubicTo(w * .32f, h - 52, w * .48f, h + 14, w, h - 49);
            path.lineTo(w, h);
            path.lineTo(0, h);
            c.drawPath(path, ink);
            ink.setColor(night ? 0xff31585e : 0xff37775f);
            path.reset();
            path.moveTo(0, h - 7);
            path.cubicTo(w * .32f, h + 5, w * .67f, h - 64, w, h - 26);
            path.lineTo(w, h);
            path.lineTo(0, h);
            c.drawPath(path, ink);
            ink.setColor(0xffffedbe);
            c.drawRect(cabin - 13, h - 51, cabin + 13, h - 33, ink);
            ink.setColor(0xffdc8357);
            path.reset();
            path.moveTo(cabin - 18, h - 50);
            path.lineTo(cabin, h - 65);
            path.lineTo(cabin + 18, h - 50);
            c.drawPath(path, ink);
            ink.setColor(INK);
            c.drawRect(cabin - 9, h - 46, cabin - 2, h - 33, ink);
            c.drawRect(cabin + 3, h - 46, cabin + 10, h - 39, ink);
            ink.setColor(GOLD);
            c.drawRect(cabin + 4, h - 45, cabin + 9, h - 40, ink);
            path.reset();
            path.moveTo(cabin - 9, h - 33);
            path.cubicTo(cabin - 14, h - 21, cabin + 22, h - 20, cabin - 30, h);
            path.lineTo(cabin, h);
            path.cubicTo(cabin + 32, h - 22, cabin - 4, h - 26, cabin - 2, h - 33);
            c.drawPath(path, ink);
        }
    }
}
