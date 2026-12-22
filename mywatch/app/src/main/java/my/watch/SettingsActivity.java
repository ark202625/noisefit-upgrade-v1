package my.watch;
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
