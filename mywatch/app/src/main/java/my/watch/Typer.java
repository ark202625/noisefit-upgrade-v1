package my.watch;
import java.util.*;

// keys: 1/2 confirm, 3 previous, 4 next, 5 volume up, 6 volume down
class Typer {
  String[] words, base;
  String draft = "";
  int pos, idx;
  char mode = 'L';
  boolean minusRoot;
  List<String[]> items = new ArrayList<>();
  Listener.Target chosen;
  String after = "";
  String app = "msg"; // msg, search or edit
  Typer(String[] w) { words = w; base = w; }

  void learned(org.json.JSONObject f) {
    List<String> l = new ArrayList<>();
    for (Iterator<String> k = f.keys(); k.hasNext(); ) { String w = k.next(); if (f.optInt(w) >= 2) l.add(w); }
    l.sort((a, b) -> f.optInt(b) - f.optInt(a));
    LinkedHashSet<String> all = new LinkedHashSet<>(l.subList(0, Math.min(300, l.size())));
    all.addAll(Arrays.asList(base));
    words = all.toArray(new String[0]);
  }

  String frag() { return draft.substring(draft.lastIndexOf(' ') + 1); }
  List<String> suggestions() {
    List<String> s = new ArrayList<>();
    String f = frag();
    for (String w : words) if (!f.isEmpty() && s.size() < 8 && w.startsWith(f) && !w.equals(f)) s.add(w);
    return s;
  }
  List<String> ring() {
    String f = frag();
    Map<String, Double> m = new LinkedHashMap<>();
    for (int i = 0; i < words.length; i++)
      if (words[i].startsWith(f) && words[i].length() > f.length())
        m.merge(words[i].substring(f.length(), f.length() + 1), 1.0 / (i + 1), Double::sum);
    List<String> r = new ArrayList<>(m.keySet());
    r.sort((a, b) -> Double.compare(m.get(b), m.get(a)));
    for (char c = 'a'; c <= 'z'; c++) if (!m.containsKey("" + c)) r.add("" + c);
    r.add("SP");
    return r;
  }
  void add(String kind, String val) { items.add(new String[]{kind, val}); }
  void open(char owner) {
    mode = owner; items.clear(); idx = 0; minusRoot = owner == '-';
    if (minusRoot) { add("bs", ""); return; }
    List<String> s = suggestions();
    if (!app.equals("msg")) {
      add("space", "");
      for (String w : s) add("word", w);
      if (!s.isEmpty()) idx = 1;
      add("do", app.equals("search") ? "Search" : "Save note"); add("clear", ""); add("cursor", ""); add("do", "Exit");
      return;
    }
    add("send", ""); add("space", "");
    for (String w : s) add("word", w);
    add("clear", "");
    add("cursor", "");
    add("do", "Save note");
    add("group", "Messages");
    add("group", "Apps");
    if (!s.isEmpty()) idx = 2;
  }
  void close() { mode = 'L'; pos = 0; }
  void space() { if (!draft.isEmpty() && !draft.endsWith(" ")) draft += " "; }

  String press(int code) {
    boolean ok = code == 1 || code == 2;
    if (mode == 'C') {
      if (code == 3) {
        if (!draft.isEmpty()) { after = tail(draft, 1) + after; draft = draft.substring(0, draft.length() - 1); }
      } else if (code == 4) {
        if (!after.isEmpty()) { draft += after.charAt(0); after = after.substring(1); }
      } else close();
      return null;
    }
    if (mode == 'L') {
      List<String> r = ring();
      if (code == 3 || code == 4) pos = (pos + (code == 4 ? 1 : r.size() - 1)) % r.size();
      else if (code == 5 || code == 6) open(code == 5 ? '+' : '-');
      else if (ok) {
        if (r.get(pos).equals("SP")) space(); else draft += r.get(pos);
        pos = 0;
      }
    } else if (code == 3 || code == 4) {
      if (minusRoot) {
        minusRoot = false; items.clear(); idx = 0;
        for (char c : (code == 4 ? ".,?!'-:;()@/&\"_$" : "1234567890").toCharArray()) add(code == 4 ? "punct" : "digit", "" + c);
      } else idx = (idx + (code == 4 ? 1 : items.size() - 1)) % items.size();
    } else if (code == 5 || code == 6) {
      char key = code == 5 ? '+' : '-';
      if (key == mode) close(); else open(key);
    } else if (ok) {
      String kind = items.get(idx)[0], val = items.get(idx)[1];
      switch (kind) {
        case "send": String t = (draft + after).trim(); draft = after = ""; close(); return t.isEmpty() ? null : t;
        case "do": close(); return "#do:" + val;
        case "group":
          items.clear(); idx = 0;
          if (val.equals("Messages")) { add("app", "WhatsApp"); add("app", "Instagram"); }
          else { add("do", "Notepad"); add("do", "Game"); add("do", "Voice"); add("do", "Volume"); }
          break;
        case "space": space(); close(); break;
        case "app":
          String p = val.equals("WhatsApp") ? "com.whatsapp" : "com.instagram.android";
          items.clear(); idx = 0;
          for (Map.Entry<String, Listener.Target> e : Listener.chats.entrySet())
            if (e.getValue().app.equals(p)) items.add(0, new String[]{"chat", e.getKey()});
          while (items.size() > 20) items.remove(20);
          if (items.isEmpty()) add("none", "");
          break;
        case "chat": chosen = Listener.chats.get(val); close(); break;
        case "none": close(); break;
        case "word": draft = draft.substring(0, draft.length() - frag().length()) + val + " "; close(); break;
        case "clear": draft = after = ""; close(); break;
        case "cursor": mode = 'C'; break;
        case "bs": if (!draft.isEmpty()) draft = draft.substring(0, draft.length() - 1); break;
        case "digit": draft += val; break;
        case "punct":
          if (".,?!:;)".contains(val) && draft.endsWith(" ")) draft = draft.substring(0, draft.length() - 1);
          draft += val;
          if (".,?!:;".contains(val)) draft += " ";
          close();
      }
    }
    return null;
  }

  static String tail(String s, int n) { return s.substring(Math.max(0, s.length() - n)); }
  String line() {
    String s;
    if (mode == 'C') {
      s = "<> " + tail(draft, 11) + "|" + after;
      return s.substring(0, Math.min(26, s.length()));
    }
    if (mode == 'L') {
      String c = ring().get(pos);
      String k = "[" + (c.equals("SP") ? "_" : c) + "]";
      if (chosen != null && draft.isEmpty() && after.isEmpty()) s = k + " to " + chosen.name;
      else if (after.isEmpty()) s = tail(draft, 17) + k + (suggestions().isEmpty() ? "" : " +");
      else s = tail(draft, 12) + k + after;
    } else {
      String kind = items.get(idx)[0], val = items.get(idx)[1];
      switch (kind) {
        case "send": s = "SEND? play=yes"; break;
        case "do": s = val + " play=yes"; break;
        case "group": s = val + " > play=open"; break;
        case "space": s = "SPACE? play=yes"; break;
        case "clear": s = "CLEAR ALL? play=yes"; break;
        case "word": s = tail(val, 16) + " play=add"; break;
        case "app": s = val + " > play=open"; break;
        case "chat": s = val; break;
        case "cursor": s = "MOVE CURSOR play=yes"; break;
        case "none": s = "No chats yet"; break;
        case "bs": s = tail(draft, 12) + "< play=del"; break;
        default: s = tail(draft, 10) + "[" + val + "] play=add";
      }
      s = mode + " " + s;
    }
    return s.substring(0, Math.min(26, s.length()));
  }
}
