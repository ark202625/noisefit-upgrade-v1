package my.watch;
import android.app.Activity;
import android.os.Bundle;
import android.widget.*;

public class DebugActivity extends Activity {
  static final String TREE = "KEYS\n"
      + "typing\n ├ previous/next: pick letter\n ├ play: add it\n ├ + : functions\n │  ├ messages: send, space, words, clear, cursor, save note, Messages > (WhatsApp, Instagram), Apps > (Notepad, Game)\n"
      + " │  ├ find: space, words, search, clear, cursor, exit\n │  └ edit: space, words, save, clear, cursor, exit\n"
      + " └ - : backspace (play)\n    ├ next: . , ? ! ' - : ; ( ) @ / & \" _ $\n    └ previous: 1 2 3 4 5 6 7 8 9 0\n"
      + "note opened\n ├ previous/next: text, EDIT, DELETE, EXIT\n └ play: choose (delete asks twice)\n"
      + "runner\n ├ next: step, previous: back\n ├ play: jump 2\n └ +/- : leave\nblackjack\n ├ play: deal\n ├ previous: hit\n ├ next: stand\n └ +/- : leave\n";

  public void onCreate(Bundle b) {
    MainActivity.theme(this);
    super.onCreate(b);
    StringBuilder s = new StringBuilder(TREE);
    s.append("\nGAME chips ").append(Apps.prefs(this).getInt("chips", 100)).append(", best ").append(Apps.prefs(this).getInt("best", 100));
    s.append("\n\nNOTES\n");
    org.json.JSONArray a = Apps.notes(this);
    for (int i = 0; i < a.length(); i++) s.append("• ").append(a.optString(i)).append('\n');
    s.append("\nLOG (newest first)\n").append(Apps.prefs(this).getString("log", ""));
    TextView v = new TextView(this);
    v.setPadding(30, 100, 30, 30);
    v.setTextIsSelectable(true);
    v.setText(s);
    ScrollView sv = new ScrollView(this);
    sv.addView(v);
    setContentView(sv);
  }
}
