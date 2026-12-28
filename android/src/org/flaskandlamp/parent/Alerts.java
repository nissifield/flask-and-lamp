package org.flaskandlamp.parent;

import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.os.*;
import android.widget.Toast;
import java.util.HashSet;
import java.util.Set;
import org.json.JSONArray;

/** User-started, visible home gateway listener. Only a limited token remains in memory. */
public final class Alerts extends Service {
    static final int PERMISSION=41;
    private static final String CHANNEL="requests", SERVICE="listener";
    private static final int WATCH=101, REQUEST=102;
    private static volatile boolean running;
    private volatile boolean stopped;
    private Thread worker;
    private NotificationManager manager;

    static void configure(Activity activity) {
        boolean active=running;
        new AlertDialog.Builder(activity)
            .setTitle(active ? "Stop request notifications?" : "Listen for extra time requests?")
            .setMessage(active ? "You can still answer requests in the planner." :
                "A visible listener connects to your home server over Wi-Fi or Tailscale. Alerts contain no names. "
                + "This uses battery and may be delayed offline. Start it again after a restart.")
            .setPositiveButton(active ? "Stop" : "Start",(d,w)->{
                if(active)activity.stopService(new Intent(activity,Alerts.class));
                else if(Build.VERSION.SDK_INT>=33 && activity.checkSelfPermission(
                        android.Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)
                    activity.requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS},PERMISSION);
                else start(activity);
            }).setNegativeButton("Cancel",null).show();
    }

    static void start(Activity activity) {
        NotificationManager m=activity.getSystemService(NotificationManager.class);
        m.createNotificationChannel(new NotificationChannel(CHANNEL,"Extra time requests",NotificationManager.IMPORTANCE_DEFAULT));
        m.createNotificationChannel(new NotificationChannel(SERVICE,"Home connection",NotificationManager.IMPORTANCE_LOW));
        if(!m.areNotificationsEnabled() || m.getNotificationChannel(CHANNEL).getImportance()==0 ||
                m.getNotificationChannel(SERVICE).getImportance()==0){
            Toast.makeText(activity,"Enable both notification channels in Android Settings.",Toast.LENGTH_LONG).show();
            return;
        }
        try {activity.startForegroundService(new Intent(activity,Alerts.class));}
        catch(RuntimeException denied){Toast.makeText(activity,"Open the app and try again.",Toast.LENGTH_LONG).show();}
    }

    private Notification notice(String channel,String text) {
        PendingIntent open=PendingIntent.getActivity(this,0,new Intent(this,MainActivity.class)
            .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP),PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(this,channel).setContentTitle("Flask and Lamp")
            .setContentText(text).setSmallIcon(R.drawable.lamp).setContentIntent(open)
            .setVisibility(Notification.VISIBILITY_SECRET).setOngoing(channel.equals(SERVICE))
            .setAutoCancel(channel.equals(CHANNEL)).build();
    }

    @Override public IBinder onBind(Intent intent){return null;}
    @Override public int onStartCommand(Intent intent,int flags,int id){
        if(worker!=null)return START_NOT_STICKY;
        manager=getSystemService(NotificationManager.class);
        running=true;
        startForeground(WATCH,notice(SERVICE,"Connecting to home…"));
        worker=new Thread(this::listen,"Lamp requests");
        worker.start();
        return START_NOT_STICKY;
    }

    private void listen(){
        Connection limited;
        try {limited=Connection.saved(this).alerts();}
        catch(Exception unavailable){
            new Handler(Looper.getMainLooper()).post(()->{
                Toast.makeText(this,"Could not start alerts. Check the connection and pairing.",Toast.LENGTH_LONG).show();
                stopSelf();
            });
            return;
        }
        RequestAlerts alerts=new RequestAlerts();
        boolean connected=false;
        while(!stopped){
            try {
                Connection.Reply reply=limited.post("/alerts",alerts.cursor());
                if(stopped)return;
                if(reply.status==403 || !manager.areNotificationsEnabled()){stopSelf();return;}
                if(reply.status!=200)throw new java.io.IOException();
                JSONArray ids=new JSONArray(reply.text);
                Set<String> next=new HashSet<>();
                for(int i=0;i<ids.length();i++)next.add(ids.getString(i));
                if(!connected)manager.notify(WATCH,notice(SERVICE,"Listening for extra time requests"));
                connected=true;
                RequestAlerts.Action action=alerts.received(next,reply.text);
                if(action==RequestAlerts.Action.CLEAR)manager.cancel(REQUEST);
                else if(action==RequestAlerts.Action.SHOW)
                    manager.notify(REQUEST,notice(CHANNEL,"New request. Unlock the planner to review."));
            } catch(Exception offline){
                if(stopped)return;
                boolean visible=false;
                for(android.service.notification.StatusBarNotification entry:manager.getActiveNotifications())
                    if(entry.getId()==REQUEST)visible=true;
                alerts.offline(visible);
                manager.cancel(REQUEST);
                manager.notify(WATCH,notice(SERVICE,"Home server unavailable. Retrying…"));
                connected=false;
                try {Thread.sleep(30000);}catch(InterruptedException done){return;}
            }
        }
    }
    @Override public void onDestroy(){
        stopped=true;
        running=false;
        if(worker!=null)worker.interrupt();
        if(manager!=null)manager.cancel(REQUEST);
        stopForeground(STOP_FOREGROUND_REMOVE);
        super.onDestroy();
    }
}
