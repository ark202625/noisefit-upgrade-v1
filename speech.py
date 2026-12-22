J = 'mywatch/app/src/main/java/my/watch/'
W, T, A = [J + n + '.java' for n in ('WatchService', 'Typer', 'Apps')]

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

# ---- voice through the watch as a Bluetooth call device, with a volume setting
patch('mywatch/app/src/main/AndroidManifest.xml', '  <uses-permission android:name="android.permission.BLUETOOTH_CONNECT"/>\n',
      '  <uses-permission android:name="android.permission.BLUETOOTH_CONNECT"/>\n  <uses-permission android:name="android.permission.MODIFY_AUDIO_SETTINGS"/>\n')
s = open(W).read()
if 'setCommunicationDevice' not in s:
    a = s.index('  void speak(String s, boolean force) {')
    b = s.index('  void termux(String... args) {')
    s = s[:a] + r'''  void speak(String s, boolean force) {
    android.content.SharedPreferences p = getSharedPreferences("apps", 0);
    if (!force && !p.getBoolean("speak", false)) return;
    android.media.AudioManager am = getSystemService(android.media.AudioManager.class);
    android.media.AudioDeviceInfo watch = null;
    java.util.List<android.media.AudioDeviceInfo> ds = Build.VERSION.SDK_INT >= 31 ? am.getAvailableCommunicationDevices()
        : java.util.Arrays.asList(am.getDevices(android.media.AudioManager.GET_DEVICES_OUTPUTS));
    for (android.media.AudioDeviceInfo d : ds) if (d.getType() == android.media.AudioDeviceInfo.TYPE_BLUETOOTH_SCO) watch = d;
    if (watch == null) { if (force) notifyWatch("Audio", "Watch is not a call-audio device"); return; }
    am.setMode(android.media.AudioManager.MODE_IN_COMMUNICATION);
    if (Build.VERSION.SDK_INT >= 31) am.setCommunicationDevice(watch);
    else { am.startBluetoothSco(); am.setBluetoothScoOn(true); }
    try {
      am.setStreamVolume(android.media.AudioManager.STREAM_VOICE_CALL, am.getStreamMaxVolume(android.media.AudioManager.STREAM_VOICE_CALL) * p.getInt("vol", 50) / 100, 0);
    } catch (Exception e) { }
    Runnable say = () -> {
      tts.setAudioAttributes(new android.media.AudioAttributes.Builder().setUsage(android.media.AudioAttributes.USAGE_VOICE_COMMUNICATION)
          .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SPEECH).build());
      tts.setOnUtteranceProgressListener(new android.speech.tts.UtteranceProgressListener() {
        public void onStart(String id) { }
        public void onError(String id) { h.post(() -> release()); }
        public void onDone(String id) { h.post(() -> release()); }
      });
      tts.speak(s, android.speech.tts.TextToSpeech.QUEUE_FLUSH, null, "w");
    };
    if (tts != null) say.run();
    else tts = new android.speech.tts.TextToSpeech(this, st -> say.run());
  }

  void release() {
    android.media.AudioManager am = getSystemService(android.media.AudioManager.class);
    if (Build.VERSION.SDK_INT >= 31) am.clearCommunicationDevice();
    else { am.setBluetoothScoOn(false); am.stopBluetoothSco(); }
    am.setMode(android.media.AudioManager.MODE_NORMAL);
  }

''' + s[b:]
    open(W, 'w').write(s)

patch(T, 'add("do", "Voice"); }', 'add("do", "Voice"); add("do", "Volume"); }')
patch(A, '    else if (what.equals("Voice")) {', '''    else if (what.equals("Volume")) {
      int v = prefs(c).getInt("vol", 50) % 100 + 25;
      prefs(c).edit().putInt("vol", v).apply();
      if (WatchService.live != null) WatchService.live.notifyWatch("Volume", v + "%");
    }
    else if (what.equals("Voice")) {''')

# ---- the keyboard learns the words you use most
patch(T, '  final String[] words;\n', '  String[] words, base;\n')
patch(T, '  Typer(String[] w) { words = w; }\n', '''  Typer(String[] w) { words = w; base = w; }

  void learned(org.json.JSONObject f) {
    List<String> l = new ArrayList<>();
    for (Iterator<String> k = f.keys(); k.hasNext(); ) { String w = k.next(); if (f.optInt(w) >= 2) l.add(w); }
    l.sort((a, b) -> f.optInt(b) - f.optInt(a));
    LinkedHashSet<String> all = new LinkedHashSet<>(l.subList(0, Math.min(300, l.size())));
    all.addAll(Arrays.asList(base));
    words = all.toArray(new String[0]);
  }
''')
patch(A, '      out = t.press(code);\n', '      String before = t.draft + t.after;\n      out = t.press(code);\n      learn(c, t, before, out);\n')
patch(A, '  static void load(Context c, Typer t) {', '''  // counts the last finished word; words used twice or more come first in suggestions
  static void learn(Context c, Typer t, String before, String out) {
    String now = t.draft + t.after, text = null;
    if (out != null && !out.startsWith("#do:")) text = out;
    else if (now.endsWith(" ") && !before.endsWith(" ")) text = now;
    if (text == null || t.app.equals("search")) return;
    String[] parts = text.toLowerCase().trim().split("[^a-z]+");
    String w = parts[parts.length - 1];
    if (w.length() < 2) return;
    try {
      org.json.JSONObject f = new org.json.JSONObject(prefs(c).getString("freq", "{}"));
      f.put(w, f.optInt(w) + 1);
      prefs(c).edit().putString("freq", f.toString()).apply();
      t.learned(f);
    } catch (Exception e) { }
  }

  static void load(Context c, Typer t) {''')
patch(A, '    keptDraft = p.getString("kd", "");', '    try { t.learned(new org.json.JSONObject(p.getString("freq", "{}"))); } catch (Exception e) { }\n    keptDraft = p.getString("kd", "");')
print('Speech added')
