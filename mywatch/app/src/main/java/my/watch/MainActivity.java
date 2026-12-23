package my.watch;
import android.app.Activity;
import android.content.Intent;
import android.os.*;
import android.widget.*;

public class MainActivity extends Activity {
  static TextView log;
  static String last = "Press Start";
  static void show(String s) { last = s; if (log != null) log.setText(s); }

  static void theme(Activity a) {
    a.setTheme(a.getSharedPreferences("ui", 0).getBoolean("dark", false) ? android.R.style.Theme_Material : android.R.style.Theme_Material_Light);
  }

  static Button button(Activity a, LinearLayout l, String name, Runnable r) {
    Button x = new Button(a);
    x.setText(name);
    x.setOnClickListener(v -> { try { r.run(); } catch (Exception e) { show("Allow the permissions first: " + e.getMessage()); } });
    l.addView(x);
    return x;
  }

  public void onCreate(Bundle b) {
    theme(this);
    super.onCreate(b);
    LinearLayout l = new LinearLayout(this);
    l.setOrientation(LinearLayout.VERTICAL);
    l.setPadding(40, 120, 40, 40);
    log = new TextView(this);
    log.setTextSize(20);
    log.setPadding(0, 0, 0, 40);
    log.setText(last);
    l.addView(log);
    Button go = button(this, l, "", () -> {
      if (WatchService.live == null) startForegroundService(new Intent(this, WatchService.class));
      else { stopService(new Intent(this, WatchService.class)); show("Stopped"); }
    });
    go.setTextSize(20);
    go.postDelayed(new Runnable() {
      public void run() { go.setText(WatchService.live == null ? "Start" : "Stop"); go.postDelayed(this, 700); }
    }, 0);
    button(this, l, "Send test", () -> { if (WatchService.live != null) WatchService.live.notifyWatch("Phone test", "Hello from my app"); });
    button(this, l, "Send picture to watch", () -> startActivity(new Intent(this, FaceActivity.class)));
    button(this, l, "Settings", () -> startActivity(new Intent(this, SettingsActivity.class)));
    button(this, l, "Debug", () -> startActivity(new Intent(this, DebugActivity.class)));
    setContentView(l);
    if (Build.VERSION.SDK_INT >= 31)
      requestPermissions(new String[]{"android.permission.BLUETOOTH_SCAN", "android.permission.BLUETOOTH_CONNECT", "android.permission.POST_NOTIFICATIONS"}, 1);
    else requestPermissions(new String[]{"android.permission.ACCESS_FINE_LOCATION"}, 1);
  }
}
