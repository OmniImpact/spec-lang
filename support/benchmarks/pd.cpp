// Polymorphic virtual dispatch benchmark — C++ (virtual methods).
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <vector>

struct Shape {
    virtual ~Shape() = default;
    virtual double area() const = 0;
    virtual double perimeter() const = 0;
};
struct Circle : Shape {
    double r;
    explicit Circle(double r) : r(r) {}
    double area() const override { return 3.141592653589793 * r * r; }
    double perimeter() const override { return 6.283185307179586 * r; }
};
struct Rect : Shape {
    double w, h;
    Rect(double w, double h) : w(w), h(h) {}
    double area() const override { return w * h; }
    double perimeter() const override { return 2.0 * (w + h); }
};
struct Triangle : Shape {
    double b, h;
    Triangle(double b, double h) : b(b), h(h) {}
    double area() const override { return 0.5 * b * h; }
    double perimeter() const override { return b + h + (b * b + h * h); }
};
struct Ellipse : Shape {
    double a, b;
    Ellipse(double a, double b) : a(a), b(b) {}
    double area() const override { return 3.141592653589793 * a * b; }
    double perimeter() const override { return 3.141592653589793 * (a + b); }
};

int main(int argc, char** argv) {
    long long rounds = argc > 1 ? std::atoll(argv[1]) : 20000LL;
    if (rounds < 1) rounds = 1;
    const int count = 4096;
    std::vector<std::unique_ptr<Shape>> shapes;
    shapes.reserve(count);
    for (int i = 0; i < count; i++) {
        double a = (double)((i % 97) + 1), b = (double)((i % 53) + 1);
        switch (i & 3) {
            case 0: shapes.push_back(std::make_unique<Circle>(a)); break;
            case 1: shapes.push_back(std::make_unique<Rect>(a, b)); break;
            case 2: shapes.push_back(std::make_unique<Triangle>(a, b)); break;
            default: shapes.push_back(std::make_unique<Ellipse>(a, b)); break;
        }
    }
    auto t0 = std::chrono::steady_clock::now();
    double sum = 0.0;
    for (long long r = 0; r < rounds; r++) {
        for (int j = 0; j < count; j++) {
            sum += shapes[j]->area() + shapes[j]->perimeter();
        }
    }
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    if (ms < 1.0) ms = 1.0;
    long long calls = rounds * count * 2LL;
    std::printf("checksum=%.2f calls=%lld ms=%.0f rate=%.4e\n", sum, calls, ms, (double)calls / (ms / 1000.0));
    return 0;
}
