package my.watch;

class MultiTap {
  static final String[] KEYS = {" ", ".,?!'@/_$1", "abc2", "def3", "ghi4", "jkl5", "mno6", "pqrs7", "tuv8", "wxyz9"};
  boolean letters;
  private char last;
  private int taps, zeros;
  private long when;
  private String beforeZeros = "";

  static String dialled(String digits) {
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

  String press(char k, long now, String text) {
    boolean quick = now - when < 1500;
    when = now;
    if (k == '0') {
      if (zeros == 0 || !quick) { zeros = 0; beforeZeros = text; }
      if (++zeros == 3) { zeros = 0; letters = !letters; last = 0; return beforeZeros; }
    } else zeros = 0;
    if (k == '*') { last = 0; return text.isEmpty() ? text : text.substring(0, text.length() - 1); }
    if (k == '#') { last = 0; return text + " "; }
    if (k < '0' || k > '9') return text;
    if (!letters) return text + k;
    String group = KEYS[k - '0'];
    if (k != '0' && k == last && quick && !text.isEmpty()) {
      taps = (taps + 1) % group.length();
      return text.substring(0, text.length() - 1) + group.charAt(taps);
    }
    last = k; taps = 0;
    return text + group.charAt(0);
  }
}
