// Case 1: Cannot add quantities with different dimensions.
let distance = 5m;
let duration = 2s;
let invalidSum = distance + duration;

// Case 2: A name must be declared before it is used.
print(missingName);

// Case 3: An integer annotation cannot accept text.
let count: int = "many";

// Case 4: Constants cannot be reassigned.
const limit: int = 10;
limit = 20;

// Case 5: Reading a declared but uninitialized variable is invalid.
let uninitialized: int;
print(uninitialized);

// Case 6: A value cannot be redeclared in the same scope.
let duplicate = 1;
let duplicate = 2;

// Case 7: Break requires an enclosing loop.
break;

// Case 8: Return requires an enclosing function.
return 1;

// Case 9: Conditions must be boolean.
if (123) {
    print("The body can still be checked.");
}

// Case 10: The target unit must have the same physical dimension.
let invalidConversion = 5m as s;

// Case 11: Different unit scales require an explicit conversion.
let mixedScales = 1km + 1m;

// Case 12: The analyzer must know the type expected from input.
let ambiguousInput = input();

fn twice(value: int): int {
    return value * 2;
}

// Case 13: Function arguments must match their annotations.
let wrongArgument = twice(true);

// Case 14: Function calls must supply the expected number of arguments.
let wrongArity = twice(1, 2);

// Case 15: Function return values must match their annotations.
fn wrongReturn(): int {
    return "text";
}

// Dependent checks are suppressed because count already has a reported error.
print(count);

// Valid statements after errors should still appear in the symbol output.
let recovered = twice(21);
print("Valid tail:", recovered);
