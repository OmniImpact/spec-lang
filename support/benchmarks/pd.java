// Polymorphic virtual dispatch benchmark — Java.
class PolyDispatch {
    interface Shape { double area(); double perimeter(); }
    static final class Circle implements Shape {
        final double r; Circle(double r) { this.r = r; }
        public double area() { return 3.141592653589793 * r * r; }
        public double perimeter() { return 6.283185307179586 * r; }
    }
    static final class Rect implements Shape {
        final double w, h; Rect(double w, double h) { this.w = w; this.h = h; }
        public double area() { return w * h; }
        public double perimeter() { return 2.0 * (w + h); }
    }
    static final class Triangle implements Shape {
        final double b, h; Triangle(double b, double h) { this.b = b; this.h = h; }
        public double area() { return 0.5 * b * h; }
        public double perimeter() { return b + h + (b * b + h * h); }
    }
    static final class Ellipse implements Shape {
        final double a, b; Ellipse(double a, double b) { this.a = a; this.b = b; }
        public double area() { return 3.141592653589793 * a * b; }
        public double perimeter() { return 3.141592653589793 * (a + b); }
    }
    static double run(Shape[] shapes, long rounds) {
        double sum = 0.0;
        for (long r = 0; r < rounds; r++) {
            for (Shape s : shapes) sum += s.area() + s.perimeter();
        }
        return sum;
    }
    public static void main(String[] args) {
        long rounds = args.length > 0 ? Math.max(1L, Long.parseLong(args[0])) : 20000L;
        int count = 4096;
        Shape[] shapes = new Shape[count];
        for (int i = 0; i < count; i++) {
            double a = (i % 97) + 1, b = (i % 53) + 1;
            shapes[i] = switch (i & 3) {
                case 0 -> new Circle(a);
                case 1 -> new Rect(a, b);
                case 2 -> new Triangle(a, b);
                default -> new Ellipse(a, b);
            };
        }
        run(shapes, Math.min(rounds, 2000L)); // JIT warm-up
        long t0 = System.nanoTime();
        double sum = run(shapes, rounds);
        double ms = Math.max(1.0, (System.nanoTime() - t0) / 1e6);
        long calls = rounds * count * 2L;
        System.out.printf("checksum=%.2f calls=%d ms=%.0f rate=%.4e%n", sum, calls, ms, calls / (ms / 1000.0));
    }
}
