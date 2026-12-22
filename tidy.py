import glob, os
J = 'mywatch/app/src/main/java/my/watch/'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

# 1. the crash when a punctuation mark ends the text, and a safety net for any other mistake
patch(J + 'Apps.java', '    String w = parts[parts.length - 1];', '    if (parts.length == 0) return;\n    String w = parts[parts.length - 1];')
patch(J + 'WatchService.java', '      h.post(() -> received(u, v));',
      '      h.post(() -> { try { received(u, v); } catch (Exception e) { Apps.log(WatchService.this, "ERROR " + e); } });')

# 2. a cleaner app: one screen with the essentials, everything else under Settings
open(J + 'MainActivity.java', 'w').write(r'''package my.watch;
import android.app.Activity;
import android.content.Intent;
import android.os.*;
import android.widget.*;

public class MainActivity extends Activity {
  static TextView log;
  static String last = "Press Start";
  static void show(String s) { last = s; if (log != null) log.setText(s); }

  static Button button(Activity a, LinearLayout l, String name, Runnable r) {
    Button x = new Button(a);
    x.setText(name);
    x.setOnClickListener(v -> { try { r.run(); } catch (Exception e) { show("Allow the permissions first: " + e.getMessage()); } });
    l.addView(x);
    return x;
  }

  public void onCreate(Bundle b) {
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
    button(this, l, "Settings", () -> startActivity(new Intent(this, SettingsActivity.class)));
    button(this, l, "Debug", () -> startActivity(new Intent(this, DebugActivity.class)));
    setContentView(l);
    if (Build.VERSION.SDK_INT >= 31)
      requestPermissions(new String[]{"android.permission.BLUETOOTH_SCAN", "android.permission.BLUETOOTH_CONNECT", "android.permission.POST_NOTIFICATIONS"}, 1);
    else requestPermissions(new String[]{"android.permission.ACCESS_FINE_LOCATION"}, 1);
  }
}
''')
open(J + 'SettingsActivity.java', 'w').write(r'''package my.watch;
import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.widget.*;

public class SettingsActivity extends Activity {
  TextView title(LinearLayout l, String s) {
    TextView t = new TextView(this);
    t.setText(s);
    t.setTextSize(18);
    t.setPadding(0, 40, 0, 8);
    l.addView(t);
    return t;
  }

  public void onCreate(Bundle b) {
    super.onCreate(b);
    LinearLayout l = new LinearLayout(this);
    l.setOrientation(LinearLayout.VERTICAL);
    l.setPadding(40, 100, 40, 40);

    title(l, "Messages");
    MainActivity.button(this, l, "Allow message access", () -> startActivity(new Intent("android.settings.ACTION_NOTIFICATION_LISTENER_SETTINGS")));
    EditText people = new EditText(this);
    people.setHint("wa, mom, 919876543210  (one per line)");
    people.setMinLines(3);
    people.setText(getSharedPreferences("contacts", 0).getString("list", ""));
    l.addView(people);
    MainActivity.button(this, l, "Save names", () -> {
      getSharedPreferences("contacts", 0).edit().putString("list", people.getText().toString()).apply();
      Listener.load(this);
      MainActivity.show("Names saved");
    });

    title(l, "AI");
    EditText key = new EditText(this);
    key.setHint(getSharedPreferences("ai", MODE_PRIVATE).getString("key", "").isEmpty() ? "Paste Gemini API key" : "Key saved (paste to replace)");
    key.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
    l.addView(key);
    MainActivity.button(this, l, "Save AI key", () -> {
      getSharedPreferences("ai", MODE_PRIVATE).edit().putString("key", key.getText().toString().trim()).apply();
      key.setText("");
      MainActivity.show("Key saved");
    });

    title(l, "Voice and commands");
    MainActivity.button(this, l, "Audio test", () -> { if (WatchService.live != null) WatchService.live.audioTest(); });
    MainActivity.button(this, l, "Allow Termux commands", () -> requestPermissions(new String[]{"com.termux.permission.RUN_COMMAND"}, 2));

    ScrollView sv = new ScrollView(this);
    sv.addView(l);
    setContentView(sv);
  }
}
''')
patch('mywatch/app/src/main/AndroidManifest.xml', '    <activity android:name=".DebugActivity"/>', '    <activity android:name=".DebugActivity"/>\n    <activity android:name=".SettingsActivity"/>')

# 3. one readme instead of a pile of patch scripts
open('README.md', 'w').write('''# My Watch

Light Android app that turns the Noise ColorFit Pulse 3 music screen into a keyboard and display.
No tracking, no ads. Source is in `mywatch/app/src/main/java/my/watch/`:

- `WatchService`: Bluetooth link, the watch's message protocol, replies, AI, web text, voice
- `Typer`: the watch keyboard (letters, menus, cursor, learned words)
- `Apps`: notepad, game library, saved progress and the log
- `Run`: the side-scrolling game
- `Listener`: reads WhatsApp and Instagram notifications for replies
- `MainActivity`, `SettingsActivity`, `DebugActivity`: the screens

Every push builds an APK: `releases/latest/download/watch.apk`.
''')

# 4. the earlier patch scripts are already part of the code, so remove them
for f in glob.glob('*.py'):
    os.remove(f)
print('Tidied: fixed the crash, cleaner app, old scripts removed')
