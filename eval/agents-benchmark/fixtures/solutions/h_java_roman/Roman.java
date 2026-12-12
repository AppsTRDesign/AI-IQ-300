public class Roman {
    private static final int[] V = {1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1};
    private static final String[] R = {"M", "CM", "D", "CD", "C", "XC", "L", "XL", "X", "IX", "V", "IV", "I"};

    static String toRoman(int n) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < V.length; i++) {
            while (n >= V[i]) {
                sb.append(R[i]);
                n -= V[i];
            }
        }
        return sb.toString();
    }

    public static void main(String[] args) {
        if (args.length != 1) {
            System.err.println("usage: java Roman.java <number|numeral>");
            System.exit(2);
        }
        String in = args[0].trim();
        if (in.matches("-?\\d+")) {
            long n = Long.parseLong(in);
            if (n < 1 || n > 3999) {
                System.err.println("out of range: " + in);
                System.exit(1);
            }
            System.out.println(toRoman((int) n));
            return;
        }
        String up = in.toUpperCase(java.util.Locale.ROOT);
        if (up.matches("[MDCLXVI]+")) {
            for (int n = 1; n <= 3999; n++) {
                if (toRoman(n).equals(up)) {
                    System.out.println(n);
                    return;
                }
            }
        }
        System.err.println("not a valid Roman numeral: " + in);
        System.exit(1);
    }
}
