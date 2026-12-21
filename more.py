J = 'mywatch/app/src/main/java/my/watch/'
W, L, U, T = [J + n + '.java' for n in ('WatchService', 'Listener', 'MainActivity', 'Typer')]

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

# long text in numbered parts
patch(W, '    while (s.getBytes().length > max)', '    if (s.length() > max) s = s.substring(0, max);\n    while (s.getBytes().length > max)')
patch(W, '''  void notifyWatch(String from, String text) {
    from = cut(from, 24);
    text = cut(text, 120);
''', r'''  void notifyWatch(String from, String text) {
    from = cut(from, 18);
    java.util.List<String> parts = new java.util.ArrayList<>();
    text = text.trim();
    while (parts.size() < 8 && !text.isEmpty()) {
      String p = cut(text, 150);
      int sp = p.lastIndexOf(' ');
      if (p.length() < text.length() && sp > p.length() / 2) p = p.substring(0, sp);
      if (p.isEmpty()) break;
      parts.add(p);
      text = text.substring(p.length()).trim();
    }
    for (int n = 0; n < parts.size(); n++) {
      String title = parts.size() > 1 ? from + " " + (n + 1) + "/" + parts.size() : from, part = parts.get(n);
      h.postDelayed(() -> sendOne(title, part), n * 4000L);
    }
  }

  void sendOne(String from, String text) {
''')
patch(W, 'Answer in under 100 characters: ', 'Answer in under 500 characters: ')

# saved names, and "/" for the web
patch(W, 'else if (t.startsWith("?")) ask(', 'else if (t.startsWith("/")) web(t.substring(1).trim());\n    else if (t.startsWith("?")) ask(')
patch(W, '    else try {\n      Bundle b', '    else if (target.action == null && !findLive()) handOff(t);\n    else try {\n      Bundle b')
patch(W, '  void termux(String... args) {', r'''  boolean findLive() {
    for (Listener.Target x : Listener.chats.values())
      if (x.action != null && x.app.equals(target.app) && x.name.equalsIgnoreCase(target.name)) { target = x; return true; }
    return false;
  }

  void handOff(String text) {
    boolean ig = target.app.equals("com.instagram.android");
    if (ig) getSystemService(android.content.ClipboardManager.class).setPrimaryClip(android.content.ClipData.newPlainText("msg", text));
    tap(ig ? "Tap, then paste to " + target.name : "Tap to send to " + target.name,
        ig ? "https://ig.me/m/" + target.id : "https://wa.me/" + target.id + "?text=" + android.net.Uri.encode(text));
    notifyWatch("Unlock phone", "Tap the notification to finish");
  }

  void tap(String title, String url) {
    NotificationManager nm = getSystemService(NotificationManager.class);
    nm.createNotificationChannel(new NotificationChannel("t", "Tap to finish", NotificationManager.IMPORTANCE_HIGH));
    PendingIntent open = PendingIntent.getActivity(this, ++job, new Intent(Intent.ACTION_VIEW, android.net.Uri.parse(url)), PendingIntent.FLAG_IMMUTABLE);
    nm.notify(100 + job, new Notification.Builder(this, "t").setSmallIcon(android.R.drawable.ic_menu_send)
        .setContentTitle(title).setContentIntent(open).setAutoCancel(true).build());
  }

  void web(String q) {
    String u = q.replace(". ", ".");
    if (u.isEmpty()) return;
    if (u.contains(" ") || !u.contains(".")) {
      tap("Search: " + q, "https://www.google.com/search?q=" + android.net.Uri.encode(q));
      notifyWatch("Browser", "Tap the phone notification");
      return;
    }
    new Thread(() -> {
      String out;
      try {
        java.net.HttpURLConnection c = (java.net.HttpURLConnection) new java.net.URL("https://" + u).openConnection();
        c.setConnectTimeout(15000);
        c.setReadTimeout(20000);
        java.io.Reader in = new java.io.InputStreamReader(c.getInputStream(), "UTF-8");
        StringBuilder page = new StringBuilder();
        char[] buf = new char[4096];
        for (int n; page.length() < 200000 && (n = in.read(buf)) > 0; ) page.append(buf, 0, n);
        in.close();
        String body = page.toString().replaceAll("(?is)<(script|style|head)\\b.*?</\\1>", " ");
        out = android.text.Html.fromHtml(body, 0).toString().replaceAll("[\\s\\xA0\\uFFFC]+", " ").trim();
        if (out.isEmpty()) out = "No readable text";
      } catch (Exception e) { out = "Could not open page"; }
      String text = out;
      h.post(() -> { if (live != null) live.notifyWatch(u, text); });
    }).start();
  }

  void termux(String... args) {''')
patch(W, '    scan();\n    return START_STICKY;', '    Listener.load(this);\n    scan();\n    return START_STICKY;')

patch(L, 'String name, app; Notification.Action action;', 'String name, app, id; Notification.Action action;')
patch(L, '  public void onNotificationPosted', '''  // saved lines look like: wa, mom, 919876543210  or  ig, rahul, rahul_99
  static void load(android.content.Context c) {
    chats.values().removeIf(x -> x.action == null);
    for (String line : c.getSharedPreferences("contacts", 0).getString("list", "").split("\\\\n")) {
      String[] p = line.split(",");
      if (p.length != 3) continue;
      boolean ig = p[0].trim().equalsIgnoreCase("ig");
      Target t = new Target();
      t.app = ig ? "com.instagram.android" : "com.whatsapp";
      t.name = p[1].trim();
      t.id = ig ? p[2].trim() : p[2].replaceAll("[^0-9]", "");
      chats.putIfAbsent(ig ? t.name + " (IG)" : t.name, t);
    }
  }

  public void onNotificationPosted''')
patch(T, 'while (items.size() > 10) items.remove(10);', 'while (items.size() > 20) items.remove(20);')

patch(U, '    log = new TextView(this);', '''    EditText people = new EditText(this);
    people.setHint("wa, mom, 919876543210");
    people.setMinLines(3);
    people.setText(getSharedPreferences("contacts", 0).getString("list", ""));
    l.addView(people);
    button(l, "Save names", () -> {
      getSharedPreferences("contacts", 0).edit().putString("list", people.getText().toString()).apply();
      Listener.load(this);
      show("Names saved");
    });
    log = new TextView(this);''')
# let the screen scroll now that it has more on it
patch(U, '    setContentView(l);', '    ScrollView sv = new ScrollView(this);\n    sv.addView(l);\n    setContentView(sv);')
print('More added')
