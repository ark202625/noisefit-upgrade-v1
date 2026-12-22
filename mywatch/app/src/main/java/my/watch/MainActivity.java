package my.watch;
import android.app.Activity;
import android.content.Intent;
import android.os.*;
import android.widget.*;

public class MainActivity extends Activity {
  static TextView log;
  static String last = "Press Start";
  static void show(String s) { last = s; if (log != null) log.setText(s); }

  public void onCreate(Bundle b) {
    super.onCreate(b);
    LinearLayout l = new LinearLayout(this);
    l.setOrientation(LinearLayout.VERTICAL);
    l.setPadding(40, 120, 40, 40);
    button(l, "Start", () -> startForegroundService(new Intent(this, WatchService.class)));
    button(l, "Send test", () -> { if (WatchService.live != null) WatchService.live.notifyWatch("Phone test", "Hello from my app"); });
    button(l, "Stop", () -> { stopService(new Intent(this, WatchService.class)); show("Stopped"); });
    button(l, "Message access", () -> startActivity(new Intent("android.settings.ACTION_NOTIFICATION_LISTENER_SETTINGS")));
    EditText key = new EditText(this);
    key.setHint("Paste Gemini API key");
    key.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
    l.addView(key);
    button(l, "Save AI key", () -> {
      getSharedPreferences("ai", MODE_PRIVATE).edit().putString("key", key.getText().toString().trim()).apply();
      key.setText("");
      show("Key saved");
    });
    EditText people = new EditText(this);
    people.setHint("wa, mom, 919876543210");
    people.setMinLines(3);
    people.setText(getSharedPreferences("contacts", 0).getString("list", ""));
    l.addView(people);
    button(l, "Save names", () -> {
      getSharedPreferences("contacts", 0).edit().putString("list", people.getText().toString()).apply();
      Listener.load(this);
      show("Names saved");
    });
    button(l, "Debug", () -> startActivity(new Intent(this, DebugActivity.class)));
    button(l, "Audio test", () -> { if (WatchService.live != null) WatchService.live.audioTest(); });
    log = new TextView(this);
    log.setTextSize(18);
    log.setText(last);
    l.addView(log);
    ScrollView sv = new ScrollView(this);
    sv.addView(l);
    setContentView(sv);
    if (Build.VERSION.SDK_INT >= 31)
      requestPermissions(new String[]{"android.permission.BLUETOOTH_SCAN", "android.permission.BLUETOOTH_CONNECT", "android.permission.POST_NOTIFICATIONS", "com.termux.permission.RUN_COMMAND"}, 1);
    else requestPermissions(new String[]{"android.permission.ACCESS_FINE_LOCATION", "com.termux.permission.RUN_COMMAND"}, 1);
  }
  void button(LinearLayout l, String name, Runnable r) {
    Button x = new Button(this);
    x.setText(name);
    x.setOnClickListener(v -> { try { r.run(); } catch (Exception e) { show("Allow the permissions first: " + e.getMessage()); } });
    l.addView(x);
  }
}
