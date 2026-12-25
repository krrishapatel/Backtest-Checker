import java.util.ArrayList;
import java.util.List;
import java.util.Scanner;

/** Holds the stock while its 10-day average is above its 50-day average. */
public class Crossover {
    static final int FAST = 10;
    static final int SLOW = 50;

    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        in.nextLine(); // date,open,high,low,close,volume
        List<Double> closes = new ArrayList<>();
        StringBuilder out = new StringBuilder();
        while (in.hasNextLine()) {
            String row = in.nextLine();
            // Choose today's position first, while the list still ends at yesterday.
            boolean hold = closes.size() >= SLOW && average(closes, FAST) > average(closes, SLOW);
            out.append(hold ? 1 : 0).append('\n');
            closes.add(Double.parseDouble(row.split(",")[4]));
        }
        System.out.print(out);
    }

    /** Average of the last few closes. */
    static double average(List<Double> closes, int days) {
        double sum = 0;
        for (int i = closes.size() - days; i < closes.size(); i++) {
            sum += closes.get(i);
        }
        return sum / days;
    }
}
