import os
J = 'mywatch/app/src/main/java/my/watch/'
if not os.path.exists(J + 'MultiTap.java'):
    raise SystemExit('Run calls2.py first')

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

# digits dialled in one go follow the same letter rules; 1 separates two letters on one key
patch(J + 'MultiTap.java', '  String press(', '''  static String dialled(String digits) {
    MultiTap m = new MultiTap();
    String text = "";
    long now = 10000;
    char previous = 0;
    for (char k : digits.toCharArray()) {
      // with letters on, a lone 1 between two presses of one key only separates them
      if (m.letters && k == '1' && previous != '1' && previous != 0) { m.last = 0; previous = k; continue; }
      text = m.press(k, now += 100, text);
      previous = k;
    }
    return text;
  }

  String press(''')
patch(J + 'WatchService.java', '    typer.draft += digits;', '    typer.draft += MultiTap.dialled(digits);')
print('Done')
