Principles of Programming Languages

Programming Language Proposal

COSC-303

# Standard Measurement Language (SML): A Unit-Safe Programming Language for Physical Quantities

Submitted by:

Laman, Allen Marcel F.  
Mallan, Randyl John Kenneth S.  
Pascual, Gerry C.  
Pauso, Lorenzo Cobey  
Plotado, Jan Haji E.

Yukawa, Rei Emerson O.

BSCS 3-4

## Introduction

Standard Measurement Language (SML) is a small, statically checked procedural programming language for calculations involving physical measurements. It is intended primarily for programmers performing introductory structural-engineering and scientific calculations, where confusing units can make a valid formula produce a meaningless result. Numerical values may include physical units, such as `100m` and `9.58s`, while values such as `0.5` remain valid dimensionless numbers.

This project implements lexical and syntax analysis for SML. Static unit and type checking, conversion evaluation, and program execution are proposed language features outside the implementation scope. Examples marked invalid because of unit or type rules describe semantic errors; detecting those errors is outside this project’s scope.

SML checks whether the units used in an expression are compatible. An addition such as `10km + 5s` is invalid because length and time are different dimensions. Multiplication, division, and integer powers automatically derive the dimension of their result. Thus, dividing a distance by a time produces a speed, while multiplying mass by acceleration produces force.

```sml
let distance = 100m;
let time = 9.58s;
let speed = distance / time;

let mass = 50kg;
let acceleration = 9.8[m/s^2];
let force = mass * acceleration;
```

Conversions between compatible units are never implicit. The programmer must use the `as` operator to state the intended representation:

```sml
let total = 5km + (3000m as km);
```

SML supports primitive, dimensional, and exact-unit annotations, as well as local initializer inference. Its familiar syntax uses semicolons, brace-delimited blocks, and deliberately bounded unit expressions.

The physical model supports the base dimensions Length, Mass, and Time, together with the named derived dimension Force. Its initial physical units include `m`, `cm`, `mm`, `km`, `mi`, `ft`, `in`, `kg`, `s`, `min`, `N`, and `kN`. Volume remains a derived dimension written with an exact compound-unit annotation such as `[m^3]` rather than a separate named dimension. Currency, affine temperature, user-defined units, and automatic code generation are outside the scope of this version.

### Inspiration for the Language

The inspiration is a real failure. In 1999, NASA lost the Mars Climate Orbiter, a mission of roughly 125 million USD, because one team's software produced thruster impulse data in imperial units (pound-force seconds) while another team's software expected metric units (Newton seconds). The producing software reported thruster impulse in pound-force seconds despite an interface specification requiring newton-seconds. The navigation software interpreted these values as newton-seconds, and the mismatch escaped development and verification checks. SML addresses this class of error when quantities retain correct unit annotations across interfaces. It cannot detect a measurement that has been incorrectly labeled with the expected unit.

General-purpose languages usually represent measurements as ordinary integers or floating-point values. Units remain in comments, names such as `distance_km`, or the programmer’s memory. Such languages can detect division by zero, but ordinarily cannot recognize incompatible measurements or unit conventions.

SML uses familiar C-like elements, including braces, semicolons, expressions, declarations, and procedural control flow. Its distinguishing feature is that units participate directly in quantities, expressions, declarations, and conversions.

### Target Users

- **Students in physics and engineering courses** who write programs for lab computations. A unit mistake that would cost marks on paper is caught by the compiler instead.

- **Engineers prototyping calculations** (construction, physics) who want a safety net before moving to a larger language.

SML is not meant for building large software systems. Like a calculator that refuses to give nonsense answers, it is a focused tool for computations where units matter.

### The New Principle

SML’s uniqueness principle is *Meaning Before Math*: a numerical operation is accepted only when the meanings represented by its operands are compatible. The principle is expressed through five connected design rules:

| Design Feature | What it does | Why it is an improvement |
| --- | --- | --- |
| **Units in quantity syntax** | Units are written directly with values, as in `100m` and `9.8[m/s^2]`. | Measurement meaning is recorded in the program instead of only in comments or variable names |
| **Automatic, bounded unit algebra** | SML derives result dimensions from operations: `m / s` produces `m/s`, while `m * m` produces `m^2`. | Derived units are computed automatically from expressions, while explicit compound-unit annotations remain bounded and checkable. |
| **No Silent Conversion rule** | Two values of the same dimension but different units (`km` and `mi`) cannot be added or compared until one is converted with as. | Addresses the same class of unit-interface mistake like the Mars Orbiter |
| **Unit contracts on functions** | Function signatures state their dimensions (`fn speed(distance: Length, time: Time): [m/s]`). The compiler checks both the arguments and the returned value. | Mismatches are found at the boundary between teams or modules, which is where the Orbiter failed. |
| **Unit-aware output** | `print` writes the unit together with the number (`10.44 m/s`). | Results are self-explaining, so a wrong unit is visible on screen. |

SML is designed to accept an operation only when its operands satisfy the operation’s type, dimension, and unit-representation rules. It rejects incompatible operations during static checking, before they can produce plausible-looking numerical results.

## Syntactic Elements of Language

### Character Set

```text
Cap = { A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z }
```

```text
Sm = { a, b, c, d, e, f, g, h, i, j, k, l, m, n, o, p, q, r, s, t, u, v, w, x, y, z }
```

```text
Alpha = { Cap, Sm }
```

```text
Digits = { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 }
```

```text
Symbols = { ., +, -, *, /, %, ^, <, >, =, !, &, |, (, ), {, }, [, ], ;, :, ,, ", _ }
```

```text
Whitespace = { <space>, <horizontal-tab>, <carriage-return>, <line-feed> }
```

```text
Character = { Alpha, Digits, Symbols, Whitespace }
```

**Machine for Character Set:**

![State machine for the character set: q0 to accepting q1 on Cap, Sm, Digits, Symbols or Whitespace](ppl-with-diagrams-v1.6-assets/image1.png)

### Identifiers

```text
Identifier = Alpha (Alpha | Digits | _)*
```

**Rules:**

- An identifier must begin with an uppercase or lowercase ASCII letter.

- Later characters may be ASCII letters, digits, or underscores.

- An identifier cannot begin with an underscore or digit.

- Consecutive and trailing underscores are allowed.

- Identifiers are case-sensitive. For example, speed, Speed, and SPEED are different names.

- Keywords, reserved words, primitive types, named dimensions, and noise words cannot be used as identifiers.

- A registered unit symbol, such as `m`, `ft`, `in`, `mi`, `s`, or `min`, cannot be redeclared as a value identifier.

**Machine for Identifier:**

![State machine for identifiers: Alpha from q0 to accepting q1, which loops on Alpha, Digits and underscore](ppl-with-diagrams-v1.6-assets/image2.png)

Regular Expression: `[A-Za-z][A-Za-z0-9_]*`

### Literals

A literal is a source form that directly represents a value. SML supports numeric, string, Boolean, and quantity literals. A leading + or - is an expression operator and is not part of a literal.

#### 3.1.   Numeric Literals

Numeric literals contain decimal digits and may include one decimal point. An integer part is either the single digit 0 or a nonzero digit followed by zero or more digits. Therefore, leading zeros are not permitted. SML also does not support leading-dot forms, trailing-dot forms, exponent notation, digit separators, or alternate number bases.

```text
NonZeroDigit  = { 1, 2, 3, 4, 5, 6, 7, 8, 9 }
```

```text
Dot = { . }
```

```text
IntegerLiteral = 0 | NonZeroDigit Digits*
```

```text
DecimalLiteral = IntegerLiteral Dot Digits Digits*
```

```text
NumberLiteral = IntegerLiteral | DecimalLiteral
```

**Machine for Numeric Literals:**

![State machine for numeric literals: 0 or 1-9 followed by digits, then an optional decimal point and one or more digits](ppl-with-diagrams-v1.6-assets/image3.png)

Regular Expression: `(0|[1-9][0-9]*)(\.[0-9]+)?`

#### 3.2.   String and Boolean Literals

A string literal is enclosed in double quotation marks. It may contain canonical SML characters other than a double quotation mark, carriage return, or line feed. Empty strings are allowed. Escape sequences, embedded double quotation marks, and multiline strings are not supported in the current proposal.

```text
DoubleQuote = { " }
```

```text
StringCharacter = Character − { ", <carriage-return>, <line-feed> }
```

```text
StringLiteral = DoubleQuote StringCharacter* DoubleQuote
```

**Machine for String Literals:**

![State machine for string literals: opening double quote, any string characters, closing double quote](ppl-with-diagrams-v1.6-assets/image4.png)

Boolean literals have exactly two case-sensitive spellings:

```text
BooleanLiteral = { true, false }
```

#### 3.3.   Quantity Literals

A quantity literal attaches a numeric magnitude to unit syntax. A simple quantity uses one unit symbol, while a compound quantity encloses a unit expression in square brackets.

```text
QuantityLiteral = SimpleQuantityLiteral | CompoundQuantityLiteral
```

```text
SimpleQuantityLiteral = NumberLiteral UnitSymbol
```

```text
CompoundQuantityLiteral = NumberLiteral "[" UnitExpression "]"
```

```text
UnitSymbol = Identifier
```

Compound quantities are written with square brackets like `9.8[m/s^2].`

**Machine for Quantity Literals:**

![State machine for quantity literals: a number followed by a unit symbol, or by a bracketed unit expression](ppl-with-diagrams-v1.6-assets/image5.png)

Unit symbols share the lexical form of identifiers. The lexer does not decide whether an identifier is a registered unit; unit resolution occurs after parsing. The complete grammar and hard limits for UnitExpression are presented later under **Expressions**.

#### 3.4.   Built-in Units and Conversion Relationships

These relationships define the conversions supported by SML. They do not cause automatic conversion. When compatible quantities use different unit representations, the programmer must request the conversion explicitly with `as`.

| Dimension | Symbol | Unit | Defined relationship |
| --- | --- | --- | --- |
| Length | `m` | meter | Canonical Length unit |
| Length | `cm` | centimeter | `1cm = 0.01m` |
| Length | `mm` | millimeter | `1mm = 0.001m` |
| Length | `km` | kilometer | `1km = 1000m` |
| Length | `in` | inch | `1in = 0.0254m` |
| Length | `ft` | foot | `1ft = 0.3048m` |
| Length | `mi` | mile | `1mi = 1609.344m` |
| Mass | `kg` | kilogram | Canonical Mass unit |
| Time | `s` | second | Canonical Time unit |
| Time | `min` | minute | `1min = 60s` |
| Force | `N` | newton | `1N = 1[kg*m/s^2]` |
| Force | `kN` | kilonewton | `1kN = 1000N` |

For example:

```sml
let distance = 1km as m;  // 1000m
let force = 2kN as N;     // 2000N
```

Every unit symbol is recognized as one complete, case-sensitive spelling. For example, `km` is one unit symbol rather than `k` multiplied by `m`.

### Operation Symbols

```text
AssignmentOperator = "=" | "+=" | "-=" | "*=" | "/="
```

```text
ArithmeticOperator = "+" | "-" | "*" | "/" | "%" | "^"
```

```text
UnaryOperator = "!" | "+" | "-"
```

```text
LogicalOperator = "!" | "&&" | "||"
```

```text
RelationalOperator = "==" | "!=" | "<=" | ">=" | "<" | ">"
```

```text
UpdateOperator = "++" | "--"
```

#### 4.1.   Assignment Operators

| Operator | Example | Description |
| --- | --- | --- |
| `=` | `length = 5m` | Stores the right-hand value in the named variable. |
| `+=` | `length += 1m` | Adds a value with the same exact unit representation and stores the result. |
| `-=` | `length -= 1m` | Subtracts a value with the same exact unit representation and stores the result. |
| `*=` | `length *= 2` | Multiplies by a dimensionless value and stores the result. |
| `/=` | `length /= 2` | Divides by a dimensionless value and stores the result. |

Regular Expression: `(\+=|-=|\*=|/=|=)`

#### 4.2.   Arithmetic Operators

| Operator | Example | Description |
| --- | --- | --- |
| + | `5m + 2m` | Adds operands with the same exact unit representation. |
| - | `5m - 2m` | Subtracts operands with the same exact unit representation. |
| \* | `3m * 2m` | Multiplies magnitudes and derives the product unit. |
| / | `100m / 9.5s` | Divides magnitudes and derives the quotient unit. |
| % | `5m % 2m` | Produces the remainder for operands with the same exact unit representation. |
| ^ | `3m ^ 2` | Raises a value and its unit to a power. |

The exponent of `^` must be dimensionless. A dimensioned base requires a compile-time integer exponent, while a dimensionless base may use an integer or decimal exponent. Decimal exponents are never permitted inside a written UnitExpression.

Regular Expression: `(\+|-|\*|/|%|\^)`

#### 4.3.   Unary Operators

| Operator | Example | Description |
| --- | --- | --- |
| unary `+` | `+length` | Preserves the sign of a numeric value. |
| unary `-` | `-length` | Negates a numeric value. |
| `!` | `!valid` | Produces the logical opposite of a Boolean expression. |

Regular Expression: `(!|\+|-)`

#### 4.4.   Logical Operators

| Operator | Example | Description |
| --- | --- | --- |
| `!` | `!valid` | Produces the logical opposite of a Boolean expression. |
| `&&` | `ready && safe` | Produces true only when both operands are true. |
| `\|\|` | `ready \|\| override` | Produces true when at least one operand is true. |

Regular Expression: `(!|&&|\|\|)`

#### 4.5.   Relational Operators

| Operator | Meaning | Example |
| --- | --- | --- |
| `<` | less than | `3m < 5m` |
| `<=` | less than or equal to | `3m <= 5m` |
| `>` | greater than | `5m > 3m` |
| `>=` | greater than or equal to | `5m >= 3m` |
| `==` | equal to | `5m == 5m` |
| `!=` | not equal to | `5m != 3m` |

Both operands must have the same unit. `5m < 3s` and `5km < 3mi` are compile-time errors.

Regular Expression: `(==|!=|<=|>=|<|>)`

#### 4.6.   Update Operators

| Operator | Example | Description |
| --- | --- | --- |
| `++` | `++X` or `X++` | Adds 1 to a dimensionless numeric variable or literal. Prefix yields the updated value; postfix yields the original value. |
| `--` | `--X` or `X--` | Subtracts 1 from a dimensionless numeric variable or literal. Prefix yields the updated value; postfix yields the original value. |

For variable operands, the updated value is stored in the variable. A literal operand has no stored variable to modify. Numeric type and dimension restrictions are proposed semantic checks.

Regular Expression: `(\+\+|--)`

**Operation-Symbol Machine:**

![State machine for operation symbols, covering single and two-character operators](ppl-with-diagrams-v1.6-assets/image6.png)

### Keywords and Reserved Words

#### 5.1.   Keywords

| Keyword | Purpose |
| --- | --- |
| `import` | Begins an import declaration. |
| `let` | Declares a variable binding. |
| `const` | Declares a binding that cannot be reassigned. |
| `fn` | Begins a function declaration. |
| `return` | Returns a value from a function. |
| `if` | Begins a conditional statement. |
| `else` | Introduces the alternative branch of a conditional. |
| `for` | Begins a counted or clause-controlled loop. |
| `while` | Begins a condition-controlled loop. |
| `break` | Exits the nearest enclosing loop. |
| `continue` | Skips to the next iteration of the nearest enclosing loop. |
| `print` | Writes one or more expressions to the output. |
| `input` | Reads an input value. |
| `assert` | Requires a Boolean condition to hold. |
| `as` | Forms an explicit postfix unit conversion. |

#### 5.2.   Reserved Words

| Category | Reserved words | Purpose |
| --- | --- | --- |
| Primitive types | `int, float, bool, text` | Name the four primitive declaration types. |
| Boolean literals | `true, false` | Represent the two Boolean values. |
| Named dimensions | `Length, Mass, Time, Force` | Constrain declarations and function contracts by physical dimension. |

**Keyword and Reserved-Word Machine:**

![State machine for keywords and reserved words drawn as a compressed letter tree](ppl-with-diagrams-v1.6-assets/image7.png)

### Noise Words

| Noise word | Used with | Form without the noise word | Equivalent form with the noise word |
| --- | --- | --- | --- |
| `to` | `as` conversion | `distance as km` | `distance as to km` |
| `then` | `if` conditional | `if (condition) { ... }` | `if (condition) then { ... }` |
| `do` | `while` loop | `while (condition) { ... }` | `while (condition) do { ... }` |
| `do` | `for` loop | `for (...) { ... }` | `for (...) do { ... }` |

**Machine for Noise Words:**

![State machine for the noise words to, then and do](ppl-with-diagrams-v1.6-assets/image8.png)

### Comments

```text
Slash = { / }
```

```text
Star = { * }
```

```text
LineCharacter = Character – { <carriage-return>, <line-feed> }
```

```text
NonStar = Character – { * }
```

```text
NonStarSlash = Character – { *, / }
```

```text
SingleLineComment = Slash Slash LineCharacter*
```

```text
BlockComment = Slash Star (NonStar | Star Star* NonStarSlash)* Star Star* Slash
```

- Single-line comments are denoted by two forward-slashes `//`

- Block comments are denoted by the forward-slash and star pairs `/* */`

**Machine for single-line comments:**

![State machine for single-line comments: two slashes followed by any line characters](ppl-with-diagrams-v1.6-assets/image9.png)

**Machine for multiple-line comments:**

![State machine for block comments: slash-star, body text, then star-slash](ppl-with-diagrams-v1.6-assets/image10.png)

### Blanks

- SML recognizes spaces, horizontal tabs, carriage returns, and line feeds as whitespace.

- Whitespace separates tokens when they would otherwise run together, as in `let length`.

- Whitespace is optional around operators and delimiters. For example, `a+b` and `a + b` are equivalent.

- Whitespace cannot appear inside a multi-character operator. Thus, `+=` is one operator, while `+ =` is two separate symbols.

- A quantity's unit must be attached directly to its magnitude. Therefore, `100m` and `9.8[m/s^2]` are valid, while `100 m` and `9.8 [m/s^2]` are invalid.

- Line breaks do not terminate statements; semicolons do. Multiple statements may therefore appear on one line.

- A brace-delimited block may be written on one line or across several lines.

- Whitespace inside a string literal is part of the string and is not ignored.

### Delimiters and Brackets

```text
Delimiter = { ;, (, ), {, }, [, ], ,, : }
```

| Delimiter | Description |
| --- | --- |
| Semicolon (`;`) | Terminates a simple statement and separates clauses in a for header. It terminates statements rather than physical lines. |
| Parentheses (`(` and `)`) | group expressions and enclose conditions, function parameters, function arguments, and for headers. |
| Curly braces (`{` and `}`) | enclose function bodies and all conditional or iterative statement bodies, including a body containing only one statement. |
| Square brackets (`[` and `]`) | enclose compound units in quantity literals, exact-unit declaration annotations, and compound conversion targets. For example, `9.8[m/s^2]` and `let force: [N] = 12kN as N;` use square brackets for unit syntax. |
| Comma (`,`) | separates function parameters, function arguments, and expressions passed to print. |
| Colon (`:`) | introduces an annotation. It separates a declared name from its annotation, as in let span: Length = 5m;, and introduces a function's return annotation after its parameter list. |

**Machine for Delimiters:**

![State machine for delimiters: semicolon, comma, colon, parentheses, braces and square brackets](ppl-with-diagrams-v1.6-assets/image11.png)

### Free-and-fixed-field formats

SML uses a free-field format. Source elements are not required to begin in particular columns, and indentation does not determine program structure.

- Spaces, tabs, and line breaks may be used freely between tokens where separation is permitted.

- Statements may span multiple lines, and multiple statements may appear on one line.

- A semicolon terminates a simple statement; a physical line break does not.

- Curly braces determine the boundaries of functions, conditionals, and loops. Indentation is recommended for readability but has no syntactic meaning.

- Comments are treated like whitespace between tokens.

- Attached quantity syntax remains an exception: no whitespace or comment may separate a magnitude from its unit symbol or opening square bracket.

- Whitespace inside a string literal is preserved as part of the string.

### Expression

#### 11.1.   Precedence and Associativity

The levels below are ordered from highest to lowest precedence.

| Level | Form or operator | Associativity |
| --- | --- | --- |
| 1 | literals, identifiers, calls, and parenthesized expressions | Primary |
| 2 | postfix ++, --, and conversion as \[to\] UnitTarget | Left-to-right postfix |
| 3 | power ^ | Right-to-left |
| 4 | unary !, +, -, and prefix ++, -- | Right-to-left |
| 5 | \*, /, % | Left-to-right |
| 6 | +, - | Left-to-right |
| 7 | &lt;, &lt;=, &gt;, &gt;= | Non-chaining |
| 8 | ==, != | Non-chaining |
| 9 | &amp;&amp; | Left-to-right |
| 10 | &#124;&#124; | Left-to-right |

#### 11.2.   Expression Syntax

The table summarizes the valid expression forms. Angle brackets identify a category that must be replaced by a valid SML form.

| Expression form | Syntax | Example |
| --- | --- | --- |
| Literal | `<literal>` | `9.5s` |
| Identifier | `<identifier>` | `distance` |
| Parenthesized expression | `(<expression>)` | `(distance / time)` |
| Function call | `<identifier>(<arguments>)` | `speed(distance, time)` |
| Input expression | `input()` | `input()` |
| Unit conversion | `<expression> as [to] <unit-target>` | `3mi as km` |
| Unary expression | `<unary-operator><expression>` | `-distance` |
| Prefix update expression | `(++ \| --)<update-operand>` | `++count` |
| Postfix update expression | `<update-operand>(++ \| --)` | `count++` |
| Power expression | `<expression> ^ <expression>` | `length ^ 2` |
| Multiplicative expression | `<expression> <operator> <expression>` | `length * length` |
| Additive expression | `<expression> <operator> <expression>` | `5m + 3m` |
| Relational expression | `<expression> <operator> <expression>` | `distance < limit` |
| Equality expression | `<expression> <operator> <expression>` | `count == 5` |
| Logical expression | `<expression> <operator> <expression>` | `valid && ready` |

An update operand is a variable identifier or numeric literal. Prefix and postfix update expressions may appear within larger expressions, as standalone statements terminated by a semicolon, or in a `for` update clause. Operands must be dimensionless numeric variables or literals; this requirement is a proposed semantic check.

```sml
let count = 5;
let previous = count++;  // previous receives 5; count becomes 6
let current = ++count;   // count becomes 7; current receives 7
```

#### 11.3.   Expression Rules

| Operation | Rule | Example |
| --- | --- | --- |
| + and - | Operands must have the same dimension and exact unit representation. | `5m + 2m` |
| % | Operands must have the same exact unit representation. | `5m % 2m` |
| \* | Operand units are multiplied to derive the result unit. | `3m * 2m` produces `[m^2]` |
| / | Operand units are divided to derive the result unit. | `100m / 9.5s` produces `[m/s]` |
| ^ | A dimensioned base requires a compile-time integer exponent; a dimensionless base may use an integer or decimal exponent. | `3m ^ 2 produces [m^2]` |
| &lt;, &lt;=, &gt;, &gt;= | Comparable operands produce a Boolean result and require an explicit common unit representation. | `5km < (3mi as km)` |
| == and != | Comparable primitive values or quantities with the same exact unit representation produce a Boolean result. | `5m != 3m` |
| !, &amp;&amp;, &#124;&#124; | Operate on Boolean values; &amp;&amp; and &#124;&#124; use short-circuit evaluation. | `valid && safe` |
| as | Explicitly converts a quantity to a compatible unit target. | `3mi as km` |

Arithmetic rules apply equally to literals, variables, and other expressions. A variable’s stored unit representation participates in unit checking and result-unit derivation.

```sml
let distance = 1km;
let reference = 1m;

let ratio = distance / reference;          // invalid under this policy
let ratio = (distance as m) / reference;   // valid: 1000
```

When multiplication, division, or exponentiation produces a dimensionless result, the resulting unit scale must be one. Otherwise, operands must be explicitly converted before the operation.

```sml
let ratio = 1km / 1m;           // invalid: residual scale is 1000
let ratio = (1km as m) / 1m;    // valid: 1000
let ratio = 1km / (1m as km);   // valid: 1000
let ratio = 5m / 2m;            // valid: 2.5
```

#### 11.4.   Unit Expressions

A UnitExpression describes a compound unit inside square brackets. It is used by compound quantity literals, exact-unit annotations, and compound conversion targets.

```text
SignedInteger = [ "-" ], Digits+ ;
```

```text
UnitPower = UnitSymbol, [ "^", SignedInteger ] ;
```

```text
UnitProduct = UnitPower, { "*", UnitPower } ;
```

```text
UnitDenominator = UnitPower | "(", UnitProduct, ")" ;
```

```text
UnitExpression = UnitProduct, [ "/", UnitDenominator ] ;
```

```text
UnitTarget = UnitSymbol | "[", UnitExpression, "]" ;
```

The following restrictions keep unit expressions manageable for lexical and syntactic analysis:

- Multiplication must be written explicitly with \*.

- Only one top-level `/` is permitted; repeated or nested division is invalid.

- A denominator containing multiple factors must be enclosed in parentheses.

- A grouped unit expression cannot be raised to a power.

- Numeric scale factors are not allowed inside unit expressions.

- A unit expression may contain at most eight written unit-factor occurrences.

- Written unit exponents must range from -16 through 16.

- Normalized dimension exponents must remain from -32 through 32.

- The contents of one unit annotation may contain at most 128 ASCII characters, including whitespace.

Accepted unit expressions include:

```sml
9.8[m/s^2]
1[kg*m/s^2]
1[kg/(m*s^2)]
```


Rejected forms include:

```sml
1[kg/m/s^2]  // repeated division
1[m/(kg/s)]  // nested division
1[(m/s)^2]   // power applied to a group
1[N m]       // implicit multiplication
1[1000*m]    // numeric scale factor
```

Each unit expression has a normalized dimension vector and a scale relative to canonical units. Two unit representations are equivalent when both their normalized dimensions and their scales are equal. Reordering factors, combining powers, and expanding unit definitions without changing scale do not constitute conversion.

| Representations | Equivalent without as? |
| --- | --- |
| `[m*s]` and `[s*m]` | Yes |
| `[m*m]` and `[m^2]` | Yes |
| `[N]` and `[kg*m/s^2]` | Yes |
| `[km]` and `[m]` | No |
| `[kN]` and `[N]` | No |

### Statements

#### 12.1.   Declaration Statements

| Declaration syntax | Example |
| --- | --- |
| `let <identifier>;` | `let count;` |
| `let <identifier> = <expression>;` | `let count = 5;` |
| `let <identifier> = <quantity-expression>;` | `let span = 5m;` |
| `let <identifier>: <annotation>;` | `let distance: Length;` |
| `let <identifier>: <annotation> = <expression>;` | `let distance: [m] = 100m;` |

| Declaration form | Example |
| --- | --- |
| Inferred dimensionless value | `let count = 5;` |
| Primitive-type annotation | `let count: int = 5;` |
| Inferred quantity | `let span = 5m;` |
| Named-dimension annotation | `let span: Length = 5m;` |
| Exact-unit annotation | `let exactSpan: [m] = 5m;` |
| Constant binding | `const gravity: [m/s^2] = 9.8[m/s^2];` |

Only one annotation category may be used. Combined forms such as `float[m]`, `Length(m)`, and `float Length` are invalid. Each declaration introduces one binding; comma-separated declarations are not permitted.

#### 12.2.   Input and Output Statements

| Syntax | Example |
| --- | --- |
| `print(<expression>, ...);` | `print("Speed: ", speed);` |
| `let <identifier>: <annotation> = input();` | `let height: [m] = input();` |
| `<identifier> = input();` | `height = input();` |

The `print` statement accepts one or more expressions. When a quantity is printed, its unit representation is included with its magnitude.

```sml
let speed = 100m / 9.5s;
print("Speed: ", speed); // “Speed: 10.5263 m/s”
```

		*\* Output values in examples may be rounded for illustration.*


The input form `input()` is an expression used directly as the initializer or right-hand side of a binding whose expected primitive type or exact unit is known:

```sml
let height: [m] = input();
print("Height: ", height);

height = input();
```

An unannotated declaration such as `let value = input();` is invalid because SML cannot infer its expected type or unit from the input expression alone.

#### 12.3.   Assignment Statements

| Syntax | Example | Meaning |
| --- | --- | --- |
| `<identifier> = <expression>;` | `a = b;` | Stores the value of an expression. |
| `<identifier> += <expression>;` | `length += 1m;` | Adds an explicitly stated value. |
| `<identifier> -= <expression>;` | `length -= 1m;` | Subtracts an explicitly stated value. |
| `<identifier> (*= \| /=) <dimensionless-expression>;` | `scale *= 2;` | Multiplies or divides without changing the binding's dimension. |
| `(++ \| --)<update-operand>;` | `++count;` | Prefix update expression with its result discarded. |
| `<update-operand>(++ \| --);` | `count++;` | Postfix update expression with its result discarded. |

All of the following are valid assignment forms in SML:

```sml
let b = 5m;
let g = 2m;
let a = 0m;
let area: [m^2] = 0[m^2];

a = b;
a = b + 3m;
area = (b + 3m) * g / 24;
```

The final expression produces `area` rather than length because it multiplies two `Length` quantities. Assigning that expression to `a` would be invalid, while assigning it to `area` is valid.

##### Increment and Decrement Restrictions

Prefix and postfix `++` and `--` accept only dimensionless numeric variables or literals. Quantities with units are invalid operands under the proposed semantic rules. A measurement change uses an explicit unit-bearing assignment instead.

```sml
let a = 5m;
a++;      // invalid
++a;      // invalid
a--;      // invalid
--a;      // invalid
a += 1m;  // valid
a -= 1m;  // valid
```

#### 12.4.   Conditional Statements

| Form | Syntax |
| --- | --- |
| `if` | `if (<expression>) [then] <block>` |
| `if-else` | `if (<expression>) [then] <block> else <block>` |
| `if-else if-else` | `if (<expression>) [then] <block> else if (<expression>) [then] <block> else <block>` |

The condition must produce a Boolean value. Braces are required even when a branch contains only one statement.

- An `if` statement:

```sml
if (load > 100kN) {
    print("High load");
}
```

- An `if-else` statement:

```sml
if (load > 100kN) {
    print("High load");
} else {
    print("Normal load");
}
```

- An `if-else if-else` statement:

```sml
if (load > 100kN) {
    print("High load");
} else if (load == 100kN) {
    print("At the limit");
} else {
    print("Below the limit");
}
```

- A nested conditional:

```sml
if (load > 0kN) {
    if (load > 100kN) {
        print("Positive high load");
    } else {
        print("Positive normal load");
    }
} else {
    print("No positive load");
}
```

#### 12.5.   Iterative Statements

SML provides `while` and C-style `for` loops. Their conditions must produce Boolean values, and their bodies always use braces.

| Form | Syntax |
| --- | --- |
| `while` loop | `while (<expression>) [do] <block>` |
| `for` loop | `for (<initialization>; <condition>; <update>) [do] <block>` |

- A loop containing one statement still requires braces:

```sml
for (let i: int = 0; i < 3; i++) {
    print(i);
}
```

- A `while` loop:

```sml
let fuel: [kg] = 10kg;

while (fuel > 0kg) do {
    print("Fuel left: ", fuel);
    fuel -= 1kg;
}
```

- Nested for loops:

```sml
for (let row: int = 0; row < 3; row++) {
    for (let column: int = 0; column < 3; column++) {
        print(row, ",", column);
    }
}
```

#### 12.6.   Loop-Control Statements

| Syntax | Example |
| --- | --- |
| `break;` | `break;` |
| `continue;` | `continue;` |

The `break` and `continue` statements may be used only inside iterative statements. The `break` statement immediately terminates the nearest enclosing loop, while `continue` skips the remaining statements in the current iteration and begins the next iteration of the nearest enclosing loop.

For example:

```sml
for (let i: int = 0; i < 10; i++) {
    if (i == 3) {
        continue;
    }

    if (i == 7) {
        break;
    }

    print(i);
}
```

In this example, `3` is not printed because `continue;` skips the remaining statements in that iteration. The loop terminates when `i` becomes `7` because of the `break;` statement.

When loops are nested, both statements affect only the nearest enclosing loop:

```sml
for (let row: int = 0; row < 3; row++) {
    for (let column: int = 0; column < 3; column++) {
        if (column == 1) {
            break;
        }

        print(row, ", ", column);
    }
}
```

Here, `break;` terminates only the inner `for` loop. The outer loop continues with its next iteration. SML does not support labeled `break` or `continue` statements.

#### 12.7.   Assertion Statement

| Syntax | Example |
| --- | --- |
| `assert <expression>;` | `assert load <= allowableLoad;` |

The `assert` statement checks whether an expression produces the Boolean value `true`. If the expression is `true`, execution continues normally. If it is `false`, the program reports an assertion failure.

	For example:

```sml
let load = 90kN;
let allowableLoad = 100kN;

assert load <= allowableLoad;
print("Load is within the allowable limit.");
```

The expression used by assert must produce a Boolean value. Therefore, comparisons and logical expressions may be used:

```sml
assert distance > 0m;
assert load >= 0kN && load <= allowableLoad;
```

#### 12.8.   Function Declarations and Program Entry

A function declaration begins with `fn`, followed by an identifier, a parameter list, an optional return annotation, and a brace-delimited body. Parameters and return values may use primitive, dimensional, or exact-unit annotations. A function without a return annotation returns no value.

| Form | Syntax |
| --- | --- |
| Function without parameters | `fn <identifier>() [: <return-annotation>] <block>` |
| Function with parameters | `fn <identifier>(<parameters>) [: <return-annotation>] <block>` |
| Parameter | `<identifier>: <annotation>` |
| Return statement | `return [<expression>];` |

For example:

```sml
fn speed(distance: Length, time: Time): [m/s] {
    return (distance as m) / (time as s);
}
```

A parameterless function named main serves as the conventional entry point of an SML program. The spelling main is an ordinary case-sensitive identifier rather than a keyword or reserved word.

```sml
fn main() {
    let result = speed(100m, 10s);
    print("Speed: ", result);
}
```

# Syntax Analyzer Document

## I. Introduction

Standard Measurement Language (SML) is a procedural programming language designed for calculations involving physical measurements. It is intended for students and engineers working with scientific and introductory structural-engineering computations. SML allows units to be written directly with numerical values, so quantities such as `100m` and `9.58s` retain their measurement context within a program.

SML combines familiar constructs, including variable declarations, functions, conditional statements, and loops, with syntax for quantities, unit annotations, and explicit conversions using `as`. Semicolons mark the ends of statements, while braces group statements into blocks. These forms let programmers express measurement calculations within a consistent program structure.

This chapter defines how SML tokens are arranged to form expressions, declarations, statements, and complete programs. The grammar is presented in EBNF, with examples and selected leftmost and rightmost derivations and parse trees. The syntax analyzer checks whether a program follows these grammatical rules. Unit and type compatibility checks and program execution remain proposed language features outside the lexical and syntax analysis implementation.

## II. Syntactic Elements

### Base Source Code Production Rule

```ebnf
Program ::= TopLevelItem*

TopLevelItem ::= FunctionDeclaration | Statement

Block ::= "{" Statement* "}"

Statement ::= DeclarationStatement
          | AssignmentStatement
          | UpdateStatement
          | PrintStatement
          | AssertionStatement
          | ConditionalStatement
          | IterativeStatement
          | LoopControlStatement
          | ReturnStatement
```

`Program` is the start production. Empty programs are accepted; functions and statements may appear at the top level. Function declarations cannot appear inside blocks. `main` is optional, and import grammar remains deferred.

Notation follows [SML Grammar Notation](SML_GRAMMAR_NOTATION.md). Lexical definitions, annotations, unit syntax, and expression grammar are in the [supporting grammar reference](SML_SUPPORTING_GRAMMAR.md).

## III. Syntax

### 3.1. Declarations and Assignments

#### 3.1.1. Declaration Productions

```ebnf
DeclarationStatement ::= Declaration ";"

Declaration ::= VariableDeclaration | ConstantDeclaration

VariableDeclaration ::= "let" Identifier [ ":" Annotation ] [ "=" Initializer ]

ConstantDeclaration ::= "const" Identifier [ ":" Annotation ] "=" Initializer

Initializer ::= Expression | InputExpression
```

Annotations and expressions follow the [supporting grammar reference](SML_SUPPORTING_GRAMMAR.md). `InputExpression` will be defined in 3.2. Each declaration introduces one binding; constants require an initializer.

#### 3.1.2. Worked Declaration Examples

`=>` expands one production, character category, or repetition step. Identifier and numeric repetitions are unrolled one occurrence at a time using the [supporting grammar reference](SML_SUPPORTING_GRAMMAR.md#1-lexical-elements); zero occurrences remove the remaining repetition. Spaces around unresolved symbols separate grammar elements; final lines preserve source attachment. Parse trees show the fully expanded occurrences, so both derivation orders produce the same tree structure.

##### A. Uninitialized Variable

```sml
let count;
```

**Applicable production**

`VariableDeclaration`, with the optional annotation and initializer omitted.

**Leftmost derivation**

```text
DeclarationStatement
=> Declaration ;
=> VariableDeclaration ;
=> let Identifier ;
=> let Alpha (Alpha | Digits | "_")* ;
=> let Sm (Alpha | Digits | "_")* ;
=> let c (Alpha | Digits | "_")* ;
=> let c (Alpha | Digits | "_") (Alpha | Digits | "_")* ;
=> let c Alpha (Alpha | Digits | "_")* ;
=> let c Sm (Alpha | Digits | "_")* ;
=> let co (Alpha | Digits | "_")* ;
=> let co (Alpha | Digits | "_") (Alpha | Digits | "_")* ;
=> let co Alpha (Alpha | Digits | "_")* ;
=> let co Sm (Alpha | Digits | "_")* ;
=> let cou (Alpha | Digits | "_")* ;
=> let cou (Alpha | Digits | "_") (Alpha | Digits | "_")* ;
=> let cou Alpha (Alpha | Digits | "_")* ;
=> let cou Sm (Alpha | Digits | "_")* ;
=> let coun (Alpha | Digits | "_")* ;
=> let coun (Alpha | Digits | "_") (Alpha | Digits | "_")* ;
=> let coun Alpha (Alpha | Digits | "_")* ;
=> let coun Sm (Alpha | Digits | "_")* ;
=> let count (Alpha | Digits | "_")* ;
=> let count;
```

**Rightmost derivation**

```text
DeclarationStatement
=> Declaration ;
=> VariableDeclaration ;
=> let Identifier ;
=> let Alpha (Alpha | Digits | "_")* ;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") ;
=> let Alpha (Alpha | Digits | "_")* Alpha ;
=> let Alpha (Alpha | Digits | "_")* Sm ;
=> let Alpha (Alpha | Digits | "_")* t;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") t;
=> let Alpha (Alpha | Digits | "_")* Alpha t;
=> let Alpha (Alpha | Digits | "_")* Sm t;
=> let Alpha (Alpha | Digits | "_")* nt;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") nt;
=> let Alpha (Alpha | Digits | "_")* Alpha nt;
=> let Alpha (Alpha | Digits | "_")* Sm nt;
=> let Alpha (Alpha | Digits | "_")* unt;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") unt;
=> let Alpha (Alpha | Digits | "_")* Alpha unt;
=> let Alpha (Alpha | Digits | "_")* Sm unt;
=> let Alpha (Alpha | Digits | "_")* ount;
=> let Alpha ount;
=> let Sm ount;
=> let count;
```

**Leftmost parse tree**

```text
DeclarationStatement
|-- Declaration
|   `-- VariableDeclaration
|       |-- "let"
|       `-- Identifier
|           |-- Alpha
|           |   `-- Sm
|           |       `-- "c"
|           |-- Alpha
|           |   `-- Sm
|           |       `-- "o"
|           |-- Alpha
|           |   `-- Sm
|           |       `-- "u"
|           |-- Alpha
|           |   `-- Sm
|           |       `-- "n"
|           `-- Alpha
|               `-- Sm
|                   `-- "t"
`-- ";"
```

**Rightmost parse tree**

```text
DeclarationStatement
|-- Declaration
|   `-- VariableDeclaration
|       |-- "let"
|       `-- Identifier
|           |-- Alpha
|           |   `-- Sm
|           |       `-- "c"
|           |-- Alpha
|           |   `-- Sm
|           |       `-- "o"
|           |-- Alpha
|           |   `-- Sm
|           |       `-- "u"
|           |-- Alpha
|           |   `-- Sm
|           |       `-- "n"
|           `-- Alpha
|               `-- Sm
|                   `-- "t"
`-- ";"
```

##### B. Initialized Variable with a Primitive Annotation

```sml
let count: int = 5;
```

**Applicable production**

`VariableDeclaration`, with both optional clauses present; `Annotation` selects `PrimitiveType`.

**Leftmost derivation**

```text
DeclarationStatement
=> Declaration ;
=> VariableDeclaration ;
=> let Identifier : Annotation = Initializer ;
=> let Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let c (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let c (Alpha | Digits | "_") (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let c Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let c Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let co (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let co (Alpha | Digits | "_") (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let co Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let co Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let cou (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let cou (Alpha | Digits | "_") (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let cou Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let cou Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let coun (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let coun (Alpha | Digits | "_") (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let coun Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let coun Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let count (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let count: Annotation = Initializer ;
=> let count: PrimitiveType = Initializer ;
=> let count: int = Initializer ;
=> let count: int = Expression ;
=> let count: int = LogicalOrExpression ;
=> let count: int = LogicalAndExpression ;
=> let count: int = EqualityExpression ;
=> let count: int = RelationalExpression ;
=> let count: int = AdditiveExpression ;
=> let count: int = MultiplicativeExpression ;
=> let count: int = UnaryExpression ;
=> let count: int = PowerExpression ;
=> let count: int = PostfixExpression ;
=> let count: int = PrimaryExpression ;
=> let count: int = Literal ;
=> let count: int = NumberLiteral ;
=> let count: int = IntegerLiteral ;
=> let count: int = NonZeroDigit Digits* ;
=> let count: int = 5 Digits* ;
=> let count: int = 5;
```

**Rightmost derivation**

```text
DeclarationStatement
=> Declaration ;
=> VariableDeclaration ;
=> let Identifier : Annotation = Initializer ;
=> let Identifier : Annotation = Expression ;
=> let Identifier : Annotation = LogicalOrExpression ;
=> let Identifier : Annotation = LogicalAndExpression ;
=> let Identifier : Annotation = EqualityExpression ;
=> let Identifier : Annotation = RelationalExpression ;
=> let Identifier : Annotation = AdditiveExpression ;
=> let Identifier : Annotation = MultiplicativeExpression ;
=> let Identifier : Annotation = UnaryExpression ;
=> let Identifier : Annotation = PowerExpression ;
=> let Identifier : Annotation = PostfixExpression ;
=> let Identifier : Annotation = PrimaryExpression ;
=> let Identifier : Annotation = Literal ;
=> let Identifier : Annotation = NumberLiteral ;
=> let Identifier : Annotation = IntegerLiteral ;
=> let Identifier : Annotation = NonZeroDigit Digits* ;
=> let Identifier : Annotation = NonZeroDigit ;
=> let Identifier : Annotation = 5;
=> let Identifier : PrimitiveType = 5;
=> let Identifier : int = 5;
=> let Alpha (Alpha | Digits | "_")* : int = 5;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") : int = 5;
=> let Alpha (Alpha | Digits | "_")* Alpha : int = 5;
=> let Alpha (Alpha | Digits | "_")* Sm : int = 5;
=> let Alpha (Alpha | Digits | "_")* t: int = 5;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") t: int = 5;
=> let Alpha (Alpha | Digits | "_")* Alpha t: int = 5;
=> let Alpha (Alpha | Digits | "_")* Sm t: int = 5;
=> let Alpha (Alpha | Digits | "_")* nt: int = 5;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") nt: int = 5;
=> let Alpha (Alpha | Digits | "_")* Alpha nt: int = 5;
=> let Alpha (Alpha | Digits | "_")* Sm nt: int = 5;
=> let Alpha (Alpha | Digits | "_")* unt: int = 5;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") unt: int = 5;
=> let Alpha (Alpha | Digits | "_")* Alpha unt: int = 5;
=> let Alpha (Alpha | Digits | "_")* Sm unt: int = 5;
=> let Alpha (Alpha | Digits | "_")* ount: int = 5;
=> let Alpha ount: int = 5;
=> let Sm ount: int = 5;
=> let count: int = 5;
```

**Leftmost parse tree**

```text
DeclarationStatement
|-- Declaration
|   `-- VariableDeclaration
|       |-- "let"
|       |-- Identifier
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "c"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "o"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "u"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "n"
|       |   `-- Alpha
|       |       `-- Sm
|       |           `-- "t"
|       |-- ":"
|       |-- Annotation
|       |   `-- PrimitiveType
|       |       `-- "int"
|       |-- "="
|       `-- Initializer
|           `-- Expression
|               `-- LogicalOrExpression
|                   `-- LogicalAndExpression
|                       `-- EqualityExpression
|                           `-- RelationalExpression
|                               `-- AdditiveExpression
|                                   `-- MultiplicativeExpression
|                                       `-- UnaryExpression
|                                           `-- PowerExpression
|                                               `-- PostfixExpression
|                                                   `-- PrimaryExpression
|                                                       `-- Literal
|                                                           `-- NumberLiteral
|                                                               `-- IntegerLiteral
|                                                                   `-- NonZeroDigit
|                                                                       `-- "5"
`-- ";"
```

**Rightmost parse tree**

```text
DeclarationStatement
|-- Declaration
|   `-- VariableDeclaration
|       |-- "let"
|       |-- Identifier
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "c"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "o"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "u"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "n"
|       |   `-- Alpha
|       |       `-- Sm
|       |           `-- "t"
|       |-- ":"
|       |-- Annotation
|       |   `-- PrimitiveType
|       |       `-- "int"
|       |-- "="
|       `-- Initializer
|           `-- Expression
|               `-- LogicalOrExpression
|                   `-- LogicalAndExpression
|                       `-- EqualityExpression
|                           `-- RelationalExpression
|                               `-- AdditiveExpression
|                                   `-- MultiplicativeExpression
|                                       `-- UnaryExpression
|                                           `-- PowerExpression
|                                               `-- PostfixExpression
|                                                   `-- PrimaryExpression
|                                                       `-- Literal
|                                                           `-- NumberLiteral
|                                                               `-- IntegerLiteral
|                                                                   `-- NonZeroDigit
|                                                                       `-- "5"
`-- ";"
```

##### C. Quantity with a Named-Dimension Annotation

```sml
let distance: Length = 100m;
```

**Applicable production**

`VariableDeclaration`, with both optional clauses present; `Annotation` selects `NamedDimension`, and the literal selects `SimpleQuantityLiteral`.

**Leftmost derivation**

```text
DeclarationStatement
=> Declaration ;
=> VariableDeclaration ;
=> let Identifier : Annotation = Initializer ;
=> let Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let d (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let d (Alpha | Digits | "_") (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let d Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let d Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let di (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let di (Alpha | Digits | "_") (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let di Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let di Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dis (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dis (Alpha | Digits | "_") (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dis Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dis Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dist (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dist (Alpha | Digits | "_") (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dist Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dist Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dista (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dista (Alpha | Digits | "_") (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dista Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let dista Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let distan (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let distan (Alpha | Digits | "_") (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let distan Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let distan Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let distanc (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let distanc (Alpha | Digits | "_") (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let distanc Alpha (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let distanc Sm (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let distance (Alpha | Digits | "_")* : Annotation = Initializer ;
=> let distance: Annotation = Initializer ;
=> let distance: NamedDimension = Initializer ;
=> let distance: Length = Initializer ;
=> let distance: Length = Expression ;
=> let distance: Length = LogicalOrExpression ;
=> let distance: Length = LogicalAndExpression ;
=> let distance: Length = EqualityExpression ;
=> let distance: Length = RelationalExpression ;
=> let distance: Length = AdditiveExpression ;
=> let distance: Length = MultiplicativeExpression ;
=> let distance: Length = UnaryExpression ;
=> let distance: Length = PowerExpression ;
=> let distance: Length = PostfixExpression ;
=> let distance: Length = PrimaryExpression ;
=> let distance: Length = Literal ;
=> let distance: Length = QuantityLiteral ;
=> let distance: Length = SimpleQuantityLiteral ;
=> let distance: Length = NumberLiteral UnitSymbol ;
=> let distance: Length = IntegerLiteral UnitSymbol ;
=> let distance: Length = NonZeroDigit Digits* UnitSymbol ;
=> let distance: Length = 1 Digits* UnitSymbol ;
=> let distance: Length = 1 Digits Digits* UnitSymbol ;
=> let distance: Length = 10 Digits* UnitSymbol ;
=> let distance: Length = 10 Digits Digits* UnitSymbol ;
=> let distance: Length = 100 Digits* UnitSymbol ;
=> let distance: Length = 100 UnitSymbol ;
=> let distance: Length = 100 Identifier ;
=> let distance: Length = 100 Alpha (Alpha | Digits | "_")* ;
=> let distance: Length = 100 Sm (Alpha | Digits | "_")* ;
=> let distance: Length = 100m (Alpha | Digits | "_")* ;
=> let distance: Length = 100m;
```

**Rightmost derivation**

```text
DeclarationStatement
=> Declaration ;
=> VariableDeclaration ;
=> let Identifier : Annotation = Initializer ;
=> let Identifier : Annotation = Expression ;
=> let Identifier : Annotation = LogicalOrExpression ;
=> let Identifier : Annotation = LogicalAndExpression ;
=> let Identifier : Annotation = EqualityExpression ;
=> let Identifier : Annotation = RelationalExpression ;
=> let Identifier : Annotation = AdditiveExpression ;
=> let Identifier : Annotation = MultiplicativeExpression ;
=> let Identifier : Annotation = UnaryExpression ;
=> let Identifier : Annotation = PowerExpression ;
=> let Identifier : Annotation = PostfixExpression ;
=> let Identifier : Annotation = PrimaryExpression ;
=> let Identifier : Annotation = Literal ;
=> let Identifier : Annotation = QuantityLiteral ;
=> let Identifier : Annotation = SimpleQuantityLiteral ;
=> let Identifier : Annotation = NumberLiteral UnitSymbol ;
=> let Identifier : Annotation = NumberLiteral Identifier ;
=> let Identifier : Annotation = NumberLiteral Alpha (Alpha | Digits | "_")* ;
=> let Identifier : Annotation = NumberLiteral Alpha ;
=> let Identifier : Annotation = NumberLiteral Sm ;
=> let Identifier : Annotation = NumberLiteral m;
=> let Identifier : Annotation = IntegerLiteral m;
=> let Identifier : Annotation = NonZeroDigit Digits* m;
=> let Identifier : Annotation = NonZeroDigit Digits* Digits m;
=> let Identifier : Annotation = NonZeroDigit Digits* 0m;
=> let Identifier : Annotation = NonZeroDigit Digits* Digits 0m;
=> let Identifier : Annotation = NonZeroDigit Digits* 00m;
=> let Identifier : Annotation = NonZeroDigit 00m;
=> let Identifier : Annotation = 100m;
=> let Identifier : NamedDimension = 100m;
=> let Identifier : Length = 100m;
=> let Alpha (Alpha | Digits | "_")* : Length = 100m;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") : Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Alpha : Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Sm : Length = 100m;
=> let Alpha (Alpha | Digits | "_")* e: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") e: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Alpha e: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Sm e: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* ce: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") ce: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Alpha ce: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Sm ce: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* nce: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") nce: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Alpha nce: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Sm nce: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* ance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") ance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Alpha ance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Sm ance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* tance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") tance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Alpha tance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Sm tance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* stance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* (Alpha | Digits | "_") stance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Alpha stance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* Sm stance: Length = 100m;
=> let Alpha (Alpha | Digits | "_")* istance: Length = 100m;
=> let Alpha istance: Length = 100m;
=> let Sm istance: Length = 100m;
=> let distance: Length = 100m;
```

**Leftmost parse tree**

```text
DeclarationStatement
|-- Declaration
|   `-- VariableDeclaration
|       |-- "let"
|       |-- Identifier
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "d"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "i"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "s"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "t"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "a"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "n"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "c"
|       |   `-- Alpha
|       |       `-- Sm
|       |           `-- "e"
|       |-- ":"
|       |-- Annotation
|       |   `-- NamedDimension
|       |       `-- "Length"
|       |-- "="
|       `-- Initializer
|           `-- Expression
|               `-- LogicalOrExpression
|                   `-- LogicalAndExpression
|                       `-- EqualityExpression
|                           `-- RelationalExpression
|                               `-- AdditiveExpression
|                                   `-- MultiplicativeExpression
|                                       `-- UnaryExpression
|                                           `-- PowerExpression
|                                               `-- PostfixExpression
|                                                   `-- PrimaryExpression
|                                                       `-- Literal
|                                                           `-- QuantityLiteral
|                                                               `-- SimpleQuantityLiteral
|                                                                   |-- NumberLiteral
|                                                                   |   `-- IntegerLiteral
|                                                                   |       |-- NonZeroDigit
|                                                                   |       |   `-- "1"
|                                                                   |       |-- Digits
|                                                                   |       |   `-- "0"
|                                                                   |       `-- Digits
|                                                                   |           `-- "0"
|                                                                   `-- UnitSymbol
|                                                                       `-- Identifier
|                                                                           `-- Alpha
|                                                                               `-- Sm
|                                                                                   `-- "m"
`-- ";"
```

**Rightmost parse tree**

```text
DeclarationStatement
|-- Declaration
|   `-- VariableDeclaration
|       |-- "let"
|       |-- Identifier
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "d"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "i"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "s"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "t"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "a"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "n"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "c"
|       |   `-- Alpha
|       |       `-- Sm
|       |           `-- "e"
|       |-- ":"
|       |-- Annotation
|       |   `-- NamedDimension
|       |       `-- "Length"
|       |-- "="
|       `-- Initializer
|           `-- Expression
|               `-- LogicalOrExpression
|                   `-- LogicalAndExpression
|                       `-- EqualityExpression
|                           `-- RelationalExpression
|                               `-- AdditiveExpression
|                                   `-- MultiplicativeExpression
|                                       `-- UnaryExpression
|                                           `-- PowerExpression
|                                               `-- PostfixExpression
|                                                   `-- PrimaryExpression
|                                                       `-- Literal
|                                                           `-- QuantityLiteral
|                                                               `-- SimpleQuantityLiteral
|                                                                   |-- NumberLiteral
|                                                                   |   `-- IntegerLiteral
|                                                                   |       |-- NonZeroDigit
|                                                                   |       |   `-- "1"
|                                                                   |       |-- Digits
|                                                                   |       |   `-- "0"
|                                                                   |       `-- Digits
|                                                                   |           `-- "0"
|                                                                   `-- UnitSymbol
|                                                                       `-- Identifier
|                                                                           `-- Alpha
|                                                                               `-- Sm
|                                                                                   `-- "m"
`-- ";"
```

#### 3.1.3. Assignment and Update Productions

```ebnf
AssignmentStatement ::= Assignment ";"

Assignment ::= Identifier "=" ( Expression | InputExpression )
             | Identifier CompoundAssignmentOperator Expression

CompoundAssignmentOperator ::= "+=" | "-=" | "*=" | "/="

UpdateStatement ::= UpdateExpression ";"

UpdateExpression ::= UpdateOperator UpdateOperand
                   | UpdateOperand UpdateOperator
```

`UpdateOperator` and `UpdateOperand` follow the [supporting grammar reference](SML_SUPPORTING_GRAMMAR.md).

The target of an assignment must be an identifier, and one statement performs one assignment. Thus, `length = 5m;`, `length += 1m;`, and `++count;` are accepted, while `5m = length;`, `first = second = 0;`, and `length + 1m;` are rejected.

**Semantic checks:** Type inference, annotation compatibility, constant reassignment, and input type/unit requirements are outside syntax analysis.

### 3.2. Input, Output, and Assertions

#### 3.2.1. Productions

```ebnf
InputExpression ::= "input" "(" ")"

PrintStatement ::= "print" "(" Expression ( "," Expression )* ")" ";"

AssertionStatement ::= "assert" Expression ";"
```

#### 3.2.2. Input

`input()` takes no arguments. It is not a statement of its own and is not part of a larger expression. It may appear only as the whole initializer of a declaration (through `Initializer`, in 3.1.1) or as the whole right-hand side of a `=` assignment (through `Assignment`, in 3.1.3).

```sml
let height: [m] = input();
let count: int = input();
height = input();
```

The following are rejected:

```sml
input();                      // input() is not a statement by itself
let width: [m] = input;       // the parentheses are missing
let age: int = input("Age");  // input() takes no arguments
total = input() + 1;          // input() cannot be part of a larger expression
total += input();             // only = may take input()
print(input());               // print accepts expressions, not InputExpression
```

#### 3.2.3. Output

A `print` statement needs the keyword, a parenthesized list of one or more expressions separated by commas, and a closing semicolon.

```sml
print("Speed: ", speed);
print(distance / time);
print(row, ",", column);
```

The following are rejected:

```sml
print();                  // at least one expression is required
print "Speed";            // the parentheses are missing
print("Speed: " speed);   // the comma between expressions is missing
print("Speed: ", speed,); // a trailing comma has no expression after it
print(speed)              // the semicolon is missing
```

#### 3.2.4. Assertions

An `assert` statement consists of the keyword, one expression, and a semicolon. Parentheses are not required. When they are written, they are read as an ordinary parenthesized expression.

```sml
assert load <= allowableLoad;
assert load >= 0kN && load <= allowableLoad;
assert (distance > 0m);
```

The following are rejected:

```sml
assert;                         // an expression is required
assert load <= allowableLoad    // the semicolon is missing
assert load > 0kN, "Bad load";  // assert has no message clause
assert 0m < distance < 10m;     // relational operators do not chain
```

#### 3.2.5. Worked Examples

Examples follow the progressive expansion conventions in 3.1.2. Unused expression-operator and conversion tails take zero occurrences when the production is selected; they are omitted from the derivation. Character repetitions expand progressively. Both parse trees show the completed expansions.

##### A. Input Assignment

```sml
height = input();
```

**Applicable production**

`AssignmentStatement`, with `Assignment` selecting `InputExpression` as the complete right-hand side.

**Leftmost derivation**

```text
AssignmentStatement
=> Assignment ;
=> Identifier = InputExpression ;
=> Alpha ( Alpha | Digits | "_" )* = InputExpression ;
=> Sm ( Alpha | Digits | "_" )* = InputExpression ;
=> h ( Alpha | Digits | "_" )* = InputExpression ;
=> h Alpha ( Alpha | Digits | "_" )* = InputExpression ;
=> h Sm ( Alpha | Digits | "_" )* = InputExpression ;
=> he ( Alpha | Digits | "_" )* = InputExpression ;
=> he Alpha ( Alpha | Digits | "_" )* = InputExpression ;
=> he Sm ( Alpha | Digits | "_" )* = InputExpression ;
=> hei ( Alpha | Digits | "_" )* = InputExpression ;
=> hei Alpha ( Alpha | Digits | "_" )* = InputExpression ;
=> hei Sm ( Alpha | Digits | "_" )* = InputExpression ;
=> heig ( Alpha | Digits | "_" )* = InputExpression ;
=> heig Alpha ( Alpha | Digits | "_" )* = InputExpression ;
=> heig Sm ( Alpha | Digits | "_" )* = InputExpression ;
=> heigh ( Alpha | Digits | "_" )* = InputExpression ;
=> heigh Alpha ( Alpha | Digits | "_" )* = InputExpression ;
=> heigh Sm ( Alpha | Digits | "_" )* = InputExpression ;
=> height ( Alpha | Digits | "_" )* = InputExpression ;
=> height = InputExpression ;
=> height = input();
```

**Rightmost derivation**

```text
AssignmentStatement
=> Assignment ;
=> Identifier = InputExpression ;
=> Identifier = input();
=> Alpha ( Alpha | Digits | "_" )* = input();
=> Alpha ( Alpha | Digits | "_" )* Alpha = input();
=> Alpha ( Alpha | Digits | "_" )* Sm = input();
=> Alpha ( Alpha | Digits | "_" )* t = input();
=> Alpha ( Alpha | Digits | "_" )* Alpha t = input();
=> Alpha ( Alpha | Digits | "_" )* Sm t = input();
=> Alpha ( Alpha | Digits | "_" )* ht = input();
=> Alpha ( Alpha | Digits | "_" )* Alpha ht = input();
=> Alpha ( Alpha | Digits | "_" )* Sm ht = input();
=> Alpha ( Alpha | Digits | "_" )* ght = input();
=> Alpha ( Alpha | Digits | "_" )* Alpha ght = input();
=> Alpha ( Alpha | Digits | "_" )* Sm ght = input();
=> Alpha ( Alpha | Digits | "_" )* ight = input();
=> Alpha ( Alpha | Digits | "_" )* Alpha ight = input();
=> Alpha ( Alpha | Digits | "_" )* Sm ight = input();
=> Alpha ( Alpha | Digits | "_" )* eight = input();
=> Alpha eight = input();
=> Sm eight = input();
=> height = input();
```

**Leftmost parse tree**

```text
AssignmentStatement
|-- Assignment
|   |-- Identifier
|   |   |-- Alpha
|   |   |   `-- Sm
|   |   |       `-- "h"
|   |   |-- Alpha
|   |   |   `-- Sm
|   |   |       `-- "e"
|   |   |-- Alpha
|   |   |   `-- Sm
|   |   |       `-- "i"
|   |   |-- Alpha
|   |   |   `-- Sm
|   |   |       `-- "g"
|   |   |-- Alpha
|   |   |   `-- Sm
|   |   |       `-- "h"
|   |   `-- Alpha
|   |       `-- Sm
|   |           `-- "t"
|   |-- "="
|   `-- InputExpression
|       |-- "input"
|       |-- "("
|       `-- ")"
`-- ";"
```

**Rightmost parse tree**

```text
AssignmentStatement
|-- Assignment
|   |-- Identifier
|   |   |-- Alpha
|   |   |   `-- Sm
|   |   |       `-- "h"
|   |   |-- Alpha
|   |   |   `-- Sm
|   |   |       `-- "e"
|   |   |-- Alpha
|   |   |   `-- Sm
|   |   |       `-- "i"
|   |   |-- Alpha
|   |   |   `-- Sm
|   |   |       `-- "g"
|   |   |-- Alpha
|   |   |   `-- Sm
|   |   |       `-- "h"
|   |   `-- Alpha
|   |       `-- Sm
|   |           `-- "t"
|   |-- "="
|   `-- InputExpression
|       |-- "input"
|       |-- "("
|       `-- ")"
`-- ";"
```

##### B. Assertion

```sml
assert ready;
```

**Applicable production**

`AssertionStatement`, with an identifier expression.

**Leftmost derivation**

```text
AssertionStatement
=> assert Expression ;
=> assert LogicalOrExpression ;
=> assert LogicalAndExpression ;
=> assert EqualityExpression ;
=> assert RelationalExpression ;
=> assert AdditiveExpression ;
=> assert MultiplicativeExpression ;
=> assert UnaryExpression ;
=> assert PowerExpression ;
=> assert PostfixExpression ;
=> assert PrimaryExpression ;
=> assert Identifier ;
=> assert Alpha ( Alpha | Digits | "_" )* ;
=> assert Sm ( Alpha | Digits | "_" )* ;
=> assert r ( Alpha | Digits | "_" )* ;
=> assert r Alpha ( Alpha | Digits | "_" )* ;
=> assert r Sm ( Alpha | Digits | "_" )* ;
=> assert re ( Alpha | Digits | "_" )* ;
=> assert re Alpha ( Alpha | Digits | "_" )* ;
=> assert re Sm ( Alpha | Digits | "_" )* ;
=> assert rea ( Alpha | Digits | "_" )* ;
=> assert rea Alpha ( Alpha | Digits | "_" )* ;
=> assert rea Sm ( Alpha | Digits | "_" )* ;
=> assert read ( Alpha | Digits | "_" )* ;
=> assert read Alpha ( Alpha | Digits | "_" )* ;
=> assert read Sm ( Alpha | Digits | "_" )* ;
=> assert ready ( Alpha | Digits | "_" )* ;
=> assert ready;
```

**Rightmost derivation**

```text
AssertionStatement
=> assert Expression ;
=> assert LogicalOrExpression ;
=> assert LogicalAndExpression ;
=> assert EqualityExpression ;
=> assert RelationalExpression ;
=> assert AdditiveExpression ;
=> assert MultiplicativeExpression ;
=> assert UnaryExpression ;
=> assert PowerExpression ;
=> assert PostfixExpression ;
=> assert PrimaryExpression ;
=> assert Identifier ;
=> assert Alpha ( Alpha | Digits | "_" )* ;
=> assert Alpha ( Alpha | Digits | "_" )* Alpha ;
=> assert Alpha ( Alpha | Digits | "_" )* Sm ;
=> assert Alpha ( Alpha | Digits | "_" )* y;
=> assert Alpha ( Alpha | Digits | "_" )* Alpha y;
=> assert Alpha ( Alpha | Digits | "_" )* Sm y;
=> assert Alpha ( Alpha | Digits | "_" )* dy;
=> assert Alpha ( Alpha | Digits | "_" )* Alpha dy;
=> assert Alpha ( Alpha | Digits | "_" )* Sm dy;
=> assert Alpha ( Alpha | Digits | "_" )* ady;
=> assert Alpha ( Alpha | Digits | "_" )* Alpha ady;
=> assert Alpha ( Alpha | Digits | "_" )* Sm ady;
=> assert Alpha ( Alpha | Digits | "_" )* eady;
=> assert Alpha eady;
=> assert Sm eady;
=> assert ready;
```

**Leftmost parse tree**

```text
AssertionStatement
|-- "assert"
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Identifier
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "r"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "e"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "a"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "d"
|                                               `-- Alpha
|                                                   `-- Sm
|                                                       `-- "y"
`-- ";"
```

**Rightmost parse tree**

```text
AssertionStatement
|-- "assert"
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Identifier
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "r"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "e"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "a"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "d"
|                                               `-- Alpha
|                                                   `-- Sm
|                                                       `-- "y"
`-- ";"
```

##### C. Output of Several Expressions

```sml
print("H: ", height);
```

**Applicable production**

`PrintStatement`, with two expressions separated by one comma.

**Leftmost derivation**

```text
PrintStatement
=> print( Expression ( "," Expression )* );
=> print( LogicalOrExpression ( "," Expression )* );
=> print( LogicalAndExpression ( "," Expression )* );
=> print( EqualityExpression ( "," Expression )* );
=> print( RelationalExpression ( "," Expression )* );
=> print( AdditiveExpression ( "," Expression )* );
=> print( MultiplicativeExpression ( "," Expression )* );
=> print( UnaryExpression ( "," Expression )* );
=> print( PowerExpression ( "," Expression )* );
=> print( PostfixExpression ( "," Expression )* );
=> print( PrimaryExpression ( "," Expression )* );
=> print( Literal ( "," Expression )* );
=> print( StringLiteral ( "," Expression )* );
=> print( DoubleQuote StringCharacter* DoubleQuote ( "," Expression )* );
=> print(" StringCharacter* DoubleQuote ( "," Expression )* );
=> print(" StringCharacter StringCharacter* DoubleQuote ( "," Expression )* );
=> print(" Character StringCharacter* DoubleQuote ( "," Expression )* );
=> print(" Alpha StringCharacter* DoubleQuote ( "," Expression )* );
=> print(" Cap StringCharacter* DoubleQuote ( "," Expression )* );
=> print("H StringCharacter* DoubleQuote ( "," Expression )* );
=> print("H StringCharacter StringCharacter* DoubleQuote ( "," Expression )* );
=> print("H Character StringCharacter* DoubleQuote ( "," Expression )* );
=> print("H Symbols StringCharacter* DoubleQuote ( "," Expression )* );
=> print("H: StringCharacter* DoubleQuote ( "," Expression )* );
=> print("H: StringCharacter StringCharacter* DoubleQuote ( "," Expression )* );
=> print("H: Character StringCharacter* DoubleQuote ( "," Expression )* );
=> print("H: Whitespace StringCharacter* DoubleQuote ( "," Expression )* );
=> print("H:  StringCharacter* DoubleQuote ( "," Expression )* );
=> print("H:  DoubleQuote ( "," Expression )* );
=> print("H: " ( "," Expression )* );
=> print("H: ", Expression ( "," Expression )* );
=> print("H: ", LogicalOrExpression ( "," Expression )* );
=> print("H: ", LogicalAndExpression ( "," Expression )* );
=> print("H: ", EqualityExpression ( "," Expression )* );
=> print("H: ", RelationalExpression ( "," Expression )* );
=> print("H: ", AdditiveExpression ( "," Expression )* );
=> print("H: ", MultiplicativeExpression ( "," Expression )* );
=> print("H: ", UnaryExpression ( "," Expression )* );
=> print("H: ", PowerExpression ( "," Expression )* );
=> print("H: ", PostfixExpression ( "," Expression )* );
=> print("H: ", PrimaryExpression ( "," Expression )* );
=> print("H: ", Identifier ( "," Expression )* );
=> print("H: ", Alpha ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", Sm ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", h ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", h Alpha ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", h Sm ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", he ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", he Alpha ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", he Sm ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", hei ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", hei Alpha ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", hei Sm ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", heig ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", heig Alpha ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", heig Sm ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", heigh ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", heigh Alpha ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", heigh Sm ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", height ( Alpha | Digits | "_" )* ( "," Expression )* );
=> print("H: ", height ( "," Expression )* );
=> print("H: ", height);
```

**Rightmost derivation**

```text
PrintStatement
=> print( Expression ( "," Expression )* );
=> print( Expression ( "," Expression )* , Expression );
=> print( Expression ( "," Expression )* , LogicalOrExpression );
=> print( Expression ( "," Expression )* , LogicalAndExpression );
=> print( Expression ( "," Expression )* , EqualityExpression );
=> print( Expression ( "," Expression )* , RelationalExpression );
=> print( Expression ( "," Expression )* , AdditiveExpression );
=> print( Expression ( "," Expression )* , MultiplicativeExpression );
=> print( Expression ( "," Expression )* , UnaryExpression );
=> print( Expression ( "," Expression )* , PowerExpression );
=> print( Expression ( "," Expression )* , PostfixExpression );
=> print( Expression ( "," Expression )* , PrimaryExpression );
=> print( Expression ( "," Expression )* , Identifier );
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* );
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* Alpha );
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* Sm );
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* t);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* Alpha t);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* Sm t);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* ht);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* Alpha ht);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* Sm ht);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* ght);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* Alpha ght);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* Sm ght);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* ight);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* Alpha ight);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* Sm ight);
=> print( Expression ( "," Expression )* , Alpha ( Alpha | Digits | "_" )* eight);
=> print( Expression ( "," Expression )* , Alpha eight);
=> print( Expression ( "," Expression )* , Sm eight);
=> print( Expression ( "," Expression )* , height);
=> print( Expression , height);
=> print( LogicalOrExpression , height);
=> print( LogicalAndExpression , height);
=> print( EqualityExpression , height);
=> print( RelationalExpression , height);
=> print( AdditiveExpression , height);
=> print( MultiplicativeExpression , height);
=> print( UnaryExpression , height);
=> print( PowerExpression , height);
=> print( PostfixExpression , height);
=> print( PrimaryExpression , height);
=> print( Literal , height);
=> print( StringLiteral , height);
=> print( DoubleQuote StringCharacter* DoubleQuote , height);
=> print( DoubleQuote StringCharacter* ", height);
=> print( DoubleQuote StringCharacter* StringCharacter ", height);
=> print( DoubleQuote StringCharacter* Character ", height);
=> print( DoubleQuote StringCharacter* Whitespace ", height);
=> print( DoubleQuote StringCharacter*  ", height);
=> print( DoubleQuote StringCharacter* StringCharacter  ", height);
=> print( DoubleQuote StringCharacter* Character  ", height);
=> print( DoubleQuote StringCharacter* Symbols  ", height);
=> print( DoubleQuote StringCharacter* : ", height);
=> print( DoubleQuote StringCharacter* StringCharacter : ", height);
=> print( DoubleQuote StringCharacter* Character : ", height);
=> print( DoubleQuote StringCharacter* Alpha : ", height);
=> print( DoubleQuote StringCharacter* Cap : ", height);
=> print( DoubleQuote StringCharacter* H: ", height);
=> print( DoubleQuote H: ", height);
=> print("H: ", height);
```

**Leftmost parse tree**

```text
PrintStatement
|-- "print"
|-- "("
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Literal
|                                               `-- StringLiteral
|                                                   |-- DoubleQuote
|                                                   |   `-- """
|                                                   |-- StringCharacter
|                                                   |   `-- Character
|                                                   |       `-- Alpha
|                                                   |           `-- Cap
|                                                   |               `-- "H"
|                                                   |-- StringCharacter
|                                                   |   `-- Character
|                                                   |       `-- Symbols
|                                                   |           `-- ":"
|                                                   |-- StringCharacter
|                                                   |   `-- Character
|                                                   |       `-- Whitespace
|                                                   |           `-- " "
|                                                   `-- DoubleQuote
|                                                       `-- """
|-- ","
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Identifier
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "h"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "e"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "i"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "g"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "h"
|                                               `-- Alpha
|                                                   `-- Sm
|                                                       `-- "t"
|-- ")"
`-- ";"
```

**Rightmost parse tree**

```text
PrintStatement
|-- "print"
|-- "("
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Literal
|                                               `-- StringLiteral
|                                                   |-- DoubleQuote
|                                                   |   `-- """
|                                                   |-- StringCharacter
|                                                   |   `-- Character
|                                                   |       `-- Alpha
|                                                   |           `-- Cap
|                                                   |               `-- "H"
|                                                   |-- StringCharacter
|                                                   |   `-- Character
|                                                   |       `-- Symbols
|                                                   |           `-- ":"
|                                                   |-- StringCharacter
|                                                   |   `-- Character
|                                                   |       `-- Whitespace
|                                                   |           `-- " "
|                                                   `-- DoubleQuote
|                                                       `-- """
|-- ","
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Identifier
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "h"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "e"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "i"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "g"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "h"
|                                               `-- Alpha
|                                                   `-- Sm
|                                                       `-- "t"
|-- ")"
`-- ";"
```

##### D. Input in a Declaration

```sml
let floors: int = input();
```

**Applicable production**

`DeclarationStatement`, with an annotated `VariableDeclaration` and an `InputExpression` initializer.

**Leftmost derivation**

```text
DeclarationStatement
=> Declaration ;
=> VariableDeclaration ;
=> let Identifier : Annotation = Initializer ;
=> let Alpha ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let Sm ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let f ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let f Alpha ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let f Sm ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let fl ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let fl Alpha ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let fl Sm ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let flo ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let flo Alpha ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let flo Sm ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let floo ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let floo Alpha ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let floo Sm ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let floor ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let floor Alpha ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let floor Sm ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let floors ( Alpha | Digits | "_" )* : Annotation = Initializer ;
=> let floors: Annotation = Initializer ;
=> let floors: PrimitiveType = Initializer ;
=> let floors: int = Initializer ;
=> let floors: int = InputExpression ;
=> let floors: int = input();
```

**Rightmost derivation**

```text
DeclarationStatement
=> Declaration ;
=> VariableDeclaration ;
=> let Identifier : Annotation = Initializer ;
=> let Identifier : Annotation = InputExpression ;
=> let Identifier : Annotation = input();
=> let Identifier : PrimitiveType = input();
=> let Identifier : int = input();
=> let Alpha ( Alpha | Digits | "_" )* : int = input();
=> let Alpha ( Alpha | Digits | "_" )* Alpha : int = input();
=> let Alpha ( Alpha | Digits | "_" )* Sm : int = input();
=> let Alpha ( Alpha | Digits | "_" )* s: int = input();
=> let Alpha ( Alpha | Digits | "_" )* Alpha s: int = input();
=> let Alpha ( Alpha | Digits | "_" )* Sm s: int = input();
=> let Alpha ( Alpha | Digits | "_" )* rs: int = input();
=> let Alpha ( Alpha | Digits | "_" )* Alpha rs: int = input();
=> let Alpha ( Alpha | Digits | "_" )* Sm rs: int = input();
=> let Alpha ( Alpha | Digits | "_" )* ors: int = input();
=> let Alpha ( Alpha | Digits | "_" )* Alpha ors: int = input();
=> let Alpha ( Alpha | Digits | "_" )* Sm ors: int = input();
=> let Alpha ( Alpha | Digits | "_" )* oors: int = input();
=> let Alpha ( Alpha | Digits | "_" )* Alpha oors: int = input();
=> let Alpha ( Alpha | Digits | "_" )* Sm oors: int = input();
=> let Alpha ( Alpha | Digits | "_" )* loors: int = input();
=> let Alpha loors: int = input();
=> let Sm loors: int = input();
=> let floors: int = input();
```

**Leftmost parse tree**

```text
DeclarationStatement
|-- Declaration
|   `-- VariableDeclaration
|       |-- "let"
|       |-- Identifier
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "f"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "l"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "o"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "o"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "r"
|       |   `-- Alpha
|       |       `-- Sm
|       |           `-- "s"
|       |-- ":"
|       |-- Annotation
|       |   `-- PrimitiveType
|       |       `-- "int"
|       |-- "="
|       `-- Initializer
|           `-- InputExpression
|               |-- "input"
|               |-- "("
|               `-- ")"
`-- ";"
```

**Rightmost parse tree**

```text
DeclarationStatement
|-- Declaration
|   `-- VariableDeclaration
|       |-- "let"
|       |-- Identifier
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "f"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "l"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "o"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "o"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "r"
|       |   `-- Alpha
|       |       `-- Sm
|       |           `-- "s"
|       |-- ":"
|       |-- Annotation
|       |   `-- PrimitiveType
|       |       `-- "int"
|       |-- "="
|       `-- Initializer
|           `-- InputExpression
|               |-- "input"
|               |-- "("
|               `-- ")"
`-- ";"
```

**Semantic checks:** Whether the target of `input()` has a known type or unit, and whether an asserted expression is Boolean, are outside syntax analysis. For example, `let value = input();` follows the grammar but is invalid under SML's proposed type rules.

### 3.3. Conditional Statements

#### 3.3.1. Productions

```ebnf
ConditionalStatement ::= "if" "(" Expression ")" [ "then" ] Block [ ElseClause ]

ElseClause ::= "else" ( Block | ConditionalStatement )
```

#### 3.3.2. Required Components and Arrangement

- The statement begins with `if`.
- The condition is a single expression enclosed in parentheses.
- The noise word `then` may appear between the closing parenthesis and the block. It does not change the meaning of the statement.
- Every branch is a `Block`, so braces are required even for a single statement.
- `else` is optional and, when present, is followed by either a block or another `if` statement. The second choice forms an `else if` chain of any length, with or without a final `else`.
- No semicolon follows the closing brace of a branch.

Because every branch has braces, each `else` clearly belongs to one `if`. This avoids the "dangling else" ambiguity, where an `else` could be paired with more than one `if`.

#### 3.3.3. Valid Examples

```sml
if (load > 100kN) then {
    print("High load");
}
```

```sml
if (load > 100kN) {
    print("High load");
} else if (load == 100kN) then {
    print("At the limit");
} else {
    print("Below the limit");
}
```

Both follow the productions. The second uses `ElseClause` twice, first to introduce another `if` and then to introduce the final block. Conditional statements may also be nested inside any block, as shown in 12.4 of Chapter 1.

#### 3.3.4. Invalid Examples

```sml
if load > 100kN { print("High"); }                    // parentheses are missing
if () { print("High"); }                              // the condition is missing
if (load > 100kN) print("High");                      // braces are missing
if (load > 100kN) do { print("High"); }               // do belongs to loops, not if
if (ready) { count++; } else then { count--; }        // then cannot follow else
if (ready) { count++; } else (done) { count--; }      // else takes no condition without if
else { print("Normal"); }                             // else has no preceding if
if (ready) { count++; }; else { count--; }            // the stray semicolon is not allowed
```

#### 3.3.5. Worked Examples

##### A. `if` Statement without `else`

```sml
if (ready) { count++; }
```

**Applicable production**

`ConditionalStatement`, with `then` and `ElseClause` omitted; the block contains an `UpdateStatement`.

**Leftmost derivation**

```text
ConditionalStatement
=> if ( Expression ) Block
=> if ( LogicalOrExpression ) Block
=> if ( LogicalAndExpression ) Block
=> if ( EqualityExpression ) Block
=> if ( RelationalExpression ) Block
=> if ( AdditiveExpression ) Block
=> if ( MultiplicativeExpression ) Block
=> if ( UnaryExpression ) Block
=> if ( PowerExpression ) Block
=> if ( PostfixExpression ) Block
=> if ( PrimaryExpression ) Block
=> if ( Identifier ) Block
=> if ( Alpha ( Alpha | Digits | "_" )* ) Block
=> if ( Sm ( Alpha | Digits | "_" )* ) Block
=> if (r ( Alpha | Digits | "_" )* ) Block
=> if (r Alpha ( Alpha | Digits | "_" )* ) Block
=> if (r Sm ( Alpha | Digits | "_" )* ) Block
=> if (re ( Alpha | Digits | "_" )* ) Block
=> if (re Alpha ( Alpha | Digits | "_" )* ) Block
=> if (re Sm ( Alpha | Digits | "_" )* ) Block
=> if (rea ( Alpha | Digits | "_" )* ) Block
=> if (rea Alpha ( Alpha | Digits | "_" )* ) Block
=> if (rea Sm ( Alpha | Digits | "_" )* ) Block
=> if (read ( Alpha | Digits | "_" )* ) Block
=> if (read Alpha ( Alpha | Digits | "_" )* ) Block
=> if (read Sm ( Alpha | Digits | "_" )* ) Block
=> if (ready ( Alpha | Digits | "_" )* ) Block
=> if (ready) Block
=> if (ready) { Statement* }
=> if (ready) { Statement Statement* }
=> if (ready) { UpdateStatement Statement* }
=> if (ready) { UpdateExpression ; Statement* }
=> if (ready) { UpdateOperand UpdateOperator ; Statement* }
=> if (ready) { Identifier UpdateOperator ; Statement* }
=> if (ready) { Alpha ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { Sm ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { c ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { c Alpha ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { c Sm ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { co ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { co Alpha ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { co Sm ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { cou ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { cou Alpha ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { cou Sm ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { coun ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { coun Alpha ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { coun Sm ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { count ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> if (ready) { count UpdateOperator ; Statement* }
=> if (ready) { count++; Statement* }
=> if (ready) { count++; }
```

**Rightmost derivation**

```text
ConditionalStatement
=> if ( Expression ) Block
=> if ( Expression ) { Statement* }
=> if ( Expression ) { Statement* Statement }
=> if ( Expression ) { Statement* UpdateStatement }
=> if ( Expression ) { Statement* UpdateExpression ; }
=> if ( Expression ) { Statement* UpdateOperand UpdateOperator ; }
=> if ( Expression ) { Statement* UpdateOperand ++; }
=> if ( Expression ) { Statement* Identifier ++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* ++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* Alpha ++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* Sm ++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* t++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* Alpha t++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* Sm t++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* nt++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* Alpha nt++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* Sm nt++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* unt++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* Alpha unt++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* Sm unt++; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* ount++; }
=> if ( Expression ) { Statement* Alpha ount++; }
=> if ( Expression ) { Statement* Sm ount++; }
=> if ( Expression ) { Statement* count++; }
=> if ( Expression ) { count++; }
=> if ( LogicalOrExpression ) { count++; }
=> if ( LogicalAndExpression ) { count++; }
=> if ( EqualityExpression ) { count++; }
=> if ( RelationalExpression ) { count++; }
=> if ( AdditiveExpression ) { count++; }
=> if ( MultiplicativeExpression ) { count++; }
=> if ( UnaryExpression ) { count++; }
=> if ( PowerExpression ) { count++; }
=> if ( PostfixExpression ) { count++; }
=> if ( PrimaryExpression ) { count++; }
=> if ( Identifier ) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* ) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* Alpha ) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* Sm ) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* y) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* Alpha y) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* Sm y) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* dy) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* Alpha dy) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* Sm dy) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* ady) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* Alpha ady) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* Sm ady) { count++; }
=> if ( Alpha ( Alpha | Digits | "_" )* eady) { count++; }
=> if ( Alpha eady) { count++; }
=> if ( Sm eady) { count++; }
=> if (ready) { count++; }
```

**Leftmost parse tree**

```text
ConditionalStatement
|-- "if"
|-- "("
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Identifier
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "r"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "e"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "a"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "d"
|                                               `-- Alpha
|                                                   `-- Sm
|                                                       `-- "y"
|-- ")"
`-- Block
    |-- "{"
    |-- Statement
    |   `-- UpdateStatement
    |       |-- UpdateExpression
    |       |   |-- UpdateOperand
    |       |   |   `-- Identifier
    |       |   |       |-- Alpha
    |       |   |       |   `-- Sm
    |       |   |       |       `-- "c"
    |       |   |       |-- Alpha
    |       |   |       |   `-- Sm
    |       |   |       |       `-- "o"
    |       |   |       |-- Alpha
    |       |   |       |   `-- Sm
    |       |   |       |       `-- "u"
    |       |   |       |-- Alpha
    |       |   |       |   `-- Sm
    |       |   |       |       `-- "n"
    |       |   |       `-- Alpha
    |       |   |           `-- Sm
    |       |   |               `-- "t"
    |       |   `-- UpdateOperator
    |       |       `-- "++"
    |       `-- ";"
    `-- "}"
```

**Rightmost parse tree**

```text
ConditionalStatement
|-- "if"
|-- "("
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Identifier
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "r"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "e"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "a"
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "d"
|                                               `-- Alpha
|                                                   `-- Sm
|                                                       `-- "y"
|-- ")"
`-- Block
    |-- "{"
    |-- Statement
    |   `-- UpdateStatement
    |       |-- UpdateExpression
    |       |   |-- UpdateOperand
    |       |   |   `-- Identifier
    |       |   |       |-- Alpha
    |       |   |       |   `-- Sm
    |       |   |       |       `-- "c"
    |       |   |       |-- Alpha
    |       |   |       |   `-- Sm
    |       |   |       |       `-- "o"
    |       |   |       |-- Alpha
    |       |   |       |   `-- Sm
    |       |   |       |       `-- "u"
    |       |   |       |-- Alpha
    |       |   |       |   `-- Sm
    |       |   |       |       `-- "n"
    |       |   |       `-- Alpha
    |       |   |           `-- Sm
    |       |   |               `-- "t"
    |       |   `-- UpdateOperator
    |       |       `-- "++"
    |       `-- ";"
    `-- "}"
```

##### B. `if-else` Statement with `then`

```sml
if (ok) then { print("Y"); } else { print("N"); }
```

**Applicable production**

`ConditionalStatement`, with `then` present and `ElseClause` selecting a `Block`.

**Leftmost derivation**

```text
ConditionalStatement
=> if ( Expression ) then Block ElseClause
=> if ( LogicalOrExpression ) then Block ElseClause
=> if ( LogicalAndExpression ) then Block ElseClause
=> if ( EqualityExpression ) then Block ElseClause
=> if ( RelationalExpression ) then Block ElseClause
=> if ( AdditiveExpression ) then Block ElseClause
=> if ( MultiplicativeExpression ) then Block ElseClause
=> if ( UnaryExpression ) then Block ElseClause
=> if ( PowerExpression ) then Block ElseClause
=> if ( PostfixExpression ) then Block ElseClause
=> if ( PrimaryExpression ) then Block ElseClause
=> if ( Identifier ) then Block ElseClause
=> if ( Alpha ( Alpha | Digits | "_" )* ) then Block ElseClause
=> if ( Sm ( Alpha | Digits | "_" )* ) then Block ElseClause
=> if (o ( Alpha | Digits | "_" )* ) then Block ElseClause
=> if (o Alpha ( Alpha | Digits | "_" )* ) then Block ElseClause
=> if (o Sm ( Alpha | Digits | "_" )* ) then Block ElseClause
=> if (ok ( Alpha | Digits | "_" )* ) then Block ElseClause
=> if (ok) then Block ElseClause
=> if (ok) then { Statement* } ElseClause
=> if (ok) then { Statement Statement* } ElseClause
=> if (ok) then { PrintStatement Statement* } ElseClause
=> if (ok) then { print( Expression ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( LogicalOrExpression ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( LogicalAndExpression ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( EqualityExpression ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( RelationalExpression ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( AdditiveExpression ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( MultiplicativeExpression ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( UnaryExpression ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( PowerExpression ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( PostfixExpression ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( PrimaryExpression ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( Literal ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( StringLiteral ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print( DoubleQuote StringCharacter* DoubleQuote ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print(" StringCharacter* DoubleQuote ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print(" StringCharacter StringCharacter* DoubleQuote ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print(" Character StringCharacter* DoubleQuote ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print(" Alpha StringCharacter* DoubleQuote ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print(" Cap StringCharacter* DoubleQuote ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print("Y StringCharacter* DoubleQuote ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print("Y DoubleQuote ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print("Y" ( "," Expression )* ); Statement* } ElseClause
=> if (ok) then { print("Y"); Statement* } ElseClause
=> if (ok) then { print("Y"); } ElseClause
=> if (ok) then { print("Y"); } else Block
=> if (ok) then { print("Y"); } else { Statement* }
=> if (ok) then { print("Y"); } else { Statement Statement* }
=> if (ok) then { print("Y"); } else { PrintStatement Statement* }
=> if (ok) then { print("Y"); } else { print( Expression ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( LogicalOrExpression ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( LogicalAndExpression ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( EqualityExpression ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( RelationalExpression ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( AdditiveExpression ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( MultiplicativeExpression ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( UnaryExpression ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( PowerExpression ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( PostfixExpression ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( PrimaryExpression ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( Literal ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( StringLiteral ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print( DoubleQuote StringCharacter* DoubleQuote ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print(" StringCharacter* DoubleQuote ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print(" StringCharacter StringCharacter* DoubleQuote ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print(" Character StringCharacter* DoubleQuote ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print(" Alpha StringCharacter* DoubleQuote ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print(" Cap StringCharacter* DoubleQuote ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print("N StringCharacter* DoubleQuote ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print("N DoubleQuote ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print("N" ( "," Expression )* ); Statement* }
=> if (ok) then { print("Y"); } else { print("N"); Statement* }
=> if (ok) then { print("Y"); } else { print("N"); }
```

**Rightmost derivation**

```text
ConditionalStatement
=> if ( Expression ) then Block ElseClause
=> if ( Expression ) then Block else Block
=> if ( Expression ) then Block else { Statement* }
=> if ( Expression ) then Block else { Statement* Statement }
=> if ( Expression ) then Block else { Statement* PrintStatement }
=> if ( Expression ) then Block else { Statement* print( Expression ( "," Expression )* ); }
=> if ( Expression ) then Block else { Statement* print( Expression ); }
=> if ( Expression ) then Block else { Statement* print( LogicalOrExpression ); }
=> if ( Expression ) then Block else { Statement* print( LogicalAndExpression ); }
=> if ( Expression ) then Block else { Statement* print( EqualityExpression ); }
=> if ( Expression ) then Block else { Statement* print( RelationalExpression ); }
=> if ( Expression ) then Block else { Statement* print( AdditiveExpression ); }
=> if ( Expression ) then Block else { Statement* print( MultiplicativeExpression ); }
=> if ( Expression ) then Block else { Statement* print( UnaryExpression ); }
=> if ( Expression ) then Block else { Statement* print( PowerExpression ); }
=> if ( Expression ) then Block else { Statement* print( PostfixExpression ); }
=> if ( Expression ) then Block else { Statement* print( PrimaryExpression ); }
=> if ( Expression ) then Block else { Statement* print( Literal ); }
=> if ( Expression ) then Block else { Statement* print( StringLiteral ); }
=> if ( Expression ) then Block else { Statement* print( DoubleQuote StringCharacter* DoubleQuote ); }
=> if ( Expression ) then Block else { Statement* print( DoubleQuote StringCharacter* "); }
=> if ( Expression ) then Block else { Statement* print( DoubleQuote StringCharacter* StringCharacter "); }
=> if ( Expression ) then Block else { Statement* print( DoubleQuote StringCharacter* Character "); }
=> if ( Expression ) then Block else { Statement* print( DoubleQuote StringCharacter* Alpha "); }
=> if ( Expression ) then Block else { Statement* print( DoubleQuote StringCharacter* Cap "); }
=> if ( Expression ) then Block else { Statement* print( DoubleQuote StringCharacter* N"); }
=> if ( Expression ) then Block else { Statement* print( DoubleQuote N"); }
=> if ( Expression ) then Block else { Statement* print("N"); }
=> if ( Expression ) then Block else { print("N"); }
=> if ( Expression ) then { Statement* } else { print("N"); }
=> if ( Expression ) then { Statement* Statement } else { print("N"); }
=> if ( Expression ) then { Statement* PrintStatement } else { print("N"); }
=> if ( Expression ) then { Statement* print( Expression ( "," Expression )* ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( Expression ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( LogicalOrExpression ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( LogicalAndExpression ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( EqualityExpression ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( RelationalExpression ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( AdditiveExpression ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( MultiplicativeExpression ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( UnaryExpression ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( PowerExpression ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( PostfixExpression ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( PrimaryExpression ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( Literal ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( StringLiteral ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( DoubleQuote StringCharacter* DoubleQuote ); } else { print("N"); }
=> if ( Expression ) then { Statement* print( DoubleQuote StringCharacter* "); } else { print("N"); }
=> if ( Expression ) then { Statement* print( DoubleQuote StringCharacter* StringCharacter "); } else { print("N"); }
=> if ( Expression ) then { Statement* print( DoubleQuote StringCharacter* Character "); } else { print("N"); }
=> if ( Expression ) then { Statement* print( DoubleQuote StringCharacter* Alpha "); } else { print("N"); }
=> if ( Expression ) then { Statement* print( DoubleQuote StringCharacter* Cap "); } else { print("N"); }
=> if ( Expression ) then { Statement* print( DoubleQuote StringCharacter* Y"); } else { print("N"); }
=> if ( Expression ) then { Statement* print( DoubleQuote Y"); } else { print("N"); }
=> if ( Expression ) then { Statement* print("Y"); } else { print("N"); }
=> if ( Expression ) then { print("Y"); } else { print("N"); }
=> if ( LogicalOrExpression ) then { print("Y"); } else { print("N"); }
=> if ( LogicalAndExpression ) then { print("Y"); } else { print("N"); }
=> if ( EqualityExpression ) then { print("Y"); } else { print("N"); }
=> if ( RelationalExpression ) then { print("Y"); } else { print("N"); }
=> if ( AdditiveExpression ) then { print("Y"); } else { print("N"); }
=> if ( MultiplicativeExpression ) then { print("Y"); } else { print("N"); }
=> if ( UnaryExpression ) then { print("Y"); } else { print("N"); }
=> if ( PowerExpression ) then { print("Y"); } else { print("N"); }
=> if ( PostfixExpression ) then { print("Y"); } else { print("N"); }
=> if ( PrimaryExpression ) then { print("Y"); } else { print("N"); }
=> if ( Identifier ) then { print("Y"); } else { print("N"); }
=> if ( Alpha ( Alpha | Digits | "_" )* ) then { print("Y"); } else { print("N"); }
=> if ( Alpha ( Alpha | Digits | "_" )* Alpha ) then { print("Y"); } else { print("N"); }
=> if ( Alpha ( Alpha | Digits | "_" )* Sm ) then { print("Y"); } else { print("N"); }
=> if ( Alpha ( Alpha | Digits | "_" )* k) then { print("Y"); } else { print("N"); }
=> if ( Alpha k) then { print("Y"); } else { print("N"); }
=> if ( Sm k) then { print("Y"); } else { print("N"); }
=> if (ok) then { print("Y"); } else { print("N"); }
```

**Leftmost parse tree**

```text
ConditionalStatement
|-- "if"
|-- "("
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Identifier
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "o"
|                                               `-- Alpha
|                                                   `-- Sm
|                                                       `-- "k"
|-- ")"
|-- "then"
|-- Block
|   |-- "{"
|   |-- Statement
|   |   `-- PrintStatement
|   |       |-- "print"
|   |       |-- "("
|   |       |-- Expression
|   |       |   `-- LogicalOrExpression
|   |       |       `-- LogicalAndExpression
|   |       |           `-- EqualityExpression
|   |       |               `-- RelationalExpression
|   |       |                   `-- AdditiveExpression
|   |       |                       `-- MultiplicativeExpression
|   |       |                           `-- UnaryExpression
|   |       |                               `-- PowerExpression
|   |       |                                   `-- PostfixExpression
|   |       |                                       `-- PrimaryExpression
|   |       |                                           `-- Literal
|   |       |                                               `-- StringLiteral
|   |       |                                                   |-- DoubleQuote
|   |       |                                                   |   `-- """
|   |       |                                                   |-- StringCharacter
|   |       |                                                   |   `-- Character
|   |       |                                                   |       `-- Alpha
|   |       |                                                   |           `-- Cap
|   |       |                                                   |               `-- "Y"
|   |       |                                                   `-- DoubleQuote
|   |       |                                                       `-- """
|   |       |-- ")"
|   |       `-- ";"
|   `-- "}"
`-- ElseClause
    |-- "else"
    `-- Block
        |-- "{"
        |-- Statement
        |   `-- PrintStatement
        |       |-- "print"
        |       |-- "("
        |       |-- Expression
        |       |   `-- LogicalOrExpression
        |       |       `-- LogicalAndExpression
        |       |           `-- EqualityExpression
        |       |               `-- RelationalExpression
        |       |                   `-- AdditiveExpression
        |       |                       `-- MultiplicativeExpression
        |       |                           `-- UnaryExpression
        |       |                               `-- PowerExpression
        |       |                                   `-- PostfixExpression
        |       |                                       `-- PrimaryExpression
        |       |                                           `-- Literal
        |       |                                               `-- StringLiteral
        |       |                                                   |-- DoubleQuote
        |       |                                                   |   `-- """
        |       |                                                   |-- StringCharacter
        |       |                                                   |   `-- Character
        |       |                                                   |       `-- Alpha
        |       |                                                   |           `-- Cap
        |       |                                                   |               `-- "N"
        |       |                                                   `-- DoubleQuote
        |       |                                                       `-- """
        |       |-- ")"
        |       `-- ";"
        `-- "}"
```

**Rightmost parse tree**

```text
ConditionalStatement
|-- "if"
|-- "("
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Identifier
|                                               |-- Alpha
|                                               |   `-- Sm
|                                               |       `-- "o"
|                                               `-- Alpha
|                                                   `-- Sm
|                                                       `-- "k"
|-- ")"
|-- "then"
|-- Block
|   |-- "{"
|   |-- Statement
|   |   `-- PrintStatement
|   |       |-- "print"
|   |       |-- "("
|   |       |-- Expression
|   |       |   `-- LogicalOrExpression
|   |       |       `-- LogicalAndExpression
|   |       |           `-- EqualityExpression
|   |       |               `-- RelationalExpression
|   |       |                   `-- AdditiveExpression
|   |       |                       `-- MultiplicativeExpression
|   |       |                           `-- UnaryExpression
|   |       |                               `-- PowerExpression
|   |       |                                   `-- PostfixExpression
|   |       |                                       `-- PrimaryExpression
|   |       |                                           `-- Literal
|   |       |                                               `-- StringLiteral
|   |       |                                                   |-- DoubleQuote
|   |       |                                                   |   `-- """
|   |       |                                                   |-- StringCharacter
|   |       |                                                   |   `-- Character
|   |       |                                                   |       `-- Alpha
|   |       |                                                   |           `-- Cap
|   |       |                                                   |               `-- "Y"
|   |       |                                                   `-- DoubleQuote
|   |       |                                                       `-- """
|   |       |-- ")"
|   |       `-- ";"
|   `-- "}"
`-- ElseClause
    |-- "else"
    `-- Block
        |-- "{"
        |-- Statement
        |   `-- PrintStatement
        |       |-- "print"
        |       |-- "("
        |       |-- Expression
        |       |   `-- LogicalOrExpression
        |       |       `-- LogicalAndExpression
        |       |           `-- EqualityExpression
        |       |               `-- RelationalExpression
        |       |                   `-- AdditiveExpression
        |       |                       `-- MultiplicativeExpression
        |       |                           `-- UnaryExpression
        |       |                               `-- PowerExpression
        |       |                                   `-- PostfixExpression
        |       |                                       `-- PrimaryExpression
        |       |                                           `-- Literal
        |       |                                               `-- StringLiteral
        |       |                                                   |-- DoubleQuote
        |       |                                                   |   `-- """
        |       |                                                   |-- StringCharacter
        |       |                                                   |   `-- Character
        |       |                                                   |       `-- Alpha
        |       |                                                   |           `-- Cap
        |       |                                                   |               `-- "N"
        |       |                                                   `-- DoubleQuote
        |       |                                                       `-- """
        |       |-- ")"
        |       `-- ";"
        `-- "}"
```

##### C. `else if` Chain without a Final `else`

```sml
if (a) { x = false; } else if (b) { x = true; }
```

**Applicable production**

`ConditionalStatement`, with `ElseClause` selecting another conditional; neither conditional uses `then`, and the second has no `else`.

**Leftmost derivation**

```text
ConditionalStatement
=> if ( Expression ) Block ElseClause
=> if ( LogicalOrExpression ) Block ElseClause
=> if ( LogicalAndExpression ) Block ElseClause
=> if ( EqualityExpression ) Block ElseClause
=> if ( RelationalExpression ) Block ElseClause
=> if ( AdditiveExpression ) Block ElseClause
=> if ( MultiplicativeExpression ) Block ElseClause
=> if ( UnaryExpression ) Block ElseClause
=> if ( PowerExpression ) Block ElseClause
=> if ( PostfixExpression ) Block ElseClause
=> if ( PrimaryExpression ) Block ElseClause
=> if ( Identifier ) Block ElseClause
=> if ( Alpha ( Alpha | Digits | "_" )* ) Block ElseClause
=> if ( Sm ( Alpha | Digits | "_" )* ) Block ElseClause
=> if (a ( Alpha | Digits | "_" )* ) Block ElseClause
=> if (a) Block ElseClause
=> if (a) { Statement* } ElseClause
=> if (a) { Statement Statement* } ElseClause
=> if (a) { AssignmentStatement Statement* } ElseClause
=> if (a) { Assignment ; Statement* } ElseClause
=> if (a) { Identifier = Expression ; Statement* } ElseClause
=> if (a) { Alpha ( Alpha | Digits | "_" )* = Expression ; Statement* } ElseClause
=> if (a) { Sm ( Alpha | Digits | "_" )* = Expression ; Statement* } ElseClause
=> if (a) { x ( Alpha | Digits | "_" )* = Expression ; Statement* } ElseClause
=> if (a) { x = Expression ; Statement* } ElseClause
=> if (a) { x = LogicalOrExpression ; Statement* } ElseClause
=> if (a) { x = LogicalAndExpression ; Statement* } ElseClause
=> if (a) { x = EqualityExpression ; Statement* } ElseClause
=> if (a) { x = RelationalExpression ; Statement* } ElseClause
=> if (a) { x = AdditiveExpression ; Statement* } ElseClause
=> if (a) { x = MultiplicativeExpression ; Statement* } ElseClause
=> if (a) { x = UnaryExpression ; Statement* } ElseClause
=> if (a) { x = PowerExpression ; Statement* } ElseClause
=> if (a) { x = PostfixExpression ; Statement* } ElseClause
=> if (a) { x = PrimaryExpression ; Statement* } ElseClause
=> if (a) { x = Literal ; Statement* } ElseClause
=> if (a) { x = BooleanLiteral ; Statement* } ElseClause
=> if (a) { x = false; Statement* } ElseClause
=> if (a) { x = false; } ElseClause
=> if (a) { x = false; } else ConditionalStatement
=> if (a) { x = false; } else if ( Expression ) Block
=> if (a) { x = false; } else if ( LogicalOrExpression ) Block
=> if (a) { x = false; } else if ( LogicalAndExpression ) Block
=> if (a) { x = false; } else if ( EqualityExpression ) Block
=> if (a) { x = false; } else if ( RelationalExpression ) Block
=> if (a) { x = false; } else if ( AdditiveExpression ) Block
=> if (a) { x = false; } else if ( MultiplicativeExpression ) Block
=> if (a) { x = false; } else if ( UnaryExpression ) Block
=> if (a) { x = false; } else if ( PowerExpression ) Block
=> if (a) { x = false; } else if ( PostfixExpression ) Block
=> if (a) { x = false; } else if ( PrimaryExpression ) Block
=> if (a) { x = false; } else if ( Identifier ) Block
=> if (a) { x = false; } else if ( Alpha ( Alpha | Digits | "_" )* ) Block
=> if (a) { x = false; } else if ( Sm ( Alpha | Digits | "_" )* ) Block
=> if (a) { x = false; } else if (b ( Alpha | Digits | "_" )* ) Block
=> if (a) { x = false; } else if (b) Block
=> if (a) { x = false; } else if (b) { Statement* }
=> if (a) { x = false; } else if (b) { Statement Statement* }
=> if (a) { x = false; } else if (b) { AssignmentStatement Statement* }
=> if (a) { x = false; } else if (b) { Assignment ; Statement* }
=> if (a) { x = false; } else if (b) { Identifier = Expression ; Statement* }
=> if (a) { x = false; } else if (b) { Alpha ( Alpha | Digits | "_" )* = Expression ; Statement* }
=> if (a) { x = false; } else if (b) { Sm ( Alpha | Digits | "_" )* = Expression ; Statement* }
=> if (a) { x = false; } else if (b) { x ( Alpha | Digits | "_" )* = Expression ; Statement* }
=> if (a) { x = false; } else if (b) { x = Expression ; Statement* }
=> if (a) { x = false; } else if (b) { x = LogicalOrExpression ; Statement* }
=> if (a) { x = false; } else if (b) { x = LogicalAndExpression ; Statement* }
=> if (a) { x = false; } else if (b) { x = EqualityExpression ; Statement* }
=> if (a) { x = false; } else if (b) { x = RelationalExpression ; Statement* }
=> if (a) { x = false; } else if (b) { x = AdditiveExpression ; Statement* }
=> if (a) { x = false; } else if (b) { x = MultiplicativeExpression ; Statement* }
=> if (a) { x = false; } else if (b) { x = UnaryExpression ; Statement* }
=> if (a) { x = false; } else if (b) { x = PowerExpression ; Statement* }
=> if (a) { x = false; } else if (b) { x = PostfixExpression ; Statement* }
=> if (a) { x = false; } else if (b) { x = PrimaryExpression ; Statement* }
=> if (a) { x = false; } else if (b) { x = Literal ; Statement* }
=> if (a) { x = false; } else if (b) { x = BooleanLiteral ; Statement* }
=> if (a) { x = false; } else if (b) { x = true; Statement* }
=> if (a) { x = false; } else if (b) { x = true; }
```

**Rightmost derivation**

```text
ConditionalStatement
=> if ( Expression ) Block ElseClause
=> if ( Expression ) Block else ConditionalStatement
=> if ( Expression ) Block else if ( Expression ) Block
=> if ( Expression ) Block else if ( Expression ) { Statement* }
=> if ( Expression ) Block else if ( Expression ) { Statement* Statement }
=> if ( Expression ) Block else if ( Expression ) { Statement* AssignmentStatement }
=> if ( Expression ) Block else if ( Expression ) { Statement* Assignment ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = Expression ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = LogicalOrExpression ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = LogicalAndExpression ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = EqualityExpression ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = RelationalExpression ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = AdditiveExpression ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = MultiplicativeExpression ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = UnaryExpression ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = PowerExpression ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = PostfixExpression ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = PrimaryExpression ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = Literal ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = BooleanLiteral ; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Identifier = true; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* = true; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Alpha = true; }
=> if ( Expression ) Block else if ( Expression ) { Statement* Sm = true; }
=> if ( Expression ) Block else if ( Expression ) { Statement* x = true; }
=> if ( Expression ) Block else if ( Expression ) { x = true; }
=> if ( Expression ) Block else if ( LogicalOrExpression ) { x = true; }
=> if ( Expression ) Block else if ( LogicalAndExpression ) { x = true; }
=> if ( Expression ) Block else if ( EqualityExpression ) { x = true; }
=> if ( Expression ) Block else if ( RelationalExpression ) { x = true; }
=> if ( Expression ) Block else if ( AdditiveExpression ) { x = true; }
=> if ( Expression ) Block else if ( MultiplicativeExpression ) { x = true; }
=> if ( Expression ) Block else if ( UnaryExpression ) { x = true; }
=> if ( Expression ) Block else if ( PowerExpression ) { x = true; }
=> if ( Expression ) Block else if ( PostfixExpression ) { x = true; }
=> if ( Expression ) Block else if ( PrimaryExpression ) { x = true; }
=> if ( Expression ) Block else if ( Identifier ) { x = true; }
=> if ( Expression ) Block else if ( Alpha ( Alpha | Digits | "_" )* ) { x = true; }
=> if ( Expression ) Block else if ( Alpha ) { x = true; }
=> if ( Expression ) Block else if ( Sm ) { x = true; }
=> if ( Expression ) Block else if (b) { x = true; }
=> if ( Expression ) { Statement* } else if (b) { x = true; }
=> if ( Expression ) { Statement* Statement } else if (b) { x = true; }
=> if ( Expression ) { Statement* AssignmentStatement } else if (b) { x = true; }
=> if ( Expression ) { Statement* Assignment ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = Expression ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = LogicalOrExpression ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = LogicalAndExpression ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = EqualityExpression ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = RelationalExpression ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = AdditiveExpression ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = MultiplicativeExpression ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = UnaryExpression ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = PowerExpression ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = PostfixExpression ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = PrimaryExpression ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = Literal ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = BooleanLiteral ; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Identifier = false; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Alpha ( Alpha | Digits | "_" )* = false; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Alpha = false; } else if (b) { x = true; }
=> if ( Expression ) { Statement* Sm = false; } else if (b) { x = true; }
=> if ( Expression ) { Statement* x = false; } else if (b) { x = true; }
=> if ( Expression ) { x = false; } else if (b) { x = true; }
=> if ( LogicalOrExpression ) { x = false; } else if (b) { x = true; }
=> if ( LogicalAndExpression ) { x = false; } else if (b) { x = true; }
=> if ( EqualityExpression ) { x = false; } else if (b) { x = true; }
=> if ( RelationalExpression ) { x = false; } else if (b) { x = true; }
=> if ( AdditiveExpression ) { x = false; } else if (b) { x = true; }
=> if ( MultiplicativeExpression ) { x = false; } else if (b) { x = true; }
=> if ( UnaryExpression ) { x = false; } else if (b) { x = true; }
=> if ( PowerExpression ) { x = false; } else if (b) { x = true; }
=> if ( PostfixExpression ) { x = false; } else if (b) { x = true; }
=> if ( PrimaryExpression ) { x = false; } else if (b) { x = true; }
=> if ( Identifier ) { x = false; } else if (b) { x = true; }
=> if ( Alpha ( Alpha | Digits | "_" )* ) { x = false; } else if (b) { x = true; }
=> if ( Alpha ) { x = false; } else if (b) { x = true; }
=> if ( Sm ) { x = false; } else if (b) { x = true; }
=> if (a) { x = false; } else if (b) { x = true; }
```

**Leftmost parse tree**

```text
ConditionalStatement
|-- "if"
|-- "("
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Identifier
|                                               `-- Alpha
|                                                   `-- Sm
|                                                       `-- "a"
|-- ")"
|-- Block
|   |-- "{"
|   |-- Statement
|   |   `-- AssignmentStatement
|   |       |-- Assignment
|   |       |   |-- Identifier
|   |       |   |   `-- Alpha
|   |       |   |       `-- Sm
|   |       |   |           `-- "x"
|   |       |   |-- "="
|   |       |   `-- Expression
|   |       |       `-- LogicalOrExpression
|   |       |           `-- LogicalAndExpression
|   |       |               `-- EqualityExpression
|   |       |                   `-- RelationalExpression
|   |       |                       `-- AdditiveExpression
|   |       |                           `-- MultiplicativeExpression
|   |       |                               `-- UnaryExpression
|   |       |                                   `-- PowerExpression
|   |       |                                       `-- PostfixExpression
|   |       |                                           `-- PrimaryExpression
|   |       |                                               `-- Literal
|   |       |                                                   `-- BooleanLiteral
|   |       |                                                       `-- "false"
|   |       `-- ";"
|   `-- "}"
`-- ElseClause
    |-- "else"
    `-- ConditionalStatement
        |-- "if"
        |-- "("
        |-- Expression
        |   `-- LogicalOrExpression
        |       `-- LogicalAndExpression
        |           `-- EqualityExpression
        |               `-- RelationalExpression
        |                   `-- AdditiveExpression
        |                       `-- MultiplicativeExpression
        |                           `-- UnaryExpression
        |                               `-- PowerExpression
        |                                   `-- PostfixExpression
        |                                       `-- PrimaryExpression
        |                                           `-- Identifier
        |                                               `-- Alpha
        |                                                   `-- Sm
        |                                                       `-- "b"
        |-- ")"
        `-- Block
            |-- "{"
            |-- Statement
            |   `-- AssignmentStatement
            |       |-- Assignment
            |       |   |-- Identifier
            |       |   |   `-- Alpha
            |       |   |       `-- Sm
            |       |   |           `-- "x"
            |       |   |-- "="
            |       |   `-- Expression
            |       |       `-- LogicalOrExpression
            |       |           `-- LogicalAndExpression
            |       |               `-- EqualityExpression
            |       |                   `-- RelationalExpression
            |       |                       `-- AdditiveExpression
            |       |                           `-- MultiplicativeExpression
            |       |                               `-- UnaryExpression
            |       |                                   `-- PowerExpression
            |       |                                       `-- PostfixExpression
            |       |                                           `-- PrimaryExpression
            |       |                                               `-- Literal
            |       |                                                   `-- BooleanLiteral
            |       |                                                       `-- "true"
            |       `-- ";"
            `-- "}"
```

**Rightmost parse tree**

```text
ConditionalStatement
|-- "if"
|-- "("
|-- Expression
|   `-- LogicalOrExpression
|       `-- LogicalAndExpression
|           `-- EqualityExpression
|               `-- RelationalExpression
|                   `-- AdditiveExpression
|                       `-- MultiplicativeExpression
|                           `-- UnaryExpression
|                               `-- PowerExpression
|                                   `-- PostfixExpression
|                                       `-- PrimaryExpression
|                                           `-- Identifier
|                                               `-- Alpha
|                                                   `-- Sm
|                                                       `-- "a"
|-- ")"
|-- Block
|   |-- "{"
|   |-- Statement
|   |   `-- AssignmentStatement
|   |       |-- Assignment
|   |       |   |-- Identifier
|   |       |   |   `-- Alpha
|   |       |   |       `-- Sm
|   |       |   |           `-- "x"
|   |       |   |-- "="
|   |       |   `-- Expression
|   |       |       `-- LogicalOrExpression
|   |       |           `-- LogicalAndExpression
|   |       |               `-- EqualityExpression
|   |       |                   `-- RelationalExpression
|   |       |                       `-- AdditiveExpression
|   |       |                           `-- MultiplicativeExpression
|   |       |                               `-- UnaryExpression
|   |       |                                   `-- PowerExpression
|   |       |                                       `-- PostfixExpression
|   |       |                                           `-- PrimaryExpression
|   |       |                                               `-- Literal
|   |       |                                                   `-- BooleanLiteral
|   |       |                                                       `-- "false"
|   |       `-- ";"
|   `-- "}"
`-- ElseClause
    |-- "else"
    `-- ConditionalStatement
        |-- "if"
        |-- "("
        |-- Expression
        |   `-- LogicalOrExpression
        |       `-- LogicalAndExpression
        |           `-- EqualityExpression
        |               `-- RelationalExpression
        |                   `-- AdditiveExpression
        |                       `-- MultiplicativeExpression
        |                           `-- UnaryExpression
        |                               `-- PowerExpression
        |                                   `-- PostfixExpression
        |                                       `-- PrimaryExpression
        |                                           `-- Identifier
        |                                               `-- Alpha
        |                                                   `-- Sm
        |                                                       `-- "b"
        |-- ")"
        `-- Block
            |-- "{"
            |-- Statement
            |   `-- AssignmentStatement
            |       |-- Assignment
            |       |   |-- Identifier
            |       |   |   `-- Alpha
            |       |   |       `-- Sm
            |       |   |           `-- "x"
            |       |   |-- "="
            |       |   `-- Expression
            |       |       `-- LogicalOrExpression
            |       |           `-- LogicalAndExpression
            |       |               `-- EqualityExpression
            |       |                   `-- RelationalExpression
            |       |                       `-- AdditiveExpression
            |       |                           `-- MultiplicativeExpression
            |       |                               `-- UnaryExpression
            |       |                                   `-- PowerExpression
            |       |                                       `-- PostfixExpression
            |       |                                           `-- PrimaryExpression
            |       |                                               `-- Literal
            |       |                                                   `-- BooleanLiteral
            |       |                                                       `-- "true"
            |       `-- ";"
            `-- "}"
```

**Semantic checks:** Whether the condition produces a Boolean value is outside syntax analysis. A statement such as `if (5m) { print("Yes"); }` is grammatically correct but invalid under SML's proposed type rules.

### 3.4. Iterative and Loop-Control Statements

#### 3.4.1. Productions

```ebnf
IterativeStatement ::= WhileStatement | ForStatement

WhileStatement ::= "while" "(" Expression ")" [ "do" ] Block

ForStatement ::= "for" "(" ForInitialization ";" Expression ";" ForUpdate ")" [ "do" ] Block

ForInitialization ::= VariableDeclaration

ForUpdate ::= Assignment | UpdateExpression

LoopControlStatement ::= "break" ";" | "continue" ";"
```

`VariableDeclaration` is defined in 3.1.1, while `Assignment` and `UpdateExpression` are defined in 3.1.3.

#### 3.4.2. The `while` Loop

A `while` loop needs a parenthesized condition and a block. The noise word `do` is optional.

```sml
while (fuel > 0kg) do {
    print("Fuel left: ", fuel);
    fuel -= 1kg;
}
```

#### 3.4.3. The `for` Loop

The header of a `for` loop has three parts, all required and separated by exactly two semicolons:

1. an initialization, written as a `let` declaration;
2. a condition, written as an expression; and
3. an update, written as an assignment or an increment or decrement.

The update is not followed by a semicolon. As with `while`, `do` is optional and braces are required.

```sml
for (let i: int = 0; i < 3; i++) {
    print(i);
}
```

```sml
for (let span: [m] = 0m; span < 10m; span += 2m) do {
    print(span);
}
```

#### 3.4.4. Loop-Control Statements

`break;` ends the nearest enclosing loop, and `continue;` moves on to its next iteration. Each is a single keyword followed by a semicolon. SML has no labeled forms, so no name or value may follow the keyword.

```sml
for (let i: int = 0; i < 10; i++) {
    if (i == 3) { continue; }
    if (i == 7) { break; }
    print(i);
}
```

SML allows these statements only inside loops. They may be placed within a conditional that is itself inside a loop, as above. The productions in this chapter, however, list `LoopControlStatement` as an ordinary `Statement` and do not track whether it is inside a loop. Enforcing the restriction therefore needs a check on the surrounding context in addition to matching these productions.

#### 3.4.5. Invalid Examples

```sml
while fuel > 0kg { fuel -= 1kg; }                       // parentheses are missing
while (fuel > 0kg) fuel -= 1kg;                         // braces are missing
while (fuel > 0kg) then { fuel -= 1kg; }                // then belongs to if, not loops
for (i < 3) { print(i); }                               // two header parts are missing
for (;;) { print("Again"); }                            // header parts cannot be empty
for (let i: int = 0, i < 3, i++) { print(i); }          // semicolons, not commas, separate parts
for (let i: int = 0; i < 3; i++;) { print(i); }         // no semicolon follows the update
for (i = 0; i < 3; i++) { print(i); }                   // initialization must begin with let
while (ready) { break }                                 // the semicolon is missing
while (ready) { break outer; }                          // labels are not supported
```

#### 3.4.6. Worked Examples

##### A. `while` Loop with `break`

```sml
while (ready) { break; }
```

**Applicable production**

`IterativeStatement` selecting `WhileStatement`, with `do` omitted and one loop-control statement.

**Leftmost derivation**

```text
IterativeStatement
=> WhileStatement
=> while ( Expression ) Block
=> while ( LogicalOrExpression ) Block
=> while ( LogicalAndExpression ) Block
=> while ( EqualityExpression ) Block
=> while ( RelationalExpression ) Block
=> while ( AdditiveExpression ) Block
=> while ( MultiplicativeExpression ) Block
=> while ( UnaryExpression ) Block
=> while ( PowerExpression ) Block
=> while ( PostfixExpression ) Block
=> while ( PrimaryExpression ) Block
=> while ( Identifier ) Block
=> while ( Alpha ( Alpha | Digits | "_" )* ) Block
=> while ( Sm ( Alpha | Digits | "_" )* ) Block
=> while (r ( Alpha | Digits | "_" )* ) Block
=> while (r Alpha ( Alpha | Digits | "_" )* ) Block
=> while (r Sm ( Alpha | Digits | "_" )* ) Block
=> while (re ( Alpha | Digits | "_" )* ) Block
=> while (re Alpha ( Alpha | Digits | "_" )* ) Block
=> while (re Sm ( Alpha | Digits | "_" )* ) Block
=> while (rea ( Alpha | Digits | "_" )* ) Block
=> while (rea Alpha ( Alpha | Digits | "_" )* ) Block
=> while (rea Sm ( Alpha | Digits | "_" )* ) Block
=> while (read ( Alpha | Digits | "_" )* ) Block
=> while (read Alpha ( Alpha | Digits | "_" )* ) Block
=> while (read Sm ( Alpha | Digits | "_" )* ) Block
=> while (ready ( Alpha | Digits | "_" )* ) Block
=> while (ready) Block
=> while (ready) { Statement* }
=> while (ready) { Statement Statement* }
=> while (ready) { LoopControlStatement Statement* }
=> while (ready) { break; Statement* }
=> while (ready) { break; }
```

**Rightmost derivation**

```text
IterativeStatement
=> WhileStatement
=> while ( Expression ) Block
=> while ( Expression ) { Statement* }
=> while ( Expression ) { Statement* Statement }
=> while ( Expression ) { Statement* LoopControlStatement }
=> while ( Expression ) { Statement* break; }
=> while ( Expression ) { break; }
=> while ( LogicalOrExpression ) { break; }
=> while ( LogicalAndExpression ) { break; }
=> while ( EqualityExpression ) { break; }
=> while ( RelationalExpression ) { break; }
=> while ( AdditiveExpression ) { break; }
=> while ( MultiplicativeExpression ) { break; }
=> while ( UnaryExpression ) { break; }
=> while ( PowerExpression ) { break; }
=> while ( PostfixExpression ) { break; }
=> while ( PrimaryExpression ) { break; }
=> while ( Identifier ) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* ) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* Alpha ) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* Sm ) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* y) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* Alpha y) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* Sm y) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* dy) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* Alpha dy) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* Sm dy) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* ady) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* Alpha ady) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* Sm ady) { break; }
=> while ( Alpha ( Alpha | Digits | "_" )* eady) { break; }
=> while ( Alpha eady) { break; }
=> while ( Sm eady) { break; }
=> while (ready) { break; }
```

**Leftmost parse tree**

```text
IterativeStatement
`-- WhileStatement
    |-- "while"
    |-- "("
    |-- Expression
    |   `-- LogicalOrExpression
    |       `-- LogicalAndExpression
    |           `-- EqualityExpression
    |               `-- RelationalExpression
    |                   `-- AdditiveExpression
    |                       `-- MultiplicativeExpression
    |                           `-- UnaryExpression
    |                               `-- PowerExpression
    |                                   `-- PostfixExpression
    |                                       `-- PrimaryExpression
    |                                           `-- Identifier
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "r"
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "e"
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "a"
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "d"
    |                                               `-- Alpha
    |                                                   `-- Sm
    |                                                       `-- "y"
    |-- ")"
    `-- Block
        |-- "{"
        |-- Statement
        |   `-- LoopControlStatement
        |       |-- "break"
        |       `-- ";"
        `-- "}"
```

**Rightmost parse tree**

```text
IterativeStatement
`-- WhileStatement
    |-- "while"
    |-- "("
    |-- Expression
    |   `-- LogicalOrExpression
    |       `-- LogicalAndExpression
    |           `-- EqualityExpression
    |               `-- RelationalExpression
    |                   `-- AdditiveExpression
    |                       `-- MultiplicativeExpression
    |                           `-- UnaryExpression
    |                               `-- PowerExpression
    |                                   `-- PostfixExpression
    |                                       `-- PrimaryExpression
    |                                           `-- Identifier
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "r"
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "e"
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "a"
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "d"
    |                                               `-- Alpha
    |                                                   `-- Sm
    |                                                       `-- "y"
    |-- ")"
    `-- Block
        |-- "{"
        |-- Statement
        |   `-- LoopControlStatement
        |       |-- "break"
        |       `-- ";"
        `-- "}"
```

##### B. `while` Loop with `do` and Several Statements

```sml
while (ok) do { print(i); i--; }
```

**Applicable production**

`IterativeStatement` selecting `WhileStatement`, with `do` present and two statements in its block.

**Leftmost derivation**

```text
IterativeStatement
=> WhileStatement
=> while ( Expression ) do Block
=> while ( LogicalOrExpression ) do Block
=> while ( LogicalAndExpression ) do Block
=> while ( EqualityExpression ) do Block
=> while ( RelationalExpression ) do Block
=> while ( AdditiveExpression ) do Block
=> while ( MultiplicativeExpression ) do Block
=> while ( UnaryExpression ) do Block
=> while ( PowerExpression ) do Block
=> while ( PostfixExpression ) do Block
=> while ( PrimaryExpression ) do Block
=> while ( Identifier ) do Block
=> while ( Alpha ( Alpha | Digits | "_" )* ) do Block
=> while ( Sm ( Alpha | Digits | "_" )* ) do Block
=> while (o ( Alpha | Digits | "_" )* ) do Block
=> while (o Alpha ( Alpha | Digits | "_" )* ) do Block
=> while (o Sm ( Alpha | Digits | "_" )* ) do Block
=> while (ok ( Alpha | Digits | "_" )* ) do Block
=> while (ok) do Block
=> while (ok) do { Statement* }
=> while (ok) do { Statement Statement* }
=> while (ok) do { PrintStatement Statement* }
=> while (ok) do { print( Expression ( "," Expression )* ); Statement* }
=> while (ok) do { print( LogicalOrExpression ( "," Expression )* ); Statement* }
=> while (ok) do { print( LogicalAndExpression ( "," Expression )* ); Statement* }
=> while (ok) do { print( EqualityExpression ( "," Expression )* ); Statement* }
=> while (ok) do { print( RelationalExpression ( "," Expression )* ); Statement* }
=> while (ok) do { print( AdditiveExpression ( "," Expression )* ); Statement* }
=> while (ok) do { print( MultiplicativeExpression ( "," Expression )* ); Statement* }
=> while (ok) do { print( UnaryExpression ( "," Expression )* ); Statement* }
=> while (ok) do { print( PowerExpression ( "," Expression )* ); Statement* }
=> while (ok) do { print( PostfixExpression ( "," Expression )* ); Statement* }
=> while (ok) do { print( PrimaryExpression ( "," Expression )* ); Statement* }
=> while (ok) do { print( Identifier ( "," Expression )* ); Statement* }
=> while (ok) do { print( Alpha ( Alpha | Digits | "_" )* ( "," Expression )* ); Statement* }
=> while (ok) do { print( Sm ( Alpha | Digits | "_" )* ( "," Expression )* ); Statement* }
=> while (ok) do { print(i ( Alpha | Digits | "_" )* ( "," Expression )* ); Statement* }
=> while (ok) do { print(i ( "," Expression )* ); Statement* }
=> while (ok) do { print(i); Statement* }
=> while (ok) do { print(i); Statement Statement* }
=> while (ok) do { print(i); UpdateStatement Statement* }
=> while (ok) do { print(i); UpdateExpression ; Statement* }
=> while (ok) do { print(i); UpdateOperand UpdateOperator ; Statement* }
=> while (ok) do { print(i); Identifier UpdateOperator ; Statement* }
=> while (ok) do { print(i); Alpha ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> while (ok) do { print(i); Sm ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> while (ok) do { print(i); i ( Alpha | Digits | "_" )* UpdateOperator ; Statement* }
=> while (ok) do { print(i); i UpdateOperator ; Statement* }
=> while (ok) do { print(i); i--; Statement* }
=> while (ok) do { print(i); i--; }
```

**Rightmost derivation**

```text
IterativeStatement
=> WhileStatement
=> while ( Expression ) do Block
=> while ( Expression ) do { Statement* }
=> while ( Expression ) do { Statement* Statement }
=> while ( Expression ) do { Statement* UpdateStatement }
=> while ( Expression ) do { Statement* UpdateExpression ; }
=> while ( Expression ) do { Statement* UpdateOperand UpdateOperator ; }
=> while ( Expression ) do { Statement* UpdateOperand --; }
=> while ( Expression ) do { Statement* Identifier --; }
=> while ( Expression ) do { Statement* Alpha ( Alpha | Digits | "_" )* --; }
=> while ( Expression ) do { Statement* Alpha --; }
=> while ( Expression ) do { Statement* Sm --; }
=> while ( Expression ) do { Statement* i--; }
=> while ( Expression ) do { Statement* Statement i--; }
=> while ( Expression ) do { Statement* PrintStatement i--; }
=> while ( Expression ) do { Statement* print( Expression ( "," Expression )* ); i--; }
=> while ( Expression ) do { Statement* print( Expression ); i--; }
=> while ( Expression ) do { Statement* print( LogicalOrExpression ); i--; }
=> while ( Expression ) do { Statement* print( LogicalAndExpression ); i--; }
=> while ( Expression ) do { Statement* print( EqualityExpression ); i--; }
=> while ( Expression ) do { Statement* print( RelationalExpression ); i--; }
=> while ( Expression ) do { Statement* print( AdditiveExpression ); i--; }
=> while ( Expression ) do { Statement* print( MultiplicativeExpression ); i--; }
=> while ( Expression ) do { Statement* print( UnaryExpression ); i--; }
=> while ( Expression ) do { Statement* print( PowerExpression ); i--; }
=> while ( Expression ) do { Statement* print( PostfixExpression ); i--; }
=> while ( Expression ) do { Statement* print( PrimaryExpression ); i--; }
=> while ( Expression ) do { Statement* print( Identifier ); i--; }
=> while ( Expression ) do { Statement* print( Alpha ( Alpha | Digits | "_" )* ); i--; }
=> while ( Expression ) do { Statement* print( Alpha ); i--; }
=> while ( Expression ) do { Statement* print( Sm ); i--; }
=> while ( Expression ) do { Statement* print(i); i--; }
=> while ( Expression ) do { print(i); i--; }
=> while ( LogicalOrExpression ) do { print(i); i--; }
=> while ( LogicalAndExpression ) do { print(i); i--; }
=> while ( EqualityExpression ) do { print(i); i--; }
=> while ( RelationalExpression ) do { print(i); i--; }
=> while ( AdditiveExpression ) do { print(i); i--; }
=> while ( MultiplicativeExpression ) do { print(i); i--; }
=> while ( UnaryExpression ) do { print(i); i--; }
=> while ( PowerExpression ) do { print(i); i--; }
=> while ( PostfixExpression ) do { print(i); i--; }
=> while ( PrimaryExpression ) do { print(i); i--; }
=> while ( Identifier ) do { print(i); i--; }
=> while ( Alpha ( Alpha | Digits | "_" )* ) do { print(i); i--; }
=> while ( Alpha ( Alpha | Digits | "_" )* Alpha ) do { print(i); i--; }
=> while ( Alpha ( Alpha | Digits | "_" )* Sm ) do { print(i); i--; }
=> while ( Alpha ( Alpha | Digits | "_" )* k) do { print(i); i--; }
=> while ( Alpha k) do { print(i); i--; }
=> while ( Sm k) do { print(i); i--; }
=> while (ok) do { print(i); i--; }
```

**Leftmost parse tree**

```text
IterativeStatement
`-- WhileStatement
    |-- "while"
    |-- "("
    |-- Expression
    |   `-- LogicalOrExpression
    |       `-- LogicalAndExpression
    |           `-- EqualityExpression
    |               `-- RelationalExpression
    |                   `-- AdditiveExpression
    |                       `-- MultiplicativeExpression
    |                           `-- UnaryExpression
    |                               `-- PowerExpression
    |                                   `-- PostfixExpression
    |                                       `-- PrimaryExpression
    |                                           `-- Identifier
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "o"
    |                                               `-- Alpha
    |                                                   `-- Sm
    |                                                       `-- "k"
    |-- ")"
    |-- "do"
    `-- Block
        |-- "{"
        |-- Statement
        |   `-- PrintStatement
        |       |-- "print"
        |       |-- "("
        |       |-- Expression
        |       |   `-- LogicalOrExpression
        |       |       `-- LogicalAndExpression
        |       |           `-- EqualityExpression
        |       |               `-- RelationalExpression
        |       |                   `-- AdditiveExpression
        |       |                       `-- MultiplicativeExpression
        |       |                           `-- UnaryExpression
        |       |                               `-- PowerExpression
        |       |                                   `-- PostfixExpression
        |       |                                       `-- PrimaryExpression
        |       |                                           `-- Identifier
        |       |                                               `-- Alpha
        |       |                                                   `-- Sm
        |       |                                                       `-- "i"
        |       |-- ")"
        |       `-- ";"
        |-- Statement
        |   `-- UpdateStatement
        |       |-- UpdateExpression
        |       |   |-- UpdateOperand
        |       |   |   `-- Identifier
        |       |   |       `-- Alpha
        |       |   |           `-- Sm
        |       |   |               `-- "i"
        |       |   `-- UpdateOperator
        |       |       `-- "--"
        |       `-- ";"
        `-- "}"
```

**Rightmost parse tree**

```text
IterativeStatement
`-- WhileStatement
    |-- "while"
    |-- "("
    |-- Expression
    |   `-- LogicalOrExpression
    |       `-- LogicalAndExpression
    |           `-- EqualityExpression
    |               `-- RelationalExpression
    |                   `-- AdditiveExpression
    |                       `-- MultiplicativeExpression
    |                           `-- UnaryExpression
    |                               `-- PowerExpression
    |                                   `-- PostfixExpression
    |                                       `-- PrimaryExpression
    |                                           `-- Identifier
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "o"
    |                                               `-- Alpha
    |                                                   `-- Sm
    |                                                       `-- "k"
    |-- ")"
    |-- "do"
    `-- Block
        |-- "{"
        |-- Statement
        |   `-- PrintStatement
        |       |-- "print"
        |       |-- "("
        |       |-- Expression
        |       |   `-- LogicalOrExpression
        |       |       `-- LogicalAndExpression
        |       |           `-- EqualityExpression
        |       |               `-- RelationalExpression
        |       |                   `-- AdditiveExpression
        |       |                       `-- MultiplicativeExpression
        |       |                           `-- UnaryExpression
        |       |                               `-- PowerExpression
        |       |                                   `-- PostfixExpression
        |       |                                       `-- PrimaryExpression
        |       |                                           `-- Identifier
        |       |                                               `-- Alpha
        |       |                                                   `-- Sm
        |       |                                                       `-- "i"
        |       |-- ")"
        |       `-- ";"
        |-- Statement
        |   `-- UpdateStatement
        |       |-- UpdateExpression
        |       |   |-- UpdateOperand
        |       |   |   `-- Identifier
        |       |   |       `-- Alpha
        |       |   |           `-- Sm
        |       |   |               `-- "i"
        |       |   `-- UpdateOperator
        |       |       `-- "--"
        |       `-- ";"
        `-- "}"
```

##### C. `for` Loop with a Compound-Assignment Update

```sml
for (let i: int = 0; ok; i += 1) { print(i); }
```

**Applicable production**

`IterativeStatement` selecting `ForStatement`; initialization uses `VariableDeclaration`, and `ForUpdate` selects a compound assignment.

**Leftmost derivation**

```text
IterativeStatement
=> ForStatement
=> for ( ForInitialization ; Expression ; ForUpdate ) Block
=> for ( VariableDeclaration ; Expression ; ForUpdate ) Block
=> for (let Identifier : Annotation = Initializer ; Expression ; ForUpdate ) Block
=> for (let Alpha ( Alpha | Digits | "_" )* : Annotation = Initializer ; Expression ; ForUpdate ) Block
=> for (let Sm ( Alpha | Digits | "_" )* : Annotation = Initializer ; Expression ; ForUpdate ) Block
=> for (let i ( Alpha | Digits | "_" )* : Annotation = Initializer ; Expression ; ForUpdate ) Block
=> for (let i: Annotation = Initializer ; Expression ; ForUpdate ) Block
=> for (let i: PrimitiveType = Initializer ; Expression ; ForUpdate ) Block
=> for (let i: int = Initializer ; Expression ; ForUpdate ) Block
=> for (let i: int = Expression ; Expression ; ForUpdate ) Block
=> for (let i: int = LogicalOrExpression ; Expression ; ForUpdate ) Block
=> for (let i: int = LogicalAndExpression ; Expression ; ForUpdate ) Block
=> for (let i: int = EqualityExpression ; Expression ; ForUpdate ) Block
=> for (let i: int = RelationalExpression ; Expression ; ForUpdate ) Block
=> for (let i: int = AdditiveExpression ; Expression ; ForUpdate ) Block
=> for (let i: int = MultiplicativeExpression ; Expression ; ForUpdate ) Block
=> for (let i: int = UnaryExpression ; Expression ; ForUpdate ) Block
=> for (let i: int = PowerExpression ; Expression ; ForUpdate ) Block
=> for (let i: int = PostfixExpression ; Expression ; ForUpdate ) Block
=> for (let i: int = PrimaryExpression ; Expression ; ForUpdate ) Block
=> for (let i: int = Literal ; Expression ; ForUpdate ) Block
=> for (let i: int = NumberLiteral ; Expression ; ForUpdate ) Block
=> for (let i: int = IntegerLiteral ; Expression ; ForUpdate ) Block
=> for (let i: int = 0; Expression ; ForUpdate ) Block
=> for (let i: int = 0; LogicalOrExpression ; ForUpdate ) Block
=> for (let i: int = 0; LogicalAndExpression ; ForUpdate ) Block
=> for (let i: int = 0; EqualityExpression ; ForUpdate ) Block
=> for (let i: int = 0; RelationalExpression ; ForUpdate ) Block
=> for (let i: int = 0; AdditiveExpression ; ForUpdate ) Block
=> for (let i: int = 0; MultiplicativeExpression ; ForUpdate ) Block
=> for (let i: int = 0; UnaryExpression ; ForUpdate ) Block
=> for (let i: int = 0; PowerExpression ; ForUpdate ) Block
=> for (let i: int = 0; PostfixExpression ; ForUpdate ) Block
=> for (let i: int = 0; PrimaryExpression ; ForUpdate ) Block
=> for (let i: int = 0; Identifier ; ForUpdate ) Block
=> for (let i: int = 0; Alpha ( Alpha | Digits | "_" )* ; ForUpdate ) Block
=> for (let i: int = 0; Sm ( Alpha | Digits | "_" )* ; ForUpdate ) Block
=> for (let i: int = 0; o ( Alpha | Digits | "_" )* ; ForUpdate ) Block
=> for (let i: int = 0; o Alpha ( Alpha | Digits | "_" )* ; ForUpdate ) Block
=> for (let i: int = 0; o Sm ( Alpha | Digits | "_" )* ; ForUpdate ) Block
=> for (let i: int = 0; ok ( Alpha | Digits | "_" )* ; ForUpdate ) Block
=> for (let i: int = 0; ok; ForUpdate ) Block
=> for (let i: int = 0; ok; Assignment ) Block
=> for (let i: int = 0; ok; Identifier CompoundAssignmentOperator Expression ) Block
=> for (let i: int = 0; ok; Alpha ( Alpha | Digits | "_" )* CompoundAssignmentOperator Expression ) Block
=> for (let i: int = 0; ok; Sm ( Alpha | Digits | "_" )* CompoundAssignmentOperator Expression ) Block
=> for (let i: int = 0; ok; i ( Alpha | Digits | "_" )* CompoundAssignmentOperator Expression ) Block
=> for (let i: int = 0; ok; i CompoundAssignmentOperator Expression ) Block
=> for (let i: int = 0; ok; i += Expression ) Block
=> for (let i: int = 0; ok; i += LogicalOrExpression ) Block
=> for (let i: int = 0; ok; i += LogicalAndExpression ) Block
=> for (let i: int = 0; ok; i += EqualityExpression ) Block
=> for (let i: int = 0; ok; i += RelationalExpression ) Block
=> for (let i: int = 0; ok; i += AdditiveExpression ) Block
=> for (let i: int = 0; ok; i += MultiplicativeExpression ) Block
=> for (let i: int = 0; ok; i += UnaryExpression ) Block
=> for (let i: int = 0; ok; i += PowerExpression ) Block
=> for (let i: int = 0; ok; i += PostfixExpression ) Block
=> for (let i: int = 0; ok; i += PrimaryExpression ) Block
=> for (let i: int = 0; ok; i += Literal ) Block
=> for (let i: int = 0; ok; i += NumberLiteral ) Block
=> for (let i: int = 0; ok; i += IntegerLiteral ) Block
=> for (let i: int = 0; ok; i += NonZeroDigit Digits* ) Block
=> for (let i: int = 0; ok; i += 1 Digits* ) Block
=> for (let i: int = 0; ok; i += 1) Block
=> for (let i: int = 0; ok; i += 1) { Statement* }
=> for (let i: int = 0; ok; i += 1) { Statement Statement* }
=> for (let i: int = 0; ok; i += 1) { PrintStatement Statement* }
=> for (let i: int = 0; ok; i += 1) { print( Expression ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( LogicalOrExpression ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( LogicalAndExpression ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( EqualityExpression ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( RelationalExpression ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( AdditiveExpression ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( MultiplicativeExpression ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( UnaryExpression ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( PowerExpression ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( PostfixExpression ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( PrimaryExpression ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( Identifier ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( Alpha ( Alpha | Digits | "_" )* ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print( Sm ( Alpha | Digits | "_" )* ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print(i ( Alpha | Digits | "_" )* ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print(i ( "," Expression )* ); Statement* }
=> for (let i: int = 0; ok; i += 1) { print(i); Statement* }
=> for (let i: int = 0; ok; i += 1) { print(i); }
```

**Rightmost derivation**

```text
IterativeStatement
=> ForStatement
=> for ( ForInitialization ; Expression ; ForUpdate ) Block
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* Statement }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* PrintStatement }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( Expression ( "," Expression )* ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( Expression ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( LogicalOrExpression ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( LogicalAndExpression ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( EqualityExpression ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( RelationalExpression ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( AdditiveExpression ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( MultiplicativeExpression ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( UnaryExpression ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( PowerExpression ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( PostfixExpression ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( PrimaryExpression ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( Identifier ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( Alpha ( Alpha | Digits | "_" )* ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( Alpha ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print( Sm ); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { Statement* print(i); }
=> for ( ForInitialization ; Expression ; ForUpdate ) { print(i); }
=> for ( ForInitialization ; Expression ; Assignment ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator Expression ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator LogicalOrExpression ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator LogicalAndExpression ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator EqualityExpression ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator RelationalExpression ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator AdditiveExpression ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator MultiplicativeExpression ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator UnaryExpression ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator PowerExpression ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator PostfixExpression ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator PrimaryExpression ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator Literal ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator NumberLiteral ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator IntegerLiteral ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator NonZeroDigit Digits* ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator NonZeroDigit ) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier CompoundAssignmentOperator 1) { print(i); }
=> for ( ForInitialization ; Expression ; Identifier += 1) { print(i); }
=> for ( ForInitialization ; Expression ; Alpha ( Alpha | Digits | "_" )* += 1) { print(i); }
=> for ( ForInitialization ; Expression ; Alpha += 1) { print(i); }
=> for ( ForInitialization ; Expression ; Sm += 1) { print(i); }
=> for ( ForInitialization ; Expression ; i += 1) { print(i); }
=> for ( ForInitialization ; LogicalOrExpression ; i += 1) { print(i); }
=> for ( ForInitialization ; LogicalAndExpression ; i += 1) { print(i); }
=> for ( ForInitialization ; EqualityExpression ; i += 1) { print(i); }
=> for ( ForInitialization ; RelationalExpression ; i += 1) { print(i); }
=> for ( ForInitialization ; AdditiveExpression ; i += 1) { print(i); }
=> for ( ForInitialization ; MultiplicativeExpression ; i += 1) { print(i); }
=> for ( ForInitialization ; UnaryExpression ; i += 1) { print(i); }
=> for ( ForInitialization ; PowerExpression ; i += 1) { print(i); }
=> for ( ForInitialization ; PostfixExpression ; i += 1) { print(i); }
=> for ( ForInitialization ; PrimaryExpression ; i += 1) { print(i); }
=> for ( ForInitialization ; Identifier ; i += 1) { print(i); }
=> for ( ForInitialization ; Alpha ( Alpha | Digits | "_" )* ; i += 1) { print(i); }
=> for ( ForInitialization ; Alpha ( Alpha | Digits | "_" )* Alpha ; i += 1) { print(i); }
=> for ( ForInitialization ; Alpha ( Alpha | Digits | "_" )* Sm ; i += 1) { print(i); }
=> for ( ForInitialization ; Alpha ( Alpha | Digits | "_" )* k; i += 1) { print(i); }
=> for ( ForInitialization ; Alpha k; i += 1) { print(i); }
=> for ( ForInitialization ; Sm k; i += 1) { print(i); }
=> for ( ForInitialization ; ok; i += 1) { print(i); }
=> for ( VariableDeclaration ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = Initializer ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = Expression ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = LogicalOrExpression ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = LogicalAndExpression ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = EqualityExpression ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = RelationalExpression ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = AdditiveExpression ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = MultiplicativeExpression ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = UnaryExpression ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = PowerExpression ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = PostfixExpression ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = PrimaryExpression ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = Literal ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = NumberLiteral ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = IntegerLiteral ; ok; i += 1) { print(i); }
=> for (let Identifier : Annotation = 0; ok; i += 1) { print(i); }
=> for (let Identifier : PrimitiveType = 0; ok; i += 1) { print(i); }
=> for (let Identifier : int = 0; ok; i += 1) { print(i); }
=> for (let Alpha ( Alpha | Digits | "_" )* : int = 0; ok; i += 1) { print(i); }
=> for (let Alpha : int = 0; ok; i += 1) { print(i); }
=> for (let Sm : int = 0; ok; i += 1) { print(i); }
=> for (let i: int = 0; ok; i += 1) { print(i); }
```

**Leftmost parse tree**

```text
IterativeStatement
`-- ForStatement
    |-- "for"
    |-- "("
    |-- ForInitialization
    |   `-- VariableDeclaration
    |       |-- "let"
    |       |-- Identifier
    |       |   `-- Alpha
    |       |       `-- Sm
    |       |           `-- "i"
    |       |-- ":"
    |       |-- Annotation
    |       |   `-- PrimitiveType
    |       |       `-- "int"
    |       |-- "="
    |       `-- Initializer
    |           `-- Expression
    |               `-- LogicalOrExpression
    |                   `-- LogicalAndExpression
    |                       `-- EqualityExpression
    |                           `-- RelationalExpression
    |                               `-- AdditiveExpression
    |                                   `-- MultiplicativeExpression
    |                                       `-- UnaryExpression
    |                                           `-- PowerExpression
    |                                               `-- PostfixExpression
    |                                                   `-- PrimaryExpression
    |                                                       `-- Literal
    |                                                           `-- NumberLiteral
    |                                                               `-- IntegerLiteral
    |                                                                   `-- "0"
    |-- ";"
    |-- Expression
    |   `-- LogicalOrExpression
    |       `-- LogicalAndExpression
    |           `-- EqualityExpression
    |               `-- RelationalExpression
    |                   `-- AdditiveExpression
    |                       `-- MultiplicativeExpression
    |                           `-- UnaryExpression
    |                               `-- PowerExpression
    |                                   `-- PostfixExpression
    |                                       `-- PrimaryExpression
    |                                           `-- Identifier
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "o"
    |                                               `-- Alpha
    |                                                   `-- Sm
    |                                                       `-- "k"
    |-- ";"
    |-- ForUpdate
    |   `-- Assignment
    |       |-- Identifier
    |       |   `-- Alpha
    |       |       `-- Sm
    |       |           `-- "i"
    |       |-- CompoundAssignmentOperator
    |       |   `-- "+="
    |       `-- Expression
    |           `-- LogicalOrExpression
    |               `-- LogicalAndExpression
    |                   `-- EqualityExpression
    |                       `-- RelationalExpression
    |                           `-- AdditiveExpression
    |                               `-- MultiplicativeExpression
    |                                   `-- UnaryExpression
    |                                       `-- PowerExpression
    |                                           `-- PostfixExpression
    |                                               `-- PrimaryExpression
    |                                                   `-- Literal
    |                                                       `-- NumberLiteral
    |                                                           `-- IntegerLiteral
    |                                                               `-- NonZeroDigit
    |                                                                   `-- "1"
    |-- ")"
    `-- Block
        |-- "{"
        |-- Statement
        |   `-- PrintStatement
        |       |-- "print"
        |       |-- "("
        |       |-- Expression
        |       |   `-- LogicalOrExpression
        |       |       `-- LogicalAndExpression
        |       |           `-- EqualityExpression
        |       |               `-- RelationalExpression
        |       |                   `-- AdditiveExpression
        |       |                       `-- MultiplicativeExpression
        |       |                           `-- UnaryExpression
        |       |                               `-- PowerExpression
        |       |                                   `-- PostfixExpression
        |       |                                       `-- PrimaryExpression
        |       |                                           `-- Identifier
        |       |                                               `-- Alpha
        |       |                                                   `-- Sm
        |       |                                                       `-- "i"
        |       |-- ")"
        |       `-- ";"
        `-- "}"
```

**Rightmost parse tree**

```text
IterativeStatement
`-- ForStatement
    |-- "for"
    |-- "("
    |-- ForInitialization
    |   `-- VariableDeclaration
    |       |-- "let"
    |       |-- Identifier
    |       |   `-- Alpha
    |       |       `-- Sm
    |       |           `-- "i"
    |       |-- ":"
    |       |-- Annotation
    |       |   `-- PrimitiveType
    |       |       `-- "int"
    |       |-- "="
    |       `-- Initializer
    |           `-- Expression
    |               `-- LogicalOrExpression
    |                   `-- LogicalAndExpression
    |                       `-- EqualityExpression
    |                           `-- RelationalExpression
    |                               `-- AdditiveExpression
    |                                   `-- MultiplicativeExpression
    |                                       `-- UnaryExpression
    |                                           `-- PowerExpression
    |                                               `-- PostfixExpression
    |                                                   `-- PrimaryExpression
    |                                                       `-- Literal
    |                                                           `-- NumberLiteral
    |                                                               `-- IntegerLiteral
    |                                                                   `-- "0"
    |-- ";"
    |-- Expression
    |   `-- LogicalOrExpression
    |       `-- LogicalAndExpression
    |           `-- EqualityExpression
    |               `-- RelationalExpression
    |                   `-- AdditiveExpression
    |                       `-- MultiplicativeExpression
    |                           `-- UnaryExpression
    |                               `-- PowerExpression
    |                                   `-- PostfixExpression
    |                                       `-- PrimaryExpression
    |                                           `-- Identifier
    |                                               |-- Alpha
    |                                               |   `-- Sm
    |                                               |       `-- "o"
    |                                               `-- Alpha
    |                                                   `-- Sm
    |                                                       `-- "k"
    |-- ";"
    |-- ForUpdate
    |   `-- Assignment
    |       |-- Identifier
    |       |   `-- Alpha
    |       |       `-- Sm
    |       |           `-- "i"
    |       |-- CompoundAssignmentOperator
    |       |   `-- "+="
    |       `-- Expression
    |           `-- LogicalOrExpression
    |               `-- LogicalAndExpression
    |                   `-- EqualityExpression
    |                       `-- RelationalExpression
    |                           `-- AdditiveExpression
    |                               `-- MultiplicativeExpression
    |                                   `-- UnaryExpression
    |                                       `-- PowerExpression
    |                                           `-- PostfixExpression
    |                                               `-- PrimaryExpression
    |                                                   `-- Literal
    |                                                       `-- NumberLiteral
    |                                                           `-- IntegerLiteral
    |                                                               `-- NonZeroDigit
    |                                                                   `-- "1"
    |-- ")"
    `-- Block
        |-- "{"
        |-- Statement
        |   `-- PrintStatement
        |       |-- "print"
        |       |-- "("
        |       |-- Expression
        |       |   `-- LogicalOrExpression
        |       |       `-- LogicalAndExpression
        |       |           `-- EqualityExpression
        |       |               `-- RelationalExpression
        |       |                   `-- AdditiveExpression
        |       |                       `-- MultiplicativeExpression
        |       |                           `-- UnaryExpression
        |       |                               `-- PowerExpression
        |       |                                   `-- PostfixExpression
        |       |                                       `-- PrimaryExpression
        |       |                                           `-- Identifier
        |       |                                               `-- Alpha
        |       |                                                   `-- Sm
        |       |                                                       `-- "i"
        |       |-- ")"
        |       `-- ";"
        `-- "}"
```

**Semantic checks:** Whether a loop condition is Boolean, and whether the update suits the type and unit of the loop variable, are outside syntax analysis.

### 3.5. Functions and Return Statements

#### 3.5.1. Productions

```ebnf
FunctionDeclaration ::= "fn" Identifier "(" [ ParameterList ] ")" [ ":" Annotation ] Block

ParameterList ::= Parameter ( "," Parameter )*

Parameter ::= Identifier ":" Annotation

ReturnStatement ::= "return" [ Expression ] ";"
```

#### 3.5.2. Function Declarations

A declaration consists of `fn`, the function name, a parameter list in parentheses, an optional return annotation, and a body in braces. The parentheses are required even when there are no parameters.

Each parameter has a name and an annotation, and parameters are separated by commas. Parameter and return annotations use the same `Annotation` forms as declarations: a primitive type, a named dimension, or an exact unit. A function without a return annotation returns no value.

```sml
fn speed(distance: Length, time: Time): [m/s] {
    return (distance as m) / (time as s);
}

fn report(value: [m/s], label: text) {
    print(label, value);
    return;
}

fn main() {
    let result = speed(100m, 10s);
    print("Speed: ", result);
}
```

Functions are declared only at the top level, because `FunctionDeclaration` is a `TopLevelItem` and not a `Statement`. A function therefore cannot be declared inside another function, a conditional, or a loop. A parameterless `main` is the conventional entry point, but the grammar does not require it, and `main` is an ordinary identifier.

#### 3.5.3. Return Statements

A `return` statement may carry one expression or none, and always ends with a semicolon. The productions in this chapter list it as an ordinary `Statement`, so they do not by themselves limit it to function bodies, although SML describes `return` as returning from a function.

#### 3.5.4. Function Calls

A function call is part of an expression, so it may appear wherever an expression is expected, such as in an initializer, a `print` list, or a `return` statement. The base `Statement` production has no alternative for a call on its own. As a result, a line consisting only of `main();` or `report(result, "Speed: ");` is rejected.

#### 3.5.5. Invalid Examples

```sml
fn area(width, height) { return width * height; }   // parameters need annotations
fn area(width: Length height: Length) { return; }   // the comma is missing
fn area(width: Length,) { return; }                 // a trailing comma is not allowed
fn area { return; }                                 // the parentheses are missing
fn area(): { return; }                              // the annotation after : is missing
fn area();                                          // a function body is required
fn print() { return; }                              // a keyword cannot be a function name
fn outer() { fn inner() { return; } }               // functions cannot be nested
fn pair(): int { return 1, 2; }                     // only one expression may be returned
fn one(): int { return 1 }                          // the semicolon is missing
main();                                             // a call alone is not a statement
```

#### 3.5.6. Worked Example

##### A. Function with a Parameter and Return Annotation

```sml
fn same(value: int): int { return value; }
```

**Applicable production**

`FunctionDeclaration`, with one annotated parameter, a return annotation, and a block containing `ReturnStatement`.

**Leftmost derivation**

```text
FunctionDeclaration
=> fn Identifier ( ParameterList ): Annotation Block
=> fn Alpha ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn Sm ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn s ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn s Alpha ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn s Sm ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn sa ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn sa Alpha ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn sa Sm ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn sam ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn sam Alpha ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn sam Sm ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn same ( Alpha | Digits | "_" )* ( ParameterList ): Annotation Block
=> fn same( ParameterList ): Annotation Block
=> fn same( Parameter ( "," Parameter )* ): Annotation Block
=> fn same( Identifier : Annotation ( "," Parameter )* ): Annotation Block
=> fn same( Alpha ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same( Sm ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(v ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(v Alpha ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(v Sm ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(va ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(va Alpha ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(va Sm ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(val ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(val Alpha ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(val Sm ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(valu ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(valu Alpha ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(valu Sm ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(value ( Alpha | Digits | "_" )* : Annotation ( "," Parameter )* ): Annotation Block
=> fn same(value: Annotation ( "," Parameter )* ): Annotation Block
=> fn same(value: PrimitiveType ( "," Parameter )* ): Annotation Block
=> fn same(value: int ( "," Parameter )* ): Annotation Block
=> fn same(value: int): Annotation Block
=> fn same(value: int): PrimitiveType Block
=> fn same(value: int): int Block
=> fn same(value: int): int { Statement* }
=> fn same(value: int): int { Statement Statement* }
=> fn same(value: int): int { ReturnStatement Statement* }
=> fn same(value: int): int { return Expression ; Statement* }
=> fn same(value: int): int { return LogicalOrExpression ; Statement* }
=> fn same(value: int): int { return LogicalAndExpression ; Statement* }
=> fn same(value: int): int { return EqualityExpression ; Statement* }
=> fn same(value: int): int { return RelationalExpression ; Statement* }
=> fn same(value: int): int { return AdditiveExpression ; Statement* }
=> fn same(value: int): int { return MultiplicativeExpression ; Statement* }
=> fn same(value: int): int { return UnaryExpression ; Statement* }
=> fn same(value: int): int { return PowerExpression ; Statement* }
=> fn same(value: int): int { return PostfixExpression ; Statement* }
=> fn same(value: int): int { return PrimaryExpression ; Statement* }
=> fn same(value: int): int { return Identifier ; Statement* }
=> fn same(value: int): int { return Alpha ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return Sm ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return v ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return v Alpha ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return v Sm ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return va ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return va Alpha ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return va Sm ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return val ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return val Alpha ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return val Sm ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return valu ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return valu Alpha ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return valu Sm ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return value ( Alpha | Digits | "_" )* ; Statement* }
=> fn same(value: int): int { return value; Statement* }
=> fn same(value: int): int { return value; }
```

**Rightmost derivation**

```text
FunctionDeclaration
=> fn Identifier ( ParameterList ): Annotation Block
=> fn Identifier ( ParameterList ): Annotation { Statement* }
=> fn Identifier ( ParameterList ): Annotation { Statement* Statement }
=> fn Identifier ( ParameterList ): Annotation { Statement* ReturnStatement }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Expression ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return LogicalOrExpression ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return LogicalAndExpression ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return EqualityExpression ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return RelationalExpression ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return AdditiveExpression ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return MultiplicativeExpression ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return UnaryExpression ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return PowerExpression ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return PostfixExpression ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return PrimaryExpression ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Identifier ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* Alpha ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* Sm ; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* e; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* Alpha e; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* Sm e; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* ue; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* Alpha ue; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* Sm ue; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* lue; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* Alpha lue; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* Sm lue; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha ( Alpha | Digits | "_" )* alue; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Alpha alue; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return Sm alue; }
=> fn Identifier ( ParameterList ): Annotation { Statement* return value; }
=> fn Identifier ( ParameterList ): Annotation { return value; }
=> fn Identifier ( ParameterList ): PrimitiveType { return value; }
=> fn Identifier ( ParameterList ): int { return value; }
=> fn Identifier ( Parameter ( "," Parameter )* ): int { return value; }
=> fn Identifier ( Parameter ): int { return value; }
=> fn Identifier ( Identifier : Annotation ): int { return value; }
=> fn Identifier ( Identifier : PrimitiveType ): int { return value; }
=> fn Identifier ( Identifier : int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* : int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* Alpha : int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* Sm : int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* e: int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* Alpha e: int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* Sm e: int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* ue: int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* Alpha ue: int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* Sm ue: int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* lue: int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* Alpha lue: int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* Sm lue: int): int { return value; }
=> fn Identifier ( Alpha ( Alpha | Digits | "_" )* alue: int): int { return value; }
=> fn Identifier ( Alpha alue: int): int { return value; }
=> fn Identifier ( Sm alue: int): int { return value; }
=> fn Identifier (value: int): int { return value; }
=> fn Alpha ( Alpha | Digits | "_" )* (value: int): int { return value; }
=> fn Alpha ( Alpha | Digits | "_" )* Alpha (value: int): int { return value; }
=> fn Alpha ( Alpha | Digits | "_" )* Sm (value: int): int { return value; }
=> fn Alpha ( Alpha | Digits | "_" )* e(value: int): int { return value; }
=> fn Alpha ( Alpha | Digits | "_" )* Alpha e(value: int): int { return value; }
=> fn Alpha ( Alpha | Digits | "_" )* Sm e(value: int): int { return value; }
=> fn Alpha ( Alpha | Digits | "_" )* me(value: int): int { return value; }
=> fn Alpha ( Alpha | Digits | "_" )* Alpha me(value: int): int { return value; }
=> fn Alpha ( Alpha | Digits | "_" )* Sm me(value: int): int { return value; }
=> fn Alpha ( Alpha | Digits | "_" )* ame(value: int): int { return value; }
=> fn Alpha ame(value: int): int { return value; }
=> fn Sm ame(value: int): int { return value; }
=> fn same(value: int): int { return value; }
```

**Leftmost parse tree**

```text
FunctionDeclaration
|-- "fn"
|-- Identifier
|   |-- Alpha
|   |   `-- Sm
|   |       `-- "s"
|   |-- Alpha
|   |   `-- Sm
|   |       `-- "a"
|   |-- Alpha
|   |   `-- Sm
|   |       `-- "m"
|   `-- Alpha
|       `-- Sm
|           `-- "e"
|-- "("
|-- ParameterList
|   `-- Parameter
|       |-- Identifier
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "v"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "a"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "l"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "u"
|       |   `-- Alpha
|       |       `-- Sm
|       |           `-- "e"
|       |-- ":"
|       `-- Annotation
|           `-- PrimitiveType
|               `-- "int"
|-- ")"
|-- ":"
|-- Annotation
|   `-- PrimitiveType
|       `-- "int"
`-- Block
    |-- "{"
    |-- Statement
    |   `-- ReturnStatement
    |       |-- "return"
    |       |-- Expression
    |       |   `-- LogicalOrExpression
    |       |       `-- LogicalAndExpression
    |       |           `-- EqualityExpression
    |       |               `-- RelationalExpression
    |       |                   `-- AdditiveExpression
    |       |                       `-- MultiplicativeExpression
    |       |                           `-- UnaryExpression
    |       |                               `-- PowerExpression
    |       |                                   `-- PostfixExpression
    |       |                                       `-- PrimaryExpression
    |       |                                           `-- Identifier
    |       |                                               |-- Alpha
    |       |                                               |   `-- Sm
    |       |                                               |       `-- "v"
    |       |                                               |-- Alpha
    |       |                                               |   `-- Sm
    |       |                                               |       `-- "a"
    |       |                                               |-- Alpha
    |       |                                               |   `-- Sm
    |       |                                               |       `-- "l"
    |       |                                               |-- Alpha
    |       |                                               |   `-- Sm
    |       |                                               |       `-- "u"
    |       |                                               `-- Alpha
    |       |                                                   `-- Sm
    |       |                                                       `-- "e"
    |       `-- ";"
    `-- "}"
```

**Rightmost parse tree**

```text
FunctionDeclaration
|-- "fn"
|-- Identifier
|   |-- Alpha
|   |   `-- Sm
|   |       `-- "s"
|   |-- Alpha
|   |   `-- Sm
|   |       `-- "a"
|   |-- Alpha
|   |   `-- Sm
|   |       `-- "m"
|   `-- Alpha
|       `-- Sm
|           `-- "e"
|-- "("
|-- ParameterList
|   `-- Parameter
|       |-- Identifier
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "v"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "a"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "l"
|       |   |-- Alpha
|       |   |   `-- Sm
|       |   |       `-- "u"
|       |   `-- Alpha
|       |       `-- Sm
|       |           `-- "e"
|       |-- ":"
|       `-- Annotation
|           `-- PrimitiveType
|               `-- "int"
|-- ")"
|-- ":"
|-- Annotation
|   `-- PrimitiveType
|       `-- "int"
`-- Block
    |-- "{"
    |-- Statement
    |   `-- ReturnStatement
    |       |-- "return"
    |       |-- Expression
    |       |   `-- LogicalOrExpression
    |       |       `-- LogicalAndExpression
    |       |           `-- EqualityExpression
    |       |               `-- RelationalExpression
    |       |                   `-- AdditiveExpression
    |       |                       `-- MultiplicativeExpression
    |       |                           `-- UnaryExpression
    |       |                               `-- PowerExpression
    |       |                                   `-- PostfixExpression
    |       |                                       `-- PrimaryExpression
    |       |                                           `-- Identifier
    |       |                                               |-- Alpha
    |       |                                               |   `-- Sm
    |       |                                               |       `-- "v"
    |       |                                               |-- Alpha
    |       |                                               |   `-- Sm
    |       |                                               |       `-- "a"
    |       |                                               |-- Alpha
    |       |                                               |   `-- Sm
    |       |                                               |       `-- "l"
    |       |                                               |-- Alpha
    |       |                                               |   `-- Sm
    |       |                                               |       `-- "u"
    |       |                                               `-- Alpha
    |       |                                                   `-- Sm
    |       |                                                       `-- "e"
    |       `-- ";"
    `-- "}"
```

**Semantic checks:** Whether arguments match parameters in number, type, and unit, whether a returned value matches the return annotation, and whether every path returns a value are outside syntax analysis.

### 3.6. Grammar Validation

Grammar validation is the process of checking that a whole source file can be formed from the productions of SML, beginning with the start production `Program`.

#### 3.6.1. From Characters to Structure

The two analyzers handle different levels of the same source code:

| Stage | Input | Concern | Example of a rejected form |
| --- | --- | --- | --- |
| Lexical analyzer | Characters | Tokenization; `ERR` for characters outside SML's character set | `@` |
| Syntax analyzer | Tokens | Whether tokens form valid source structures | `let = 5;`, `_total`, or an unterminated string |

`ERR` is the only lexical-failure token; parsing must not begin when it is present. The lexer preserves `_total` as `UND ID("total")` and an unterminated string as `STR_U` for syntax diagnostics. An unterminated block comment similarly produces `CMT_U`.

The lexical analyzer groups characters into tokens; the syntax analyzer checks their arrangement. In `let span: Length = 5m;`, the quantity source form `5m` produces `INT("5") ID("m")`. The parser recognizes these attached tokens as a quantity literal within `DeclarationStatement`; there is no separate `QTY` token.

Whitespace and comments separate tokens but do not appear in the syntax productions, and line breaks do not end statements. The one exception is quantity syntax: a unit symbol or opening bracket must be attached to its number, so `100m` is valid while `100 m` is not.

#### 3.6.2. How Constructs Are Validated

A program is syntactically valid only when its entire token sequence can be derived from `Program`:

1. `Program` is a sequence of zero or more `TopLevelItem`s.
2. Each item must be a `FunctionDeclaration` or a `Statement`.
3. The tokens of that item must match its production, including every required keyword, delimiter, and clause.
4. Nested parts, such as expressions and blocks, must in turn match their own productions.

The leading token often indicates which construct is expected:

| Leading token | Expected construct | Section |
| --- | --- | --- |
| `let`, `const` | Declaration | 3.1 |
| Identifier | Assignment, or a postfix update | 3.1.3 |
| `++`, `--` | Prefix update | 3.1.3 |
| Number literal | Postfix update | 3.1.3 |
| `print`, `assert` | Output or assertion | 3.2 |
| `if` | Conditional | 3.3 |
| `while`, `for` | Loop | 3.4 |
| `break`, `continue` | Loop control | 3.4 |
| `fn` | Function declaration (top level only) | 3.5 |
| `return` | Return | 3.5 |

#### 3.6.3. Syntactically Incorrect Arrangements

A token sequence is rejected when no production can account for it. Common causes include:

| Cause | Example |
| --- | --- |
| Missing terminator | `let count = 5` |
| Missing or unmatched delimiter | `if (ready) { count++;` |
| Missing required part | `const limit: int;` |
| Misplaced keyword or noise word | `while (ready) then { break; }` |
| Extra token | `if (ready) { count++; };` |
| Unsupported statement form | `{ count++; }` used as a statement on its own |
| Construct in a disallowed position | A function declared inside a block |

Import declarations are also not accepted by the current productions, because import grammar remains deferred even though `import` is a keyword.

The provided specification does not define the wording of syntax error messages or how analysis continues after an error, so neither is specified here.

#### 3.6.4. Validating a Complete Program

```sml
const limit: [kN] = 100kN;

fn total(first: [kN], second: [kN]): [kN] {
    return first + second;
}

fn main() {
    let load: [kN] = input();
    let combined = total(load, 5kN);

    if (combined > limit) then {
        print("Over the limit: ", combined);
    } else {
        print("Within the limit: ", combined);
    }

    for (let i: int = 0; i < 3; i++) do {
        print(i);
    }

    assert combined >= 0kN;
}
```

This program is syntactically valid. Its three top-level items are a constant declaration and two function declarations. Every statement inside `main` matches a `Statement` alternative, and each brace, parenthesis, and semicolon appears where its production requires it.

Changing `if (combined > limit)` to `if combined > limit` would make the program invalid, since `ConditionalStatement` requires the parentheses.

#### 3.6.5. Scope of Syntax Validation

Passing syntax analysis means that a program is well formed, not that it is meaningful or safe to run. Each line below follows the grammar but breaks a rule that belongs to SML's proposed semantic checks:

```sml
let sum = 10km + 5s;      // incompatible dimensions
let value = input();      // no expected type or unit for the input
let ratio: int = "high";  // annotation and value do not match
```

Unit and type compatibility, name and constant rules, and program execution are outside the lexical and syntax analysis implementation.
