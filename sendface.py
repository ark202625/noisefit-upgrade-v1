# Run after face.py. Pick a picture -> it goes to the watch. The base face is asked for once.
J = 'mywatch/app/src/main/java/my/watch/'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

A = J + 'FaceActivity.java'
patch(A, '    if (b == null) { MainActivity.show("1. Pick the base face (face-140.bin)"); pick(1, "*/*"); }\n',
'''    if (b != null) return;
    if (WatchService.live == null) { MainActivity.show("Start the app first"); finish(); }
    else if (saved().exists()) pick(2, "image/*");
    else { MainActivity.show("First time only: pick face-140.bin"); pick(1, "*/*"); }
''')
patch(A, '  void pick(int step, String type) {', '''  File saved() { return new File(getFilesDir(), "base.bin"); }

  void pick(int step, String type) {''')
patch(A, '        base = read(data);\n', '''        base = read(data);
        FaceBuilder.build(base, new int[240 * 280]); // fails here if it is the wrong file
        try (OutputStream o = new FileOutputStream(saved())) { o.write(base); }
''')
s = open(A).read()
if 'sendFace' not in s:
    a = s.index('        result = FaceBuilder.build(base, px);')
    b = s.index('    } catch (Exception e) {\n      MainActivity.show("Failed: "')
    s = s[:a] + '''        try (InputStream f = new FileInputStream(saved())) { base = all(f); }
        result = FaceBuilder.build(base, px);
        if (WatchService.live != null) WatchService.live.sendFace(result, 140);
        else MainActivity.show("Start the app first");
        finish();
      }
''' + s[b:]
    a = s.index('  byte[] read(Intent data)')
    s = s[:a] + '''  byte[] read(Intent data) throws IOException {
    try (InputStream in = getContentResolver().openInputStream(data.getData())) { return all(in); }
  }

  static byte[] all(InputStream in) throws IOException {
    ByteArrayOutputStream o = new ByteArrayOutputStream();
    byte[] buf = new byte[8192];
    for (int n; (n = in.read(buf)) > 0; ) o.write(buf, 0, n);
    return o.toByteArray();
  }
}
'''
    open(A, 'w').write(s)
patch(J + 'TestsActivity.java', '"Make picture face"', '"Send picture to watch"')
# a call-audio (SCO) device is Bluetooth even when Android gives it the phone's name
patch(J + 'WatchService.java', ' && !String.valueOf(d.getProductName()).equalsIgnoreCase(Build.MODEL)) watch = d;', ') watch = d;')
print('send picture added')
