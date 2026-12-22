package my.watch;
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

    title("Watch keypad");
    toggle("Dial 0000 + number to type it", "set", "keypad", true, false);
    MainActivity.button(this, l, "Allow keypad input", () -> {
      if (android.os.Build.VERSION.SDK_INT < 29) { MainActivity.show("Needs Android 10 or newer"); return; }
      startActivityForResult(getSystemService(android.app.role.RoleManager.class)
          .createRequestRoleIntent(android.app.role.RoleManager.ROLE_CALL_REDIRECTION), 3);
    });

    MainActivity.button(this, l, "End keypad call", Phone::end);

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
