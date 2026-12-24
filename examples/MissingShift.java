import java.util.Scanner;

/** Holds the stock while it is above its 20-day average. Uses today's close too early. */
public class MissingShift {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        in.nextLine(); // date,open,high,low,close,volume
        double[] last20 = new double[20];
        double sum = 0;
        StringBuilder out = new StringBuilder();
        for (int day = 0; in.hasNextLine(); day++) {
            double close = Double.parseDouble(in.nextLine().split(",")[4]);
            sum += close - last20[day % 20];
            last20[day % 20] = close;
            boolean above = day >= 19 && close > sum / 20;
            out.append(above ? 1 : 0).append('\n');
        }
        System.out.print(out);
    }
}
