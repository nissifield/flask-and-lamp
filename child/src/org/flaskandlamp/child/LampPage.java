package org.flaskandlamp.child;

import android.app.Activity;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.graphics.drawable.StateListDrawable;
import android.os.Build;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** Shared native layout, with no API, pairing or network behaviour. */
abstract class LampPage extends Activity {
    static final int CREAM = 0xfffffdf6, INK = 0xff203e35, GREEN = 0xff194d40;
    static final int GOLD = 0xffffdc88, MINT = 0xffdfede3, NIGHT = 0xff233f50;
    static final int FULL = LinearLayout.LayoutParams.MATCH_PARENT;
    static final int WRAP = LinearLayout.LayoutParams.WRAP_CONTENT;

    LinearLayout makePage() {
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

        setContentView(root);
        return page;
    }

    int dp(int n) {
        return Math.round(n * getResources().getDisplayMetrics().density);
    }

    GradientDrawable shape(int fill, int radius) {
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(fill);
        bg.setCornerRadius(dp(radius));
        return bg;
    }

    LinearLayout.LayoutParams row(int gap) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(FULL, WRAP);
        params.topMargin = dp(gap);
        return params;
    }

    LinearLayout panel(LinearLayout parent, int fill, int gap, int padding) {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setBackground(shape(fill, 24));
        box.setClipToOutline(true);
        int pad = dp(padding);
        box.setPadding(pad, pad, pad, pad);
        parent.addView(box, row(gap));
        return box;
    }

    TextView label(LinearLayout parent, int size, boolean heading, int gap) {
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

    Button button(LinearLayout parent, String text, int fill, int gap, Runnable click) {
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
}
