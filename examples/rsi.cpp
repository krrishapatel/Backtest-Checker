// Buys when the 14-day RSI drops below 30 and sells when it rises above 70.
#include <algorithm>
#include <iostream>
#include <sstream>
#include <string>

// RSI measures how much of the recent movement was upward, from 0 to 100.
class Rsi {
public:
    explicit Rsi(int days) : days_(days) {}

    void add(double close) {
        if (seen_ > 0) {
            double gain = std::max(close - last_, 0.0);
            double loss = std::max(last_ - close, 0.0);
            // A plain average for the first `days_` moves, then a smoothed one.
            int weight = std::min(seen_, days_);
            gain_ += (gain - gain_) / weight;
            loss_ += (loss - loss_) / weight;
        }
        last_ = close;
        seen_++;
    }

    bool ready() const { return seen_ > days_; }

    double value() const {
        double total = gain_ + loss_;
        return total == 0 ? 50 : 100 * gain_ / total;
    }

private:
    int days_;
    int seen_ = 0;
    double last_ = 0, gain_ = 0, loss_ = 0;
};

int main() {
    std::string line, cell;
    std::getline(std::cin, line);  // date,open,high,low,close,volume
    Rsi rsi(14);
    bool holding = false;
    while (std::getline(std::cin, line)) {
        // Choose today's position first, while the RSI still ends at yesterday.
        if (rsi.ready() && rsi.value() < 30) holding = true;
        if (rsi.ready() && rsi.value() > 70) holding = false;
        std::cout << (holding ? 1 : 0) << '\n';

        std::istringstream row(line);
        for (int i = 0; i < 5; i++) std::getline(row, cell, ',');
        rsi.add(std::stod(cell));
    }
}
