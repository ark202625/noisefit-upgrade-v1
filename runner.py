J = 'mywatch/app/src/main/java/my/watch/'
A = J + 'Apps.java'

def patch(f, old, new):
    s = open(f).read()
    if new in s: return
    assert old in s, 'Not found in %s: %s' % (f, old)
    open(f, 'w').write(s.replace(old, new, 1))

open(J + 'Run.java', 'w').write(r'''package my.watch;
import android.content.*;
import java.util.Random;

// side-scrolling jumper on one line: . ground, o coin, ^ spike, E enemy, F flag
class Run {
  static String map, msg = "";
  static int level, pos, lives, coins;

  static SharedPreferences prefs(Context c) { return c.getSharedPreferences("run", 0); }

  static void build() {
    Random r = new Random(level * 7919L);
    StringBuilder b = new StringBuilder("...");
    while (b.length() < 30 + level * 5) {
      int k = r.nextInt(10);
      if (k < 3) b.append(k == 0 ? "^.." : "E..");  // hazards always have safe ground after them
      else b.append(k < 5 ? 'o' : '.');
    }
    map = b.append("..F").toString();
  }

  static void open(Context c) {
    SharedPreferences p = prefs(c);
    level = p.getInt("level", 1);
    pos = p.getInt("pos", 0);
    lives = p.getInt("lives", 3);
    coins = p.getInt("coins", 0);
    build();
    String taken = p.getString("map", map);
    if (taken.length() == map.length()) map = taken;
    msg = "";
  }

  static void take(int i) {
    if (map.charAt(i) == 'o') { coins++; map = map.substring(0, i) + "." + map.substring(i + 1); }
  }

  // next = step, previous = step back, play = jump two tiles
  static void press(Context c, int code) {
    boolean jump = code == 1 || code == 2;
    msg = "";
    int to = jump ? pos + 2 : code == 4 ? pos + 1 : pos - 1;
    to = Math.max(0, Math.min(map.length() - 1, to));
    if (jump) take(Math.min(pos + 1, map.length() - 1));
    char at = map.charAt(to);
    if (at == '^' || (at == 'E' && !jump)) {
      msg = "OUCH ";
      if (--lives == 0) { msg = "GAME OVER "; level = 1; coins = 0; lives = 3; pos = 0; build(); }
    } else {
      pos = to;
      if (at == 'E') { coins += 2; map = map.substring(0, to) + "." + map.substring(to + 1); msg = "STOMP "; }
      take(to);
      if (at == 'F') { level++; pos = 0; build(); msg = "CLEAR! "; }
    }
    prefs(c).edit().putInt("level", level).putInt("pos", pos).putInt("lives", lives).putInt("coins", coins).putString("map", map).apply();
  }

  static String line() {
    String s = msg + "L" + level + " x" + lives + " $" + coins + " @" + map.substring(Math.min(pos + 1, map.length()));
    return s.substring(0, Math.min(26, s.length()));
  }
}
''')

patch(A, 'else if (what.equals("Game")) { state = "game"; playing = false; }', 'else if (what.equals("Game")) { state = "library"; sel = 0; }')
patch(A, '    if (state.equals("game")) game(t, code);\n', '''    if (state.equals("library")) {
      if (code == 3 || code == 4) sel = 1 - sel;
      else if (!ok) state = "type";
      else if (sel == 0) { state = "game"; playing = false; }
      else { state = "run"; Run.open(c); }
    } else if (state.equals("run")) {
      if (code == 5 || code == 6) state = "type"; else Run.press(c, code);
    } else if (state.equals("game")) game(t, code);
''')
patch(A, '    String s;\n    if (state.equals("game"))', '''    String s;
    if (state.equals("library")) s = "< " + (sel == 0 ? "Blackjack" : "Runner") + " > play=open";
    else if (state.equals("run")) s = Run.line();
    else if (state.equals("game"))''')
patch(J + 'DebugActivity.java', '"game\\n ├ play: deal', '"runner\\n ├ next: step, previous: back\\n ├ play: jump 2\\n └ +/- : leave\\nblackjack\\n ├ play: deal')
print('Runner added')
