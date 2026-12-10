# Polymorphic virtual dispatch benchmark — Ruby.
class Circle
  def initialize(r); @r = r; end
  def area; 3.141592653589793 * @r * @r; end
  def perimeter; 6.283185307179586 * @r; end
end
class Rect
  def initialize(w, h); @w = w; @h = h; end
  def area; @w * @h; end
  def perimeter; 2.0 * (@w + @h); end
end
class Triangle
  def initialize(b, h); @b = b; @h = h; end
  def area; 0.5 * @b * @h; end
  def perimeter; @b + @h + (@b * @b + @h * @h); end
end
class Ellipse
  def initialize(a, b); @a = a; @b = b; end
  def area; 3.141592653589793 * @a * @b; end
  def perimeter; 3.141592653589793 * (@a + @b); end
end

rounds = ARGV[0] ? [1, ARGV[0].to_i].max : 500
count = 4096
shapes = Array.new(count) do |i|
  a = ((i % 97) + 1).to_f
  b = ((i % 53) + 1).to_f
  case i & 3
  when 0 then Circle.new(a)
  when 1 then Rect.new(a, b)
  when 2 then Triangle.new(a, b)
  else Ellipse.new(a, b)
  end
end

t0 = Process.clock_gettime(Process::CLOCK_MONOTONIC)
sum = 0.0
rounds.times do
  shapes.each { |s| sum += s.area + s.perimeter }
end
ms = [(Process.clock_gettime(Process::CLOCK_MONOTONIC) - t0) * 1000.0, 1.0].max
calls = rounds * count * 2
printf("checksum=%.2f calls=%d ms=%.0f rate=%.4e\n", sum, calls, ms, calls / (ms / 1000.0))
