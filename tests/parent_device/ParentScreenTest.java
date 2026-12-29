package org.flaskandlamp.parent;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Intent;
import android.content.pm.ActivityInfo;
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
                    "{\"key\":\"example\",\"plan\":{\"people\":[" +
                    "{\"name\":\"Ari\",\"devices\":[],\"lists\":[],\"pauses\":[],\"goals\":[" +
                    "{\"task\":\"Practice\",\"target\":\"2028-12-11\",\"stage\":\"Practising\",\"records\":[" +
                    "{\"ref\":\"WorkA\",\"date\":\"2028-12-10\",\"kind\":\"Paper\",\"status\":\"Reviewed\"," +
                    "\"score\":75,\"feedback\":\"FeedbackA\",\"note\":\"PrivateA\",\"next\":\"NextA\"," +
                    "\"role\":\"Parent\",\"followup\":\"\"}]}]}," +
                    "{\"name\":\"Lou\",\"devices\":[],\"lists\":[],\"pauses\":[],\"goals\":[]}]," +
                    "\"lists\":[],\"paperwork\":\"au-vic\"},\"leases\":[]," +
                    "\"paperwork\":{\"au-vic\":\"Australia · Victoria\",\"ph-school\":\"Philippines · School portfolio\"}}"));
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

    private void rotate(boolean landscape) throws Exception {
        stage = landscape ? "landscape planner" : "portrait planner";
        runOnMainSync(() -> screen.setRequestedOrientation(landscape
                ? ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE : ActivityInfo.SCREEN_ORIENTATION_PORTRAIT));
        long end = SystemClock.uptimeMillis() + 8000;
        while (!check("(innerWidth > innerHeight) === " + landscape +
                " && document.documentElement.scrollWidth <= innerWidth" +
                " && document.getElementById('person').value === 'Example'" +
                " && document.documentElement.dataset.lampTheme === 'dark'")) {
            if (SystemClock.uptimeMillis() >= end) throw new AssertionError();
            SystemClock.sleep(100);
        }
        if (!controlsAvailable()) throw new AssertionError();
    }

    private void paperwork() throws Exception {
        stage = "private household paperwork guide";
        if (!check("document.querySelector('#paperwork-guide').textContent.includes('Victorian plan') && " +
                "document.querySelector('#paperwork-source-note').textContent.includes('Optional NAPLAN') && " +
                "document.querySelector('#paperwork-sources').hidden && " +
                "document.querySelector('#worksheet-options').hidden")) throw new AssertionError();
        stage = "preview a different programme";
        if (!check("(() => {" +
                "const pick = document.querySelector('#paperwork-person');" +
                "pick.value = 'ph-school'; pick.dispatchEvent(new Event('change'));" +
                "return document.querySelector('#paperwork-preview').textContent.includes('Ari · Philippines') && " +
                "document.querySelector('#paperwork-source-note').textContent.includes('could not be verified') && " +
                "!document.querySelector('#paperwork-links a');" +
                "})()")) throw new AssertionError();
        stage = "undo programme preview";
        if (!check("(() => {" +
                "document.querySelector('#paperwork-reset').click();" +
                "return document.querySelector('#paperwork-person').value === '' && " +
                "document.querySelector('#paperwork-guide').textContent.includes('Victorian plan');" +
                "})()")) throw new AssertionError();
    }

    private void portfolio() throws Exception {
        stage = "private by default";
        if (!check("(() => {" +
                "document.querySelector('#work-list input').click();" +
                "const preview = document.querySelector('#work-preview');" +
                "return preview.textContent.includes('Reviewed') && " +
                "!/FeedbackA|PrivateA|NextA|WorkA|75%/.test(preview.textContent);" +
                "})()")) throw new AssertionError();
        stage = "share feedback only";
        if (!check("(() => {" +
                "document.querySelector('#work-sharing input[id$=\"-feedback\"]').click();" +
                "const text = document.querySelector('#work-preview').textContent;" +
                "return text.includes('FeedbackA') && !/PrivateA|NextA|WorkA|75%/.test(text);" +
                "})()")) throw new AssertionError();
        stage = "switch learner";
        if (!check("(() => {" +
                "document.querySelectorAll('#people button')[1].click();" +
                "return document.querySelector('#heading').textContent === 'Lou' && " +
                "!document.querySelector('#work-sharing input') && " +
                "!document.querySelector('#work-preview').textContent.includes('FeedbackA');" +
                "})()")) throw new AssertionError();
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
            rotate(true);
            rotate(false);
            result.putString("orientation_checks", "passed");
            theme("white", "247, 249, 245");
            theme("olive", "223, 238, 227");
            paperwork();
            result.putString("paperwork_checks", "passed");
            portfolio();
            result.putString("portfolio_checks", "passed");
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
