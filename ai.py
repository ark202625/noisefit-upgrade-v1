J = 'mywatch/app/src/main/java/my/watch/'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

patch('mywatch/app/src/main/AndroidManifest.xml', '  <application ', '''  <uses-permission android:name="android.permission.INTERNET"/>
  <application ''')

W = J + 'WatchService.java'
patch(W, 'termux(home + "ai.sh", t.substring(1).trim());', 'ask(t.substring(1).trim());')
patch(W, '  void termux(String... args) {', '''  void ask(String q) {
    String key = getSharedPreferences("ai", MODE_PRIVATE).getString("key", "");
    if (key.isEmpty()) { notifyWatch("AI", "Save your key in the app first"); return; }
    new Thread(() -> {
      String out;
      try {
        java.net.HttpURLConnection c = (java.net.HttpURLConnection) new java.net.URL(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent").openConnection();
        c.setConnectTimeout(15000);
        c.setReadTimeout(30000);
        c.setRequestProperty("x-goog-api-key", key);
        c.setRequestProperty("Content-Type", "application/json");
        c.setDoOutput(true);
        String body = new org.json.JSONObject().put("contents", new org.json.JSONArray().put(new org.json.JSONObject()
            .put("parts", new org.json.JSONArray().put(new org.json.JSONObject().put("text", "Answer in under 100 characters: " + q))))).toString();
        c.getOutputStream().write(body.getBytes("UTF-8"));
        if (c.getResponseCode() != 200) out = "Error " + c.getResponseCode();
        else {
          java.util.Scanner s = new java.util.Scanner(c.getInputStream(), "UTF-8").useDelimiter("\\\\A");
          out = new org.json.JSONObject(s.next()).getJSONArray("candidates").getJSONObject(0)
              .getJSONObject("content").getJSONArray("parts").getJSONObject(0).getString("text").trim();
        }
      } catch (Exception e) { out = "No answer. Check internet."; }
      String answer = out;
      h.post(() -> { if (live != null) live.notifyWatch("AI", answer); });
    }).start();
  }

  void termux(String... args) {''')

patch(J + 'MainActivity.java', '    log = new TextView(this);', '''    EditText key = new EditText(this);
    key.setHint("Paste Gemini API key");
    key.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
    l.addView(key);
    button(l, "Save AI key", () -> {
      getSharedPreferences("ai", MODE_PRIVATE).edit().putString("key", key.getText().toString().trim()).apply();
      key.setText("");
      show("Key saved");
    });
    log = new TextView(this);''')
print('AI added')
