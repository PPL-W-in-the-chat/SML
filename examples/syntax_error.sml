// Case 1: Missing semicolon. The diagnostic points at the next statement.
let total = 5
print(total);

// Case 2: Missing binding name.
let = 6;

// Case 3: Missing expression after an operator.
let incomplete = (2 + );

// Case 4: Quantity magnitudes must touch their unit.
let spacedQuantity = 100 m;

// Case 5: Equality comparisons cannot be chained.
let chainedComparison = 1 == 2 == 3;

// Case 6: Missing print argument after a comma.
print("Value:", );

// Case 7: Recovery inside a block must preserve its closing brace.
if (true) {
    let nested = ;
    print("The next statement is still parsed.");
}

// Case 8: A malformed for initializer should not create header cascades.
for (let i = ; i < 3; i++) {
    print(i);
}

// This valid tail should survive recovery in the partial parse tree.
let recovered = 42;
print(recovered);
