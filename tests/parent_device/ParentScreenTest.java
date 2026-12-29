package org.flaskandlamp.parent;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Intent;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.WindowManager;
import android.webkit.WebView;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.TimeUnit;

// Runs only inside the disposable package. No credentials, transport or changes to the pilot.
public final class ParentScreenTest extends Instrumentation {
    private Activity screen;
    private WebView view;
    private String stage = "launch";

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        start();
    }

    private WebView planner() {
        try {
            Field field = screen.getClass().getDeclaredField("web");
            field.setAccessible(true);
            return (WebView)field.get(screen);
        } catch (ReflectiveOperationException e) {
            throw new AssertionError(e);
        }
    }

    private void openExample() {
        if (planner() != null || (screen.getWindow().getAttributes().flags &
                WindowManager.LayoutParams.FLAG_SECURE) == 0) throw new AssertionError();
        try {
            // Exercise the actual packaged WebView with a single fictional /open reply.
            Class<?> reply = Class.forName("org.flaskandlamp.parent.Connection$Reply");
            Constructor<?> make = reply.getDeclaredConstructor(int.class, String.class);
            make.setAccessible(true);
            Method open = screen.getClass().getDeclaredMethod("showPlanner",
                    Class.forName("org.flaskandlamp.parent.Connection"), reply);
            open.setAccessible(true);
            open.invoke(screen, null, make.newInstance(200,
                    "{\"key\":\"example\",\"plan\":{\"people\":[],\"lists\":[]},\"leases\":[]}"));
            view = planner();
        } catch (ReflectiveOperationException e) {
            throw new AssertionError(e);
        }
    }

    private boolean check(String script) throws Exception {
        ArrayBlockingQueue<String> answer = new ArrayBlockingQueue<>(1);
        runOnMainSync(() -> view.evaluateJavascript(script, answer::offer));
        return "true".equals(answer.poll(3, TimeUnit.SECONDS));
    }

    private boolean controlsAvailable() throws Exception {
        return check("['.lamp-theme select','#person','#logout'].every(selector => {" +
                "const el = document.querySelector(selector);" +
                "return el && !el.matches(':disabled') && getComputedStyle(el).visibility === 'visible' && " +
                "el.offsetWidth > 0 && el.offsetHeight > 0; })");
    }

    private void theme(String name, String rgb) throws Exception {
        stage = name;
        if (!check("(() => { const pick = document.querySelector('.lamp-theme select');" +
                "pick.value='" + name + "'; pick.dispatchEvent(new Event('change'));" +
                "return document.documentElement.dataset.lampTheme === pick.value && " +
                "getComputedStyle(document.body).backgroundColor === 'rgb(" + rgb + ")' && " +
                "document.documentElement.scrollWidth <= innerWidth && " +
                "document.getElementById('person').value === 'Example'; })()")) throw new AssertionError();
        if (!controlsAvailable()) throw new AssertionError();
    }

    @Override public void onStart() {
        Bundle result = new Bundle();
        int code = Activity.RESULT_CANCELED;
        try {
            screen = startActivitySync(new Intent().setClassName(getTargetContext(),
                    "org.flaskandlamp.parent.MainActivity").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            stage = "protected first screen";
            runOnMainSync(this::openExample);
            stage = "planner";
            long end = SystemClock.uptimeMillis() + 10000;
            while (!check("document.querySelector('.lamp-theme select') !== null && " +
                    "document.getElementById('workspace')?.hidden === false")) {
                if (SystemClock.uptimeMillis() >= end) throw new AssertionError();
                SystemClock.sleep(100);
            }
            stage = "planner controls";
            if (!controlsAvailable()) throw new AssertionError();
            stage = "default";
            if (!check("document.querySelector('.lamp-theme select').value === 'olive' && " +
                    "(document.getElementById('person').value = 'Example') === 'Example'")) throw new AssertionError();
            theme("dark", "16, 25, 22");
            theme("white", "247, 249, 245");
            theme("olive", "223, 238, 227");
            stage = "sign out";
            runOnMainSync(() -> view.evaluateJavascript("document.getElementById('logout').click()", null));
            end = SystemClock.uptimeMillis() + 5000;
            boolean[] closed = {false};
            do {
                SystemClock.sleep(100);
                runOnMainSync(() -> closed[0] = planner() == null);
            } while (!closed[0] && SystemClock.uptimeMillis() < end);
            if (!closed[0]) throw new AssertionError();
            result.putString("parent_checks", "passed");
            code = Activity.RESULT_OK;
        } catch (Throwable e) {
            result.putString("failure", stage + " " + e.getClass().getSimpleName());
        } finally {
            if (screen != null) runOnMainSync(screen::finish);
            finish(code, result);
        }
    }
}
