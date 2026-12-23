# Text browser on the music screen: /site.com opens it.
J = 'mywatch/app/src/main/java/my/watch/'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

open(J + 'Browser.java', 'w').write(r'''package my.watch;
import java.net.*;
import java.util.*;
import java.util.regex.*;

// prev/next scroll, volume jumps between links, play opens a link (or closes on plain text)
class Browser {
  static boolean on;
  static int at, request;
  static List<String> lines = new ArrayList<>(), links = new ArrayList<>(); // links: URL or null per line
  static final ArrayDeque<String> history = new ArrayDeque<>();
  static String url = "";

  static String line() { return lines.get(at); }

  static void message(String s) {
    lines = new ArrayList<>(Collections.singletonList(s));
    links = new ArrayList<>(Collections.singletonList((String) null));
    at = 0;
  }

  static void open(WatchService w, String address) {
    on = true;
    int mine = ++request;
    message("Loading...");
    w.redraw = true; w.pump();
    new Thread(() -> {
      String html = null, base = address;
      try {
        HttpURLConnection c = (HttpURLConnection) new URL(address).openConnection();
        c.setConnectTimeout(15000);
        c.setReadTimeout(20000);
        c.setRequestProperty("User-Agent", "Mozilla/5.0 (Mobile)");
        java.io.Reader in = new java.io.InputStreamReader(c.getInputStream(), "UTF-8");
        StringBuilder page = new StringBuilder();
        char[] buf = new char[4096];
        for (int n; page.length() < 400000 && (n = in.read(buf)) > 0; ) page.append(buf, 0, n);
        in.close();
        html = page.toString();
        base = c.getURL().toString();
      } catch (Exception e) { }
      String body = html, from = base;
      w.h.post(() -> {
        if (mine != request || !on) return;
        if (body == null) message("Could not open. play=close");
        else { url = from; load(body, from); }
        w.redraw = true; w.pump();
      });
    }).start();
  }

  static String press(WatchService w, int code) {
    if (code == 4) at = (at + 1) % lines.size();
    else if (code == 3) at = (at + lines.size() - 1) % lines.size();
    else if (code == 5 || code == 6) {
      int step = code == 6 ? 1 : lines.size() - 1; // down = next link
      for (int i = 1, j = at; i <= lines.size(); i++) {
        j = (j + step) % lines.size();
        if (links.get(j) != null) { at = j; break; }
      }
    } else {
      String to = links.get(at);
      if (to == null) { on = false; history.clear(); }
      else if (to.equals("back")) open(w, history.pop());
      else { history.push(url); open(w, to); }
    }
    return null;
  }

  static String plain(String s) {
    s = s.replaceAll("<[^>]*>", " ");
    Matcher m = Pattern.compile("&(#x?[0-9a-fA-F]+|[a-z]+);").matcher(s);
    StringBuffer o = new StringBuffer();
    while (m.find()) {
      String e = m.group(1), r = " ";
      if (e.equals("amp")) r = "&";
      else if (e.equals("lt")) r = "<";
      else if (e.equals("gt")) r = ">";
      else if (e.equals("quot")) r = "\"";
      else if (e.equals("apos")) r = "'";
      else if (e.startsWith("#")) try {
        int n = e.startsWith("#x") ? Integer.parseInt(e.substring(2), 16) : Integer.parseInt(e.substring(1));
        r = new String(Character.toChars(n));
      } catch (Exception x) { }
      m.appendReplacement(o, Matcher.quoteReplacement(r));
    }
    m.appendTail(o);
    return o.toString().replaceAll("[\\s\\xA0\\uFFFC]+", " ").trim();
  }

  static void add(String text, String link) {
    if (lines.size() >= 600) return;
    lines.add(text); links.add(link);
  }

  static void wrap(String s) {
    while (!s.isEmpty() && lines.size() < 600) {
      int cut = s.length();
      if (cut > 26) { cut = s.lastIndexOf(' ', 26); if (cut < 1) cut = 26; }
      add(s.substring(0, cut).trim(), null);
      s = s.substring(cut).trim();
    }
  }

  static void load(String html, String base) {
    lines = new ArrayList<>(); links = new ArrayList<>(); at = 0;
    if (!history.isEmpty()) add("< Back", "back");
    String body = html.replaceAll("(?is)<!--.*?-->", " ").replaceAll("(?is)<(script|style|head|svg|noscript)\\b.*?</\\1\\s*>", " ");
    Matcher a = Pattern.compile("(?is)<a\\b[^>]*?\\shref\\s*=\\s*[\"']([^\"']*)[\"'][^>]*>(.*?)</a\\s*>").matcher(body);
    int from = 0;
    while (a.find()) {
      wrap(plain(body.substring(from, a.start())));
      from = a.end();
      String label = plain(a.group(2)), to = null;
      try {
        URL u = new URL(new URL(base), a.group(1).replace("&amp;", "&").trim());
        if (u.getProtocol().startsWith("http") && !a.group(1).startsWith("#")) to = u.toString();
      } catch (Exception x) { }
      if (label.isEmpty()) continue;
      if (to == null) wrap(label);
      else add("> " + label.substring(0, Math.min(24, label.length())), to);
    }
    wrap(plain(body.substring(from)));
    if (lines.isEmpty() || (lines.size() == 1 && !history.isEmpty())) add("No readable text", null);
    add("-- end. play=close --", null);
  }
}
''')

S = J + 'WatchService.java'
patch(S, '          String sent = Apps.press(this, typer, d[8]);',
         '          String sent = Browser.on ? Browser.press(this, d[8]) : Apps.press(this, typer, d[8]);')
patch(S, 'sending = screen(Apps.line(this, typer));',
         'sending = screen(Browser.on ? Browser.line() : Apps.line(this, typer));')
patch(S, '  void web(String q) {\n    String u = q.replace(". ", ".");\n',
         '''  void web(String q) {
    String u = q.replace(". ", ".");
    if (u.contains(".") && !u.contains(" ")) { Browser.history.clear(); Browser.open(this, "https://" + u); return; }
''')
