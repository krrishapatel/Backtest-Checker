// Holds the stock while yesterday's close was above its 20-day average.
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

int main() {
    std::string line, cell;
    std::getline(std::cin, line);  // date,open,high,low,close,volume
    std::vector<double> close;
    double sum = 0;
    bool above = false;  // what we knew at the end of yesterday
    while (std::getline(std::cin, line)) {
        std::cout << (above ? 1 : 0) << '\n';
        std::istringstream row(line);
        for (int i = 0; i < 5; i++) std::getline(row, cell, ',');
        close.push_back(std::stod(cell));
        std::size_t n = close.size();
        sum += close.back() - (n > 20 ? close[n - 21] : 0);
        above = n >= 20 && close.back() > sum / 20;
    }
}
