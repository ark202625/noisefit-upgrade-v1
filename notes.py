J = 'mywatch/app/src/main/java/my/watch/'
W, U, T = [J + n + '.java' for n in ('WatchService', 'MainActivity', 'Typer')]

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

patch(T, '  String after = "";\n', '  String after = "";\n  String app = "msg"; // msg, search or edit\n')
patch(T, '    add("cursor", "");\n', '    add("cursor", "");\n    add("do", "Save note");\n    add("do", "Notepad");\n    add("do", "Game");\n')
patch(T, '    add("send", ""); add("space", "");\n', '''    if (!app.equals("msg")) {
      add("space", "");
      for (String w : s) add("word", w);
      if (!s.isEmpty()) idx = 1;
      add("do", app.equals("search") ? "Search" : "Save note"); add("clear", ""); add("cursor", ""); add("do", "Exit");
      return;
    }
    add("send", ""); add("space", "");
''')
patch(T, '        case "space": space()', '        case "do": close(); return "#do:" + val;\n        case "space": space()')
patch(T, '        case "space": s =', '        case "do": s = val + " play=yes"; break;\n        case "space": s =')
patch(T, 'tail(val, 10) + " " + (idx - 1) + "/" + suggestions().size() + " play=add"', 'tail(val, 16) + " play=add"')
patch(T, '&\\""', '&\\"_$"')

open(J + 'Apps.java', 'w').write(r'''package my.watch;
import android.content.*;
import java.util.*;
import org.json.JSONArray;

// notepad, game, saved progress and the action log
class Apps {
  static String state = "type", keptDraft = "", keptAfter = "";
  static List<Integer> found = new ArrayList<>();
  static int sel, note = -1, chips = 100, best = 100, you, dealer;
  static boolean sure, playing;
  static final Random rnd = new Random();

  static SharedPreferences prefs(Context c) { return c.getSharedPreferences("apps", 0); }
  static JSONArray notes(Context c) {
    try { return new JSONArray(prefs(c).getString("notes", "[]")); } catch (Exception e) { return new JSONArray(); }
  }
  static void store(Context c, JSONArray a) { prefs(c).edit().putString("notes", a.toString()).apply(); }
  static void log(Context c, String s) {
    String all = new java.text.SimpleDateFormat("dd/MM HH:mm:ss ", Locale.US).format(new Date()) + s + "\n" + prefs(c).getString("log", "");
    prefs(c).edit().putString("log", all.substring(0, Math.min(8000, all.length()))).apply();
  }

  static String press(Context c, Typer t, int code) {
    String out = null;
    boolean ok = code == 1 || code == 2;
    int step = code == 4 ? 1 : -1;
    if (state.equals("game")) game(t, code);
    else if (state.equals("results")) {
      if (code == 3 || code == 4) sel = (sel + step + found.size()) % found.size();
      else if (ok && found.get(sel) >= 0) { note = found.get(sel); state = "view"; sel = 0; sure = false; }
      else state = "type";
    } else if (state.equals("view")) view(c, t, code);
    else {
      out = t.press(code);
      if (out != null && out.startsWith("#do:")) { act(c, t, out.substring(4)); out = null; }
    }
    log(c, "key " + code + " -> " + line(c, t));
    prefs(c).edit().putString("state", state).putString("app", t.app).putString("draft", t.draft).putString("after", t.after)
        .putString("kd", keptDraft).putString("ka", keptAfter).putInt("note", note).putInt("chips", chips).putInt("best", best).apply();
    return out;
  }

  static void load(Context c, Typer t) {
    SharedPreferences p = prefs(c);
    state = p.getString("state", "type");
    if (!state.equals("type")) state = "type";
    t.app = p.getString("app", "msg");
    t.draft = p.getString("draft", "");
    t.after = p.getString("after", "");
    keptDraft = p.getString("kd", "");
    keptAfter = p.getString("ka", "");
    note = p.getInt("note", -1);
    chips = p.getInt("chips", 100);
    best = p.getInt("best", 100);
  }

  static void leave(Typer t) {
    if (!t.app.equals("msg")) { t.draft = keptDraft; t.after = keptAfter; }
    t.app = "msg"; state = "type"; note = -1;
  }

  static void act(Context c, Typer t, String what) {
    String text = (t.draft + t.after).trim();
    JSONArray a = notes(c);
    if (what.equals("Notepad")) {
      keptDraft = t.draft; keptAfter = t.after;
      t.draft = t.after = ""; t.app = "search"; note = -1;
    } else if (what.equals("Game")) { state = "game"; playing = false; }
    else if (what.equals("Exit")) leave(t);
    else if (what.equals("Search")) {
      found.clear();
      for (int i = a.length() - 1; i >= 0; i--)
        if (a.optString(i).toLowerCase().contains(text.toLowerCase())) found.add(i);
      if (found.isEmpty()) found.add(-1);
      state = "results"; sel = 0;
    } else if (what.equals("Save note") && !text.isEmpty()) {
      try { if (t.app.equals("edit") && note >= 0) a.put(note, text); else a.put(text); } catch (Exception e) { return; }
      store(c, a);
      if (t.app.equals("edit")) leave(t); else t.draft = t.after = "";
    }
  }

  static List<String> options(Context c) {
    String s = notes(c).optString(note);
    List<String> o = new ArrayList<>();
    for (int i = 0; i < s.length(); i += 24) o.add(s.substring(i, Math.min(s.length(), i + 24)));
    o.add("EDIT"); o.add(sure ? "SURE? play=delete" : "DELETE"); o.add("EXIT");
    return o;
  }

  static void view(Context c, Typer t, int code) {
    List<String> o = options(c);
    if (code == 3 || code == 4) { sel = (sel + (code == 4 ? 1 : o.size() - 1)) % o.size(); sure = false; return; }
    if (code == 5 || code == 6) { state = "type"; return; }
    int fromEnd = o.size() - sel;
    if (fromEnd == 3) { t.draft = notes(c).optString(note); t.after = ""; t.app = "edit"; state = "type"; }
    else if (fromEnd == 2) {
      if (!sure) { sure = true; return; }
      JSONArray a = notes(c); a.remove(note); store(c, a); leave(t);
    } else if (fromEnd == 1) leave(t);
  }

  static int card() { return Math.min(10, rnd.nextInt(13) + 1); }

  // blackjack, 10 chips a hand, aces count as 1
  static String result = "";
  static void game(Typer t, int code) {
    if (code == 5 || code == 6) { state = "type"; return; }
    if (!playing) {
      if (chips < 10) chips = 100;
      you = card() + card(); dealer = card(); playing = true;
      return;
    }
    if (code == 3) { you += card(); if (you <= 21) return; }
    else if (code != 4) return;
    while (you <= 21 && dealer < 17) dealer += card();
    if (you > 21 || (dealer <= 21 && dealer > you)) { chips -= 10; result = "LOST"; }
    else if (dealer > 21 || you > dealer) { chips += 10; result = "WON"; }
    else result = "DRAW";
    best = Math.max(best, chips);
    playing = false;
  }

  static String line(Context c, Typer t) {
    String s;
    if (state.equals("game"))
      s = playing ? "You" + you + " D" + dealer + " <hit stand>"
          : (result.isEmpty() ? "Blackjack" : result + " " + you + ":" + dealer) + " $" + chips + " play";
    else if (state.equals("results"))
      s = found.get(sel) < 0 ? "No notes found" : (sel + 1) + "/" + found.size() + " " + notes(c).optString(found.get(sel));
    else if (state.equals("view")) s = options(c).get(sel);
    else s = (t.app.equals("search") ? "Find:" : t.app.equals("edit") ? "Ed:" : "") + t.line();
    return s.substring(0, Math.min(26, s.length()));
  }
}
''')

open(J + 'DebugActivity.java', 'w').write(r'''package my.watch;
import android.app.Activity;
import android.os.Bundle;
import android.widget.*;

public class DebugActivity extends Activity {
  static final String TREE = "KEYS\n"
      + "typing\n ├ previous/next: pick letter\n ├ play: add it\n ├ + : functions\n │  ├ messages: send, space, words, clear, chats, cursor, save note, notepad, game\n"
      + " │  ├ find: space, words, search, clear, cursor, exit\n │  └ edit: space, words, save, clear, cursor, exit\n"
      + " └ - : backspace (play)\n    ├ next: . , ? ! ' - : ; ( ) @ / & \" _ $\n    └ previous: 1 2 3 4 5 6 7 8 9 0\n"
      + "note opened\n ├ previous/next: text, EDIT, DELETE, EXIT\n └ play: choose (delete asks twice)\n"
      + "game\n ├ play: deal\n ├ previous: hit\n ├ next: stand\n └ +/- : leave\n";

  public void onCreate(Bundle b) {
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
''')

patch(W, 'String sent = typer.press(d[8]);', 'String sent = Apps.press(this, typer, d[8]);')
patch(W, 'sending = screen(typer.line());', 'sending = screen(Apps.line(this, typer));')
patch(W, '    bt = getSystemService', '    Apps.load(this, typer);\n    bt = getSystemService')
patch(U, '    log = new TextView(this);', '    button(l, "Debug", () -> startActivity(new Intent(this, DebugActivity.class)));\n    log = new TextView(this);')
patch('mywatch/app/src/main/AndroidManifest.xml', '    <service android:name=".WatchService"', '    <activity android:name=".DebugActivity"/>\n    <service android:name=".WatchService"')
print('Notepad added')
