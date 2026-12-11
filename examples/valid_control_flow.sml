// Typed parameters, return values, and function calls.
fn twice(value: int): int {
    return value * 2;
}

// Every branch initializes result before it is read.
fn chooseValue(flag: bool): int {
    let result: int;
    if (flag) then {
        result = 10;
    } else {
        result = 20;
    }
    return result;
}

fn main() {
    let fuel: [kg] = 3kg;

    while (fuel > 0kg) do {
        print("Fuel left:", fuel);
        fuel -= 1kg;
    }

    for (let i: int = 0; i < 3; i++) {
        if (i == 1) then {
            continue;
        }
        print(i);
    }

    // Else-if branches and break inside a loop.
    let remaining = 3;
    while (remaining > 0) {
        if (remaining == 3) {
            print("Starting");
        } else if (remaining == 1) {
            break;
        } else {
            print("Continuing");
        }
        remaining--;
    }
}

let doubled = twice(21);
let chosen = chooseValue(true);
assert doubled == 42;
print(doubled, chosen);
