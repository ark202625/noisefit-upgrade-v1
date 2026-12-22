package my.watch;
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
    if (state.equals("library")) {
      if (code == 3 || code == 4) sel = 1 - sel;
      else if (!ok) state = "type";
      else if (sel == 0) { state = "game"; playing = false; }
      else { state = "run"; Run.open(c); }
    } else if (state.equals("run")) {
      if (code == 5 || code == 6) state = "type"; else Run.press(c, code);
    } else if (state.equals("game")) game(t, code);
    else if (state.equals("results")) {
      if (code == 3 || code == 4) sel = (sel + step + found.size()) % found.size();
      else if (ok && found.get(sel) >= 0) { note = found.get(sel); state = "view"; sel = 0; sure = false; }
      else state = "type";
    } else if (state.equals("view")) view(c, t, code);
    else {
      String before = t.draft + t.after;
      out = t.press(code);
      learn(c, t, before, out);
      if (out != null && out.startsWith("#do:")) { act(c, t, out.substring(4)); out = null; }
    }
    log(c, "key " + code + " -> " + (state.equals("run") ? "run" : line(c, t)));
    prefs(c).edit().putString("state", state).putString("app", t.app).putString("draft", t.draft).putString("after", t.after)
        .putString("kd", keptDraft).putString("ka", keptAfter).putInt("note", note).putInt("chips", chips).putInt("best", best).apply();
    return out;
  }

  // counts the last finished word; words used twice or more come first in suggestions
  static void learn(Context c, Typer t, String before, String out) {
    String now = t.draft + t.after, text = null;
    if (out != null && !out.startsWith("#do:")) text = out;
    else if (now.endsWith(" ") && !before.endsWith(" ")) text = now;
    if (text == null || t.app.equals("search")) return;
    String[] parts = text.toLowerCase().trim().split("[^a-z]+");
    if (parts.length == 0) return;
    String w = parts[parts.length - 1];
    if (w.length() < 2) return;
    try {
      org.json.JSONObject f = new org.json.JSONObject(prefs(c).getString("freq", "{}"));
      f.put(w, f.optInt(w) + 1);
      prefs(c).edit().putString("freq", f.toString()).apply();
      t.learned(f);
    } catch (Exception e) { }
  }

  static void load(Context c, Typer t) {
    SharedPreferences p = prefs(c);
    state = p.getString("state", "type");
    if (!state.equals("type")) state = "type";
    t.app = p.getString("app", "msg");
    t.draft = p.getString("draft", "");
    t.after = p.getString("after", "");
    try { t.learned(new org.json.JSONObject(p.getString("freq", "{}"))); } catch (Exception e) { }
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
    } else if (what.equals("Game")) { state = "library"; sel = 0; }
    else if (what.equals("Exit")) leave(t);
    else if (what.equals("Volume")) {
      int v = prefs(c).getInt("vol", 50) % 100 + 25;
      prefs(c).edit().putInt("vol", v).apply();
      if (WatchService.live != null) WatchService.live.notifyWatch("Volume", v + "%");
    }
    else if (what.equals("Voice")) {
      boolean on = !prefs(c).getBoolean("speak", false);
      prefs(c).edit().putBoolean("speak", on).apply();
      if (WatchService.live != null) WatchService.live.notifyWatch("Voice", on ? "Spoken answers ON" : "Spoken answers OFF");
    }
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
    if (state.equals("library")) s = "< " + (sel == 0 ? "Blackjack" : "Runner") + " > play=open";
    else if (state.equals("run")) s = Run.line();
    else if (state.equals("game"))
      s = playing ? "You" + you + " D" + dealer + " <hit stand>"
          : (result.isEmpty() ? "Blackjack" : result + " " + you + ":" + dealer) + " $" + chips + " play";
    else if (state.equals("results"))
      s = found.get(sel) < 0 ? "No notes found" : (sel + 1) + "/" + found.size() + " " + notes(c).optString(found.get(sel));
    else if (state.equals("view")) s = options(c).get(sel);
    else s = (t.app.equals("search") ? "Find:" : t.app.equals("edit") ? "Ed:" : "") + t.line();
    return s.substring(0, Math.min(26, s.length()));
  }
}
