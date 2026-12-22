import os
J = 'mywatch/app/src/main/java/my/watch/'
R = 'mywatch/app/src/main/res/'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

def write(f, text):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, 'w').write(text)

# ---- name and a retro smartwatch icon
patch('mywatch/app/src/main/AndroidManifest.xml', '<application android:label="My Watch"',
      '<application android:label="noisePulse" android:icon="@mipmap/ic_launcher" android:roundIcon="@mipmap/ic_launcher_round"')
patch('mywatch/app/src/main/AndroidManifest.xml', '    <activity android:name=".SettingsActivity"/>', '    <activity android:name=".SettingsActivity"/>\n    <activity android:name=".TestsActivity"/>')
write(R + 'values/colors.xml', '<resources><color name="ic_bg">#1B1A2E</color></resources>\n')
icon = '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n  <background android:drawable="@color/ic_bg"/>\n  <foreground android:drawable="@drawable/ic_fg"/>\n</adaptive-icon>\n'
write(R + 'mipmap-anydpi-v26/ic_launcher.xml', icon)
write(R + 'mipmap-anydpi-v26/ic_launcher_round.xml', icon)
write(R + 'drawable/ic_fg.xml', '''<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
  <path android:fillColor="#8B7CFF" android:pathData="M42,22h24v12h-24z"/>
  <path android:fillColor="#8B7CFF" android:pathData="M42,74h24v12h-24z"/>
  <path android:fillColor="#8B7CFF" android:pathData="M36,32h36a6,6 0 0 1 6,6v32a6,6 0 0 1 -6,6h-36a6,6 0 0 1 -6,-6v-32a6,6 0 0 1 6,-6z"/>
  <path android:fillColor="#1B1A2E" android:pathData="M40,38h28a3,3 0 0 1 3,3v26a3,3 0 0 1 -3,3h-28a3,3 0 0 1 -3,-3v-26a3,3 0 0 1 3,-3z"/>
  <path android:fillColor="#8B7CFF" android:pathData="M78,46h4v14h-4z"/>
  <path android:strokeColor="#7CFFC4" android:strokeWidth="2.6" android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="M44,46l6,5l-6,5"/>
  <path android:strokeColor="#7CFFC4" android:strokeWidth="2.6" android:strokeLineCap="round" android:pathData="M53,58h8"/>
</vector>
''')

# ---- dark theme for every screen
patch(J + 'MainActivity.java', '  static Button button(', '''  static void theme(Activity a) {
    a.setTheme(a.getSharedPreferences("ui", 0).getBoolean("dark", false) ? android.R.style.Theme_Material : android.R.style.Theme_Material_Light);
  }

  static Button button(''')
patch(J + 'MainActivity.java', '    super.onCreate(b);\n', '    theme(this);\n    super.onCreate(b);\n')
patch(J + 'MainActivity.java', '    button(this, l, "Send test", () -> { if (WatchService.live != null) WatchService.live.notifyWatch("Phone test", "Hello from my app"); });\n', '')
patch(J + 'DebugActivity.java', '    super.onCreate(b);\n', '    MainActivity.theme(this);\n    super.onCreate(b);\n')

# ---- settings for the watch, and a Tests menu
write(J + 'TestsActivity.java', r'''package my.watch;
import android.app.Activity;
import android.os.Bundle;
import android.widget.*;

public class TestsActivity extends Activity {
  public void onCreate(Bundle b) {
    MainActivity.theme(this);
    super.onCreate(b);
    LinearLayout l = new LinearLayout(this);
    l.setOrientation(LinearLayout.VERTICAL);
    l.setPadding(40, 40, 40, 40);
    TextView info = new TextView(this);
    info.setText("Start the app first, then try a test. Results appear on the watch and in Debug.");
    info.setPadding(0, 0, 0, 30);
    l.addView(info);
    MainActivity.button(this, l, "Send test notification", () -> { if (WatchService.live != null) WatchService.live.notifyWatch("Phone test", "Hello from noisePulse"); });
    MainActivity.button(this, l, "Audio test", () -> { if (WatchService.live != null) WatchService.live.audioTest(); });
    MainActivity.button(this, l, "Clear debug log", () -> { getSharedPreferences("apps", 0).edit().putString("log", "").apply(); MainActivity.show("Log cleared"); });
    setContentView(l);
  }
}
''')
write(J + 'SettingsActivity.java', r'''package my.watch;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.widget.*;

public class SettingsActivity extends Activity {
  LinearLayout l;

  void title(String s) {
    TextView t = new TextView(this);
    t.setText(s);
    t.setTextSize(18);
    t.setPadding(0, 40, 0, 8);
    l.addView(t);
  }

  void toggle(String label, String file, String key, boolean def, boolean theme) {
    SharedPreferences p = getSharedPreferences(file, 0);
    Switch s = new Switch(this);
    s.setText(label);
    s.setChecked(p.getBoolean(key, def));
    s.setOnCheckedChangeListener((v, on) -> { p.edit().putBoolean(key, on).apply(); if (theme) recreate(); });
    l.addView(s);
  }

  void seek(String label, String file, String key, int def, int min, int max, int mult, String unit) {
    SharedPreferences p = getSharedPreferences(file, 0);
    TextView t = new TextView(this);
    t.setText(label + ": " + p.getInt(key, def) / mult + unit);
    t.setPadding(0, 20, 0, 0);
    SeekBar s = new SeekBar(this);
    s.setMax(max - min);
    s.setProgress(p.getInt(key, def) / mult - min);
    s.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
      public void onProgressChanged(SeekBar b, int v, boolean user) {
        t.setText(label + ": " + (v + min) + unit);
        if (user) p.edit().putInt(key, (v + min) * mult).apply();
      }
      public void onStartTrackingTouch(SeekBar b) { }
      public void onStopTrackingTouch(SeekBar b) { }
    });
    l.addView(t);
    l.addView(s);
  }

  public void onCreate(Bundle b) {
    MainActivity.theme(this);
    super.onCreate(b);
    l = new LinearLayout(this);
    l.setOrientation(LinearLayout.VERTICAL);
    l.setPadding(40, 40, 40, 40);

    title("Appearance");
    toggle("Dark theme", "ui", "dark", false, true);

    title("On the watch");
    toggle("Show WhatsApp messages", "set", "wa", true, false);
    toggle("Show Instagram messages", "set", "ig", true, false);
    toggle("Speak AI answers", "apps", "speak", false, false);
    seek("Voice volume", "apps", "vol", 50, 10, 100, 1, "%");
    seek("Text size per part", "set", "part", 150, 60, 170, 1, " bytes");
    seek("Seconds between parts", "set", "gap", 4, 1, 8, 1000 / 1000, " s");
    seek("Game message time", "set", "flash", 1500, 5, 40, 100, " tenths of a second");

    title("Messages");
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

    title("AI");
    EditText key = new EditText(this);
    key.setHint(getSharedPreferences("ai", MODE_PRIVATE).getString("key", "").isEmpty() ? "Paste Gemini API key" : "Key saved (paste to replace)");
    key.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
    l.addView(key);
    MainActivity.button(this, l, "Save AI key", () -> {
      getSharedPreferences("ai", MODE_PRIVATE).edit().putString("key", key.getText().toString().trim()).apply();
      key.setText("");
      MainActivity.show("Key saved");
    });

    title("Advanced");
    MainActivity.button(this, l, "Allow Termux commands", () -> requestPermissions(new String[]{"com.termux.permission.RUN_COMMAND"}, 2));
    MainActivity.button(this, l, "Tests", () -> startActivity(new Intent(this, TestsActivity.class)));

    ScrollView sv = new ScrollView(this);
    sv.addView(l);
    setContentView(sv);
  }
}
''')
# wire the new settings in
patch(J + 'Listener.java', 'if (WatchService.live != null) WatchService.live.notifyWatch(latest.name',
      'if (WatchService.live != null && getSharedPreferences("set", 0).getBoolean(p.equals("com.whatsapp") ? "wa" : "ig", true)) WatchService.live.notifyWatch(latest.name')
W = J + 'WatchService.java'
patch(W, '}, 1500); }', '}, getSharedPreferences("set", 0).getInt("flash", 1500)); }')
patch(W, 'cut(text, 150)', 'cut(text, getSharedPreferences("set", 0).getInt("part", 150))')
patch(W, 'n * 4000L', 'n * getSharedPreferences("set", 0).getInt("gap", 4) * 1000L')

# ---- only count the watch as an audio device if it really is the watch
patch(W, 'if (d.getType() == android.media.AudioDeviceInfo.TYPE_BLUETOOTH_SCO) watch = d;',
      'if (d.getType() == android.media.AudioDeviceInfo.TYPE_BLUETOOTH_SCO && String.valueOf(d.getProductName()).toLowerCase().matches(".*(color|pulse|noise).*")) watch = d;')
patch(W, '    speak("Audio test", true);', '''    if (Build.VERSION.SDK_INT >= 31)
      for (android.media.AudioDeviceInfo d : getSystemService(android.media.AudioManager.class).getAvailableCommunicationDevices())
        Apps.log(this, "call device type " + d.getType() + " " + d.getProductName());
    speak("Audio test", true);''')
patch(W, '"Watch is not a call-audio device"', '"Watch not offered as audio to apps"')
print('noisePulse update applied')
