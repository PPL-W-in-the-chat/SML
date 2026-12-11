// Floating-point bindings allow division without narrowing back to int.
let a: float = 10.0;
let b: float = 2.0;

a = b;
a += b;
a -= b;
a *= b;
a /= b;

let arithmetic = a + b - a * b / a % b ^ 2;
// Compare pairs separately. Chained comparisons are not valid SML.
let equal = a == b;
let unequal = a != b;
let less = a < b;
let greater = a > b;
let atMost = a <= b;
let atLeast = a >= b;
let logic = true && false || !false;

// Parentheses and unary operators demonstrate expression precedence.
let grouped = (a + b) * 3.0;
let negative = -grouped;
let positive = +b;
let power = 2 ^ 3;

a++;
--b;

assert (equal || unequal) && !(less && greater);
print(arithmetic, logic, grouped, negative, positive, power, atMost, atLeast);
